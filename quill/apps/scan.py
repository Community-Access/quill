"""QUILL Scan single-page flatbed workspace."""

import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import partial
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
from quill.apps.scan_edit import EditCommands
from quill.apps.scan_feeder import FeederCommands
from quill.apps.scan_find import FindRepeat
from quill.apps.scan_flatbeds import FlatbedSearch
from quill.apps.scan_get_tesseract import GetTesseractMixin
from quill.apps.scan_go import ScanGo
from quill.apps.scan_inbox import ScanInbox
from quill.apps.scan_menu_table import ScanMenus
from quill.apps.scan_ocr_compare import OcrComparison
from quill.apps.scan_ocr_settings import edit_preferences
from quill.apps.scan_page_actions import ScanPageActions
from quill.apps.scan_phone_wifi import ScanPhoneWifi
from quill.apps.scan_proofread import ScanProofread
from quill.apps.scan_reading import ScanReading
from quill.apps.scan_reading_view import ScanReadingView
from quill.apps.scan_recovery import SessionRecovery
from quill.apps.scan_repeat import RepeatMessage
from quill.apps.scan_scribe import ScanScribeMixin
from quill.apps.scan_source import SourceGroup
from quill.apps.scan_system import ScanSystem
from quill.apps.scan_tray import ScanTray
from quill.core.atomic_io import atomic_output
from quill.core.sound_events import SoundEvent
from quill.io.scanning import discover_flatbeds, scan_paths, start_flatbed
from quill.io.scanning.models import TESSERACT_ID, engine_label, legacy_engine_id
from quill.io.scanning.options import ScanOptions
from quill.io.scanning.preferences import find_source, read_default, save_default
from quill.io.scanning.recognition import Preferences
from quill.io.scanning.session import read_session, write_session
from quill.platform.announce_engine import AnnouncementEngine
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui import app_context_help
from quill.ui.companion_cues import init_app_sound, post_cue
from quill.ui.dialog_contract import show_message_box, show_modal_dialog
from quill.ui.spoken_name import set_spoken_name

_log = logging.getLogger(__name__)


def scanners_found_message(names):
    """What a finished search says: how many flatbeds, and which one when there is one."""
    if not names:
        # "and", not "&": this text also lands on a status cell that reads "&" as a key marker.
        return "No flatbed scanner found. Check power, then Windows Printers and scanners."
    if len(names) == 1:
        return f"1 flatbed scanner found and selected: {names[0]}. Press F5 to scan."
    return f"{len(names)} flatbed scanners found. Choose one in Flatbed scanner, then press F5."


#: The family AI menu's own rows: they dim by the family rule, not Scan's.
FAMILY_AI_KEYS = frozenset(COMMAND_KEYS.values())


#: F1 in the page list (Shift+F10 and F6 are added after it, as for every area).
PAGE_LIST_HELP = (
    "The pages of this document. Up and Down Arrow choose a page, and Tab moves to "
    "its text. Delete removes the selected page, and Ctrl+Z brings it back."
)


