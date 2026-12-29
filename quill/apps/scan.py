"""QUILL Scan single-page flatbed workspace."""

import logging
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import wx
import wx.adv

from quill.apps import scan_why_not as why_not
from quill.apps.scan_afterwards import ScanAfterwards
from quill.apps.scan_ai import COMMAND_KEYS, ScanAiMixin
from quill.apps.scan_arrivals import ScanArrivals
from quill.apps.scan_background import ScanBackground
from quill.apps.scan_book import BookCommands
from quill.apps.scan_camera import ScanCamera
from quill.apps.scan_connect import ScanConnect
from quill.apps.scan_context import ScanContext
from quill.apps.scan_describe import ScanDescribe
from quill.apps.scan_diagnose import ScanBlankDiagnosis, flatbed_source
from quill.apps.scan_edit import EditCommands
from quill.apps.scan_failed_jobs import ScanFailedJobs
from quill.apps.scan_family import ScanFamilyMixin
from quill.apps.scan_feeder import FeederCommands
from quill.apps.scan_find import FindRepeat
from quill.apps.scan_flatbeds import FlatbedSearch, choices, scanners_found_message
from quill.apps.scan_get_tesseract import GetTesseractMixin
from quill.apps.scan_go import ScanGo
from quill.apps.scan_help_commands import ScanHelpCommands
from quill.apps.scan_inbox import ScanInbox
from quill.apps.scan_menu_table import ScanMenus
from quill.apps.scan_ocr_compare import OcrComparison
from quill.apps.scan_ocr_settings import edit_preferences
from quill.apps.scan_page_actions import ScanPageActions
from quill.apps.scan_phone_wifi import ScanPhoneWifi
from quill.apps.scan_portable_phone import ScanPortablePhone
from quill.apps.scan_profiles import ScanProfileCommands
from quill.apps.scan_proofread import ScanProofread
from quill.apps.scan_reading import ScanReading
from quill.apps.scan_reading_view import ScanReadingView
from quill.apps.scan_recovery import SessionRecovery
from quill.apps.scan_repeat import RepeatMessage
from quill.apps.scan_scribe import ScanScribeMixin
from quill.apps.scan_sessions import ScanSessions
from quill.apps.scan_settings import ScanSettings
from quill.apps.scan_source import SourceGroup
from quill.apps.scan_status import show_status
from quill.apps.scan_system import ScanSystem
from quill.apps.scan_timed import TimedScanCommands
from quill.apps.scan_tray import ScanTray
from quill.apps.scan_watch_delivery import ScanWatchDelivery
from quill.apps.scan_watch_ui import ScanWatchMixin
from quill.core.atomic_io import atomic_output
from quill.core.sound_events import SoundEvent
from quill.io.scanning import discover_flatbeds, scan_paths, start_flatbed, surface_help
from quill.io.scanning.models import TESSERACT_ID, engine_label, legacy_engine_id
from quill.io.scanning.options import ScanOptions
from quill.io.scanning.preferences import find_source, read_default, save_default
from quill.io.scanning.recognition import Preferences
from quill.platform.announce_engine import AnnouncementEngine
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui import app_context_help
from quill.ui.close_under_modal import bind_close
from quill.ui.companion_cues import init_app_sound, post_cue
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.spoken_name import set_spoken_name

_log = logging.getLogger(__name__)


#: The family AI menu's own rows: they dim by the family rule, not Scan's.
FAMILY_AI_KEYS = frozenset(COMMAND_KEYS.values())


#: F1 in the page list (Shift+F10 and F6 are added after it, as for every area).
PAGE_LIST_HELP = (
    "The pages of this document. Up and Down Arrow choose a page, and Tab moves to "
    "its text. Delete removes the selected page, and Ctrl+Z brings it back."
)


class ScanWindow(
    ScanBlankDiagnosis,
    ScanReading,
    ScanReadingView,
    ScanCamera,
    ScanPhoneWifi,
    ScanPortablePhone,
    ScanBackground,
    ScanFailedJobs,
    ScanSystem,
    TimedScanCommands,
    ScanGo,
    ScanProfileCommands,
    ScanDescribe,
    ScanArrivals,
    ScanWatchMixin,
    ScanWatchDelivery,
    ScanAfterwards,
    ScanProofread,
    FeederCommands,
    BookCommands,
    ScanInbox,
    ScanPageActions,
    ScanScribeMixin,
    ScanConnect,
    ScanSessions,
    SessionRecovery,
    OcrComparison,
    GetTesseractMixin,
    EditCommands,
    FindRepeat,
    RepeatMessage,
    ScanAiMixin,
    ScanSettings,
    ScanFamilyMixin,
    ScanHelpCommands,
    ScanMenus,
    wx.Frame,
):
    def __init__(self):
        super().__init__(None, title="QUILL Scan")
        self.frame = self
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.storage = TemporaryDirectory(prefix="quill-scan-")
        self.pages = []
        self.current = None
        # scan_paths.config_dir() follows a chosen Data Folder; the scanner stays local.
        self.settings_path = scan_paths.config_dir() / "scanner.json"
        self.ocr_path = self.settings_path.with_name("ocr.json")
        self.ocr = Preferences.load(self.ocr_path)
        self.options_path = self.settings_path.with_name("options.json")
        self.options = ScanOptions.load(self.options_path)
        self.first_model_note = self.choose_first_model()
        self.ocr_cancel = None
        self.preferred = read_default(scan_paths.scanner_file(self))
        self.feedback = AnnouncementEngine("prism")
        init_app_sound(app_id="quillscan", app_name="QUILL Scan")
        self.devices = []
        self.handle = None
        self.flatbed_search = FlatbedSearch(self, wx.CallAfter) if sys.platform == "win32" else None
        self.scanner_searching = False
        self.busy = False
        self.closed = False
        self.scribe_jobs_started = False
        self.unsaved = False
        self.state = "Ready. Refresh scanners to begin."
        app_context_help.activate(surface_help.purpose_for_title)  # GATE-SCAN-HELP
        app_context_help.install(self)
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.source = SourceGroup(self, panel, layout)  # Get pages from, and the watch
        # B, not F: Alt+F is the File menu's, and a control claiming the same
        # letter takes the key from the menu bar without a word.
        layout.Add(wx.StaticText(panel, label="Flatbed s&canner"), 0, wx.ALL, 5)
        self.scanners = wx.Choice(panel, name="Flatbed scanner")
        self.scanners.SetHelpText(
            "Choose with the arrows and press F5 to scan; F4 refreshes the list. One "
            "scanner can be listed twice, once for each driver: Windows scanning (WIA) "
            "and the maker's TWAIN driver. Choose the one marked recommended, and try the "
            "TWAIN one only if its pages come out blank. Scan, Scanners, Also list TWAIN "
            "drivers turns the TWAIN rows off. Use Scan from feeder for a document feeder."
        )
        layout.Add(self.scanners, 0, wx.EXPAND | wx.ALL, 5)
        layout.Add(wx.StaticText(panel, label="Pa&ges"), 0, wx.ALL, 5)
        self.page_list = wx.ListBox(panel, name="Scanned pages")
        self.page_list.SetHelpText(PAGE_LIST_HELP)
        self.page_list.Bind(
            wx.EVT_LISTBOX, lambda e: self.select_page(self.page_list.GetSelection())
        )
        layout.Add(self.page_list, 0, wx.EXPAND | wx.ALL, 5)
        # The page heading, its text and its picture (scan_reading_view).
        self.build_reading_view(panel, layout)
        for control in (self.scanners, self.page_list, self.editor):
            set_spoken_name(control, control.GetName())
            control.SetHelpText(
                control.GetHelpText() + " Shift+F10 opens actions. F6 moves between areas."
            )
        self.context = ScanContext(self, panel, layout)
        self.tray = ScanTray(self)
        panel.SetSizer(layout)
        self.scanners.Bind(wx.EVT_CHOICE, lambda e: self.flatbed_chosen())
        self.editor.Bind(wx.EVT_TEXT, self.edited)
        self.build_menu_bar()
        # Maximized on a fresh machine, then the size it was left at, like every
        # app in the family. Scan had no size at all and opened at wx's default,
        # about 500 by 300, so the recognized text wrapped every few words
        # (2026-12-08, the first scan from source). In a portable copy the
        # store is in its data folder, as everything else is.
        from quill.ui.dpi import dip_size
        from quill.ui.window_state import apply_window_geometry

        apply_window_geometry(self, "scan", default_size=dip_size(self, 1000, 720))
        self.start_arrivals()
        self.start_system()
        self.start_background()
        bind_close(self, self.close)  # behind an open modal
        self.Bind(wx.EVT_WINDOW_DESTROY, self.window_destroyed)
        self.update()
        self.start_recovery()

    _show_modal_dialog = staticmethod(show_modal_dialog)

    def _announce(self, message):
        self.last_message = message
        self.feedback.announce(message)

    def set_default(self):
        index = self.scanners.GetSelection()
        if index == wx.NOT_FOUND:
            return
        name, device, source = self.devices[index]
        try:
            save_default(scan_paths.scanner_file(self), device, source)
        except OSError:
            self.say("Could not save the default scanner. Check settings folder permissions.")
            return
        self.preferred = (device, source)
        self.say(f"Default scanner set to {name}.")

    def update(self):
        page = self.current
        self.preview.show_file(page and page.working_source, page.turns if page else 0)
        self.update_heading()
        selected = self.scanners.GetSelection() != wx.NOT_FOUND
        enabled = {
            **self.inbox_states(),
            "feeder": not self.busy,
            **self.recovery_states(),
            **self.settings_states(),
            **self.compare_states(),
            **self.book_states(selected),
            **self.find_states(),
            **self.ai_states(),
            **self.alt_text_states(),
            **self.revise_states(),
            "text": bool(self.current and self.current.corrected),
            "image": self.current is not None,
            "copy_text": bool(self.current and self.current.corrected),
            "clear_default": bool(self.preferred) and not self.busy,
            "refresh": not self.busy and not getattr(self, "scanner_searching", False),
            "open": not self.busy,
            "new_session": not self.busy,
            "document_text": bool(self.pages) and not self.busy,
            "pdf": bool(self.pages) and not self.busy,
            "scribe_page": self.current_page_scribe_allowed() and not self.busy,
            "scribe_file": not self.busy,
            "scribe_jobs": self.scribe_jobs_started,
            "session": bool(self.pages) and not self.busy,
            "save_library": bool(self.pages) and not self.busy,
            "page_images": bool(self.pages) and not self.busy,
            "scanner_profiles": not self.busy,
            # F5 and Shift+F5 need no scanner chosen: go() routes and looks.
            "scan": not self.busy,
            "default": selected and not self.busy,
            "raw": not self.busy,
            "get_ocr": not self.busy,
            "diagnose_blank": not self.busy and self.blank_target() is not None,
            "ocr": not self.busy,
            **dict.fromkeys(
                ("check", "share", "working", "retry"),
                self.current is not None and not self.busy,
            ),
            "mail_review": self.current is not None and not self.busy,
            "page_metadata": self.current is not None and not self.busy,
            "review_table": self.current is not None and not self.busy,
            "review": self.current is not None
            and self.current.candidate is not None
            and not self.busy,
            "cancel": self.handle is not None
            or self.ocr_cancel is not None
            or bool(getattr(self, "timed_flatbed", None) and self.timed_flatbed.active),
        }
        self.allowed = self.ai_action_states(enabled)
        for key, value in self.allowed.items():
            # Scan's own rows stay enabled and say why they cannot run
            # (run_or_explain); only the family AI menu's rows dim, by its rule.
            self.commands[key].Enable(value or key not in FAMILY_AI_KEYS)
        # The scanner list stays enabled while Scan is busy. Disabling the
        # control that holds focus leaves the keyboard nowhere: Alt stops
        # reaching the menu bar until something is clicked. scan() and
        # refresh() refuse to start while busy, so a changed choice is harmless.
        self.context.refresh()
        self.refresh_page_rows()

    def command_allowed(self, key):
        """Whether *key* can run now; a command not in the table always can."""
        return bool(getattr(self, "allowed", {}).get(key, True))

    def run_or_explain(self, key, action):
        """Run *action*, or say in one sentence why it cannot run and what to do."""
        if key not in ("cancel", "timed_scan"):
            self.stop_timed_flatbed()
        if self.command_allowed(key):
            action()
        else:
            self.say(why_not.reason(self, key))

    def select_page(self, index):
        if not (0 <= index < len(self.pages)):
            return
        if self.current is not None:
            self.current.selection = self.editor.GetSelection()
        self.current = self.pages[index]
        self.page_list.SetSelection(index)
        self.editor.ChangeValue(self.current.corrected)
        self.editor.SetEditable(True)
        self.editor.SetSelection(*self.current.selection)
        self.update()

    def edited(self, event):
        if self.current is None:
            return
        self.current.corrected = self.editor.GetValue()
        self.current.edited = True
        self.unsaved = True
        self.update()
        event.Skip()

    report = show_status  # F9: the status window (scan_status)

    def say(self, message):
        self.state = message
        self.update()
        self._announce(message)

    def worker(self, task, callback):
        future = self.pool.submit(task)
        future.add_done_callback(lambda result: wx.CallAfter(self.deliver, callback, result))

    def deliver(self, callback, result):
        if not self.closed:
            callback(result)

    def refresh(self, then=None, quiet=False):
        """Look for flatbeds; *then* runs once one is chosen (F5 with no scanner yet)."""
        if self.busy or getattr(self, "scanner_searching", False):
            return
        index = self.scanners.GetSelection()
        previous = self.devices[index][1:] if index != wx.NOT_FOUND else None
        self.scanner_searching = True
        # Windows also asks installed TWAIN sources, in a child, beside this search,
        # unless Also list TWAIN drivers is off: then no TWAIN driver is started.
        twain_rows = getattr(self, "flatbed_search", None)
        if not getattr(self.options, "use_twain", True):
            twain_rows = None
        if twain_rows is not None:
            twain_rows.start(self.preferred or previous, quiet)
        if not quiet:  # the watch: a found scanner says so; a search says nothing
            self.say("Finding flatbed scanners.")

        def found(result):
            self.scanner_searching = False
            failed = result.exception()
            if failed is not None:
                self.devices = []
                _log.error("Scanner discovery failed.", exc_info=failed)
                message = (
                    "Could not look for scanners. Check that the scanner is on and its "
                    "Windows driver is installed, then press F4. The reason is in quill.log, "
                    "in the QUILL Scan logs folder."
                )
            else:
                self.devices = result.result()
                _log.info("Scanner discovery found %d flatbed source(s).", len(self.devices))
                message = scanners_found_message([d[0] for d in choices(self.devices, [])])
            wia = self.devices
            wanted = self.preferred or previous
            # TWAIN rows (if the probe already answered) go after WIA's, so every
            # rule below still counts WIA scanners and indexes them unchanged.
            self.devices = twain_rows.merge(wia) if twain_rows is not None else choices(wia, [])
            self.scanners.SetItems([d[0] for d in self.devices])
            index = find_source(self.devices, wanted)
            # A remembered TWAIN source that has not answered yet holds the
            # lone-scanner rule, so a slow probe never moves F5 to another scanner.
            waiting = twain_rows is not None and twain_rows.holds(wanted)
            if index == wx.NOT_FOUND and len(wia) == 1 and not waiting:
                index = 0  # one scanner: there is nothing to choose between
            self.scanners.SetSelection(index)
            if failed is None and len(wia) == 1 and not self.preferred and not waiting:
                # And it becomes the default, so it is still the one chosen when a
                # second scanner appears later. A default already saved is left
                # alone: that scanner may only be switched off today.
                _name, device, source = wia[0]
                name = self.devices[0][0]  # as the list shows it
                try:
                    save_default(scan_paths.scanner_file(self), device, source)
                except OSError:
                    _log.exception("Could not save the lone scanner as the default.")
                else:
                    self.preferred = (device, source)
                    message = (
                        f"1 flatbed scanner found and set as your default: {name}. "
                        "Press F5 to scan."
                    )
            elif waiting and index == wx.NOT_FOUND:
                message = "Still looking for your TWAIN scanner."
            elif twain_rows is not None and failed is None and not wia and twain_rows.extra:
                message = twain_rows.summary(self.devices, index)
            elif self.preferred and failed is None and len(self.devices) > 1:
                count = f"{len(self.devices)} flatbed scanners found. "
                if find_source(self.devices, self.preferred) == wx.NOT_FOUND:
                    message = count + "Your default scanner is not among them. Choose another."
                else:
                    message = count + f"Default scanner selected: {self.devices[index][0]}."
            elif self.preferred and failed is None and len(self.devices) == 1:
                if find_source(self.devices, self.preferred) == wx.NOT_FOUND:
                    message += " Your default scanner was not found."
            elif len(self.devices) > 1 and index != wx.NOT_FOUND:
                # The scanner chosen before this search is still there and still chosen.
                message = (
                    f"{len(self.devices)} flatbed scanners found. "
                    f"{self.devices[index][0]} is still selected."
                )
            elif twain_rows is not None and twain_rows.note():
                message = f"{message} {twain_rows.note()}"
            if getattr(self, "first_model_note", ""):  # said once, with the first count
                message = f"{message} {self.first_model_note}"
                self.first_model_note = ""
            if waiting and not self.devices:
                # Only a remembered TWAIN source can answer now: leave the flatbed
                # choice alone until it does, rather than moving F5 to the camera.
                self.say(message)
            else:
                message = self.source.found(self.devices, failed, message)
                if then is not None and not self.devices:  # F5 found none
                    message = f"{message} {why_not.WITHOUT_SCANNER}"
                self.say(message)
            if then is not None and failed is None and index != wx.NOT_FOUND:
                then()

        self.worker(discover_flatbeds, found)

    def scan(self, recognize, book=False, replace_page=None, timed=False):
        if not timed:
            stop_timed = getattr(self, "stop_timed_flatbed", None)
            if stop_timed is not None:
                stop_timed()
        index = self.scanners.GetSelection()
        if self.busy or not 0 <= index < len(self.devices):
            return
        storage = getattr(self, "storage", None)
        if storage is not None:
            reserve = max(1, getattr(self.options, "reserve_mb", 200)) * 1024 * 1024
            try:
                free = shutil.disk_usage(Path(storage.name)).free
            except OSError:
                self.say("Could not check free storage. Check the session folder and try again.")
                return
            if free <= reserve:
                self.say(
                    f"Scanning not started. Keep at least "
                    f"{reserve // (1024 * 1024)} MB free before scanning."
                )
                return
        self.busy = True
        profile = getattr(self, "active_scan_profile", None)
        if profile is None:
            self.acquiring = flatbed_source(*self.devices[index])
        else:
            self.acquiring = flatbed_source(
                *self.devices[index],
                dpi=profile.dpi,
                color=profile.color,
            )
        self.cue(SoundEvent.PRINT_STARTED)
        self.say("Acquiring page.")
        try:

            def callback(page, issue):
                wx.CallAfter(
                    self.acquired,
                    page,
                    issue,
                    recognize,
                    book,
                    replace_page,
                )

            if profile is None:
                self.handle = start_flatbed(*self.devices[index][1:], callback)
            else:
                self.handle = start_flatbed(
                    *self.devices[index][1:],
                    callback,
                    dpi=profile.dpi,
                    color=profile.color,
                    timeout=float(profile.timeout),
                )
        except Exception:
            _log.exception("Could not start a flatbed scan.")
            self.finish("Could not start scanning. Refresh scanners and try again.")
        self.update()

    def configure_ocr(self):
        prefs = edit_preferences(self, self.ocr)
        if prefs is not None:
            try:
                prefs.save(self.ocr_path)
            except OSError:
                self.say("Could not save the reading settings. Check folder permissions.")
                return
            self.ocr = prefs
            self.say(f"Recognition engine set to {engine_label(prefs.engine)}.")
            if legacy_engine_id(prefs.engine) == TESSERACT_ID:
                self.check_tesseract(offer=True)

    def cancel(self):
        self.stop_timed_flatbed()
        if self.ocr_cancel is not None:
            self.ocr_cancel.set()
        if self.handle is not None:
            self.handle.cancel()
            self.say("Stopping scanner.")

    def cue(self, event):
        """A short sound beside a sentence, when Scanning options allow sounds."""
        if self.options.sound_cues:
            post_cue(event)

    def finish(self, message):
        self.handle = None
        self.busy = False
        finish_job = getattr(self, "finish_background_job", None)
        if finish_job is not None:
            finish_job()
        self.hold_or_say(message)
        timed = getattr(self, "timed_flatbed", None)
        if timed is not None:
            timed.finished(message)
        offer_pdf = getattr(self, "offer_profile_pdf", None)
        if offer_pdf is not None:
            offer_pdf()  # a flatbed profile's searchable PDF, once its page is done

    def acquired(self, page, issue, recognize, book=False, replace_page=None):
        if self.closed:
            return
        self.handle = None
        if page is None:
            timed = getattr(self, "timed_flatbed", None)
            if timed and timed.capturing:
                timed.issue = True
            self.finish(issue)
            return
        self.say("Acquisition ended. Saving image.")
        record = self.new_capture_record()
        record.acquired = getattr(self, "acquiring", None)

        def spool():
            with atomic_output(record.image, require_nonempty=True) as dest:
                dest.write_bytes(page.to_png())

        def saved(result):
            if result.exception():
                self.finish("Could not store the new image. Check available disk space.")
                return
            if replace_page is not None:
                self.complete_rescan(replace_page, record, issue)
                return
            profile = getattr(self, "active_scan_profile", None)
            if profile is not None and profile.category:
                record.metadata["category"] = profile.category
            if (
                profile is not None
                and profile.kind == "book"
                and self.accept_profile_book_page(record, issue, recognize, profile)
            ):
                return
            self.pages.append(record)
            timed = getattr(self, "timed_flatbed", None)
            if timed and timed.capturing:
                timed.record = record
                timed.issue = bool(issue)
            self.page_list.Append(f"Page {len(self.pages)}")
            profile = getattr(self, "active_scan_profile", None)
            if self.current is None:
                self.select_page(0)
            elif profile is not None and profile.move_cursor:
                self.select_page(len(self.pages) - 1)
            self.unsaved = True
            if not recognize or issue:
                self.finish((issue + " Page retained.").strip() if issue else "Page image ready.")
                return
            self.recognize_page(record, book=book)

        self.worker(spool, saved)

    def close(self, event):
        if self.busy and event.CanVeto():
            self.cancel()
            self.say("Wait for the current operation to finish before closing.")
            event.Veto()
            return
        if event.CanVeto() and not self.confirm_discard():
            event.Veto()
            return
        if self.ocr_cancel is not None:
            self.ocr_cancel.set()
        self.stop_timed_flatbed(announce=False)
        self.closed = True
        self.close_scan_watch()
        if getattr(self, "flatbed_search", None) is not None:
            self.flatbed_search.cancel()
        if self.handle is not None:
            self.handle.cancel()
        self.idle_timer.Stop()
        close_jobs = getattr(self, "close_background_jobs", None)
        if close_jobs is not None:
            close_jobs()
        self.tray.dispose()
        if self.__dict__.get("_scribe_host") is not None:
            self._scribe().shutdown()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.end_recovery(keep=self.unsaved and not event.CanVeto())
        self.storage.cleanup()
        event.Skip()

    def window_destroyed(self, event):
        if event.GetEventObject() is self:
            self.stop_timed_flatbed(announce=False)
            self.closed = True
            close_watch = getattr(self, "close_scan_watch", None)
            if close_watch is not None:
                close_watch()
            if self.ocr_cancel is not None:
                self.ocr_cancel.set()
            if self.handle is not None:
                self.handle.cancel()
            close_jobs = getattr(self, "close_background_jobs", None)
            if close_jobs is not None:
                close_jobs()
        event.Skip()


def main():
    from quill.core.net import configure_ssl_trust

    configure_ssl_trust()
    # Then at once: a portable copy confines every path, temp files included,
    # to its own data folder before anything else can ask where to write.
    # (Trust comes first by rule, test_tls_one_check; it writes nothing.)
    scan_paths.enter_portable_mode()
    # Then a queued Data Folder move or family settings restore, before any data
    # read: every family app's main() runs it (quill.core.data_location).
    from quill.core.data_location import apply_pending_at_launch

    apply_pending_at_launch()
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()
    if should_enable_safe_mode(sys.argv[1:], os.environ):
        os.environ["QUILL_SAFE_MODE"] = "1"
    app = wx.App(False)
    # A scanner that cannot be found, or a scan that will not start, is written
    # to the log with its reason; the sentence spoken tells the user it is there.
    from quill.stability.logging_config import configure_logging

    logs = scan_paths.logs_dir()
    log_listener = configure_logging(logs)
    try:
        ScanWindow().launch(hidden="--tray" in sys.argv[1:])
        app.MainLoop()
    finally:
        log_listener.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