class ScanWindow(
    ScanReading,
    ScanReadingView,
    ScanCamera,
    ScanPhoneWifi,
    ScanBackground,
    ScanSystem,
    ScanGo,
    ScanDescribe,
    ScanArrivals,
    ScanAfterwards,
    ScanProofread,
    FeederCommands,
    BookCommands,
    ScanInbox,
    ScanPageActions,
    ScanScribeMixin,
    ScanConnect,
    SessionRecovery,
    OcrComparison,
    GetTesseractMixin,
    EditCommands,
    FindRepeat,
    RepeatMessage,
    ScanAiMixin,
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
        # %APPDATA%\QUILL Scan installed; the portable copy's own data folder
        # otherwise, so a portable copy never writes to this computer's AppData.
        self.settings_path = scan_paths.config_dir() / "scanner.json"
        self.ocr_path = self.settings_path.with_name("ocr.json")
        self.ocr = Preferences.load(self.ocr_path)
        self.options_path = self.settings_path.with_name("options.json")
        self.options = ScanOptions.load(self.options_path)
        self.first_model_note = self.choose_first_model()
        self.ocr_cancel = None
        self.preferred = read_default(self.settings_path)
        self.feedback = AnnouncementEngine("prism")
        init_app_sound(app_id="quillscan", app_name="QUILL Scan")
        self.devices = []
        self.handle = None
        self.flatbed_search = FlatbedSearch(self, wx.CallAfter) if sys.platform == "win32" else None
        self.busy = False
        self.closed = False
        self.scribe_jobs_started = False
        self.unsaved = False
        self.state = "Ready. Refresh scanners to begin."
        app_context_help.activate()
        app_context_help.install(self)
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.source = SourceGroup(self, panel, layout)  # Get pages from, and the watch
        # B, not F: Alt+F is the File menu's, and a control claiming the same
        # letter takes the key from the menu bar without a word.
        layout.Add(wx.StaticText(panel, label="Flatbed s&canner"), 0, wx.ALL, 5)
        self.scanners = wx.Choice(panel, name="Flatbed scanner")
        self.scanners.SetHelpText(
            "F4 refreshes the list, including Windows WIA and TWAIN sources. "
            "Choose with the arrows and press F5 to scan. "
            "Use Scan from feeder for advertised automatic sources."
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
        self.Bind(wx.EVT_CLOSE, self.close)
        self.update()
        self.refresh()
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
            save_default(self.settings_path, device, source)
        except OSError:
            self.say("Could not save the default scanner. Check settings folder permissions.")
            return
        self.preferred = (device, source)
        self.say(f"Default scanner set to {name}.")

    def update(self):
        page = self.current
        self.preview.show_file(page and page.image, page.turns if page else 0)
        self.update_heading()
        selected = self.scanners.GetSelection() != wx.NOT_FOUND
        enabled = {
            **self.inbox_states(),
            "feeder": not self.busy,
            **self.recovery_states(),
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
            "refresh": not self.busy,
            "open": not self.busy,
            "document_text": bool(self.pages) and not self.busy,
            "pdf": bool(self.pages) and not self.busy,
            "scribe_page": self.current_page_scribe_allowed() and not self.busy,
            "scribe_file": not self.busy,
            "scribe_jobs": self.scribe_jobs_started,
            "session": bool(self.pages) and not self.busy,
            "scan": selected and not self.busy,
            "default": selected and not self.busy,
            "raw": selected and not self.busy,
            "get_ocr": not self.busy,
            "ocr": not self.busy,
            **dict.fromkeys(
                ("check", "left", "right", "half", "share", "working", "retry"),
                self.current is not None and not self.busy,
            ),
            "undo": bool(self.current and self.current.history) and not self.busy,
            "reset": bool(self.current and self.current.turns) and not self.busy,
            "review": self.current is not None
            and self.current.candidate is not None
            and not self.busy,
            "cancel": self.handle is not None or self.ocr_cancel is not None,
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

    def report(self):
        show_message_box(self.status, "QUILL Scan status", wx.OK, self)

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
        if self.busy:
            return
        index = self.scanners.GetSelection()
        previous = self.devices[index][1:] if index != wx.NOT_FOUND else None
        self.busy = True
        # Windows also asks installed TWAIN sources, in a child, beside this search.
        twain_rows = getattr(self, "flatbed_search", None)
        if twain_rows is not None:
            twain_rows.start(self.preferred or previous, quiet)
        if not quiet:  # the watch: a found scanner says so; a search says nothing
            self.say("Finding flatbed scanners.")

        def found(result):
            self.busy = False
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
                message = scanners_found_message([d[0] for d in self.devices])
            wia = self.devices
            wanted = self.preferred or previous
            # TWAIN rows (if the probe already answered) go after WIA's, so every
            # rule below still counts WIA scanners and indexes them unchanged.
            if twain_rows is not None:
                self.devices = twain_rows.merge(wia)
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
                name, device, source = wia[0]
                try:
                    save_default(self.settings_path, device, source)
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
                self.say(self.source.found(self.devices, failed, message))
            if then is not None and failed is None and index != wx.NOT_FOUND:
                then()

        self.worker(discover_flatbeds, found)

    def scan(self, recognize, book=False, replace_page=None):
        index = self.scanners.GetSelection()
        if self.busy or index == wx.NOT_FOUND:
            return
        self.busy = True
        self.cue(SoundEvent.PRINT_STARTED)
        self.say("Acquiring page.")
        try:
            self.handle = start_flatbed(
                *self.devices[index][1:],
                lambda page, issue: wx.CallAfter(
                    self.acquired, page, issue, recognize, book, replace_page
                ),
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
        self.hold_or_say(message)

    def acquired(self, page, issue, recognize, book=False, replace_page=None):
        if self.closed:
            return
        self.handle = None
        if page is None:
            self.finish(issue)
            return
        self.say("Acquisition ended. Saving image.")
        record = self.new_capture_record()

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
            self.pages.append(record)
            self.page_list.Append(f"Page {len(self.pages)}")
            if self.current is None:
                self.select_page(0)
            self.unsaved = True
            if not recognize or issue:
                self.finish((issue + " Page retained.").strip() if issue else "Page image ready.")
                return
            self.recognize_page(record, book=book)

        self.worker(spool, saved)

    def session(self, saving):
        if self.busy or (not saving and not self.confirm_discard()):
            return
        label = "Save scan session" if saving else "Open scan session"
        style = (
            wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT if saving else wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
        )
        named = self.save_dialog_defaults(".qscan") if saving else {}
        with wx.FileDialog(
            self, label, wildcard="QUILL Scan session (*.qscan)|*.qscan", style=style, **named
        ) as dialog:
            if show_modal_dialog(dialog, label) != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
            if saving:
                self.remember_folder(target)
        self.busy = True
        self.editor.SetEditable(False)
        in_pages = self.page_list.HasFocus()
        self.page_list.Disable()
        self.say(label + " in progress.")
        staged = None
        if saving:
            self.current.selection = self.editor.GetSelection()
            snapshot = [replace(page) for page in self.pages]
            selected = self.page_list.GetSelection()
            task = partial(write_session, target, snapshot, selected)
        else:
            staged = TemporaryDirectory(prefix="quill-scan-")
            task = partial(read_session, target, Path(staged.name))

        def complete(result):
            self.page_list.Enable()
            if in_pages and not self.page_list.HasFocus():
                # Disabling the focused list moved or dropped the keyboard's focus.
                # Put it back where the command was given, or Alt and every other
                # key land somewhere the user did not go.
                self.page_list.SetFocus()
            self.editor.SetEditable(self.current is not None)
            if result.exception():
                if staged:
                    staged.cleanup()
                self.finish("Session operation failed. Check the file, free space and permissions.")
                return
            if staged:
                old_storage = self.storage
                self.pages, selected = result.result()
                self.storage = staged
                self.move_history = ()
                self.current = None
                self.page_list.SetItems([p.label(i) for i, p in enumerate(self.pages, 1)])
                self.select_page(selected)
                old_storage.cleanup()
            self.unsaved = False
            self.finish("Session saved." if saving else "Session opened.")

        self.worker(task, complete)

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
        self.closed = True
        if getattr(self, "flatbed_search", None) is not None:
            self.flatbed_search.cancel()
        if self.handle is not None:
            self.handle.cancel()
        self.idle_timer.Stop()
        self.tray.dispose()
        if self.__dict__.get("_scribe_host") is not None:
            self._scribe().shutdown()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.end_recovery(keep=self.unsaved and not event.CanVeto())
        self.storage.cleanup()
        event.Skip()


def main():
    from quill.core.net import configure_ssl_trust

    configure_ssl_trust()
    # Then at once: a portable copy confines every path, temp files included,
    # to its own data folder before anything else can ask where to write.
    # (Trust comes first by rule, test_tls_one_check; it writes nothing.)
    scan_paths.enter_portable_mode()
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
        ScanWindow().tray.launch(hidden="--tray" in sys.argv[1:])
        app.MainLoop()
    finally:
        log_listener.stop()
    return 0
