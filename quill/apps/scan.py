"""QUILL Scan single-page flatbed workspace."""

import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

import wx
import wx.adv

from quill import get_short_version
from quill.apps.scan_book import BookCommands
from quill.apps.scan_feeder import FeederCommands
from quill.apps.scan_get_tesseract import GetTesseractMixin
from quill.apps.scan_inbox import ScanInbox
from quill.apps.scan_ocr_settings import edit_preferences
from quill.apps.scan_page_actions import ScanPageActions
from quill.apps.scan_version import VERSION
from quill.core.atomic_io import atomic_copy, atomic_output
from quill.io.ocr import OcrUnavailableError, ocr_image
from quill.io.scanning import discover_flatbeds, start_flatbed
from quill.io.scanning.preferences import find_source, read_default, save_default
from quill.io.scanning.recognition import Preferences, RecognitionError
from quill.io.scanning.recognition import recognize as recognize_tesseract
from quill.io.scanning.session import read_session, write_session
from quill.io.scanning.working_page import working_image
from quill.platform.announce_engine import AnnouncementEngine
from quill.ui import app_context_help, menu_palette
from quill.ui.dialog_contract import show_message_box, show_modal_dialog
from quill.ui.native_status_bar import native_status_text, sync_native_status_bar
from quill.ui.spoken_name import set_spoken_name


class ScanWindow(
    FeederCommands, BookCommands, ScanInbox, ScanPageActions, GetTesseractMixin, wx.Frame
):
    def __init__(self):
        super().__init__(None, title="QUILL Scan")
        self.frame = self
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.storage = TemporaryDirectory(prefix="quill-scan-")
        self.pages = []
        self.current = None
        self.settings_path = (
            Path(wx.StandardPaths.Get().GetUserConfigDir()) / "QUILL Scan" / "scanner.json"
        )
        self.ocr_path = self.settings_path.with_name("ocr.json")
        self.ocr = Preferences.load(self.ocr_path)
        self.ocr_cancel = None
        self.preferred = read_default(self.settings_path)
        self.feedback = AnnouncementEngine("prism")
        self.devices = []
        self.handle = None
        self.busy = False
        self.closed = False
        self.unsaved = False
        self.state = "Ready. Refresh scanners to begin."
        app_context_help.activate()
        app_context_help.install(self)
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(wx.StaticText(panel, label="&Flatbed scanner"), 0, wx.ALL, 5)
        self.scanners = wx.Choice(panel, name="Flatbed scanner")
        self.scanners.SetHelpText(
            "Refresh scanners with F4, choose a flatbed with the arrows, then press F5 to scan. "
            "Use Scan from feeder for advertised automatic sources."
        )
        layout.Add(self.scanners, 0, wx.EXPAND | wx.ALL, 5)
        layout.Add(wx.StaticText(panel, label="&Pages"), 0, wx.ALL, 5)
        self.page_list = wx.ListBox(panel, name="Scanned pages")
        self.page_list.SetHelpText(
            "Select a page. Use Scan to check its image, rotate, undo or retry OCR. Tab to edit. "
            "Open Batch Inbox page review for OCR states. Ctrl+F searches all page editors."
            " File > Export searchable PDF uses fresh local OCR. Safe copy to share reviews redactions."
        )
        self.page_list.Bind(
            wx.EVT_LISTBOX, lambda e: self.select_page(self.page_list.GetSelection())
        )
        layout.Add(self.page_list, 0, wx.EXPAND | wx.ALL, 5)
        layout.Add(wx.StaticText(panel, label="Recognized &text"), 0, wx.ALL, 5)
        self.editor = wx.TextCtrl(panel, style=wx.TE_MULTILINE, name="Recognized text")
        self.editor.SetEditable(False)
        self.editor.SetHelpText(
            "Read or edit with standard text keys. Control+S saves the current text."
        )
        layout.Add(self.editor, 1, wx.EXPAND | wx.ALL, 5)
        for control in (self.scanners, self.page_list, self.editor):
            set_spoken_name(control, control.GetName())
        panel.SetSizer(layout)
        self.scanners.Bind(wx.EVT_CHOICE, lambda e: self.update())
        self.editor.Bind(wx.EVT_TEXT, self.edited)
        bar = wx.MenuBar()
        self.commands = {}
        for title, entries in [
            (
                "&File",
                [
                    ("open", "&Open scan session...\tCtrl+O", lambda: self.session(False)),
                    ("session", "Save scan &session...\tCtrl+Shift+S", lambda: self.session(True)),
                    ("text", "Save &text...\tCtrl+S", lambda: self.save(False)),
                    ("image", "Save &original page image...", lambda: self.save(True)),
                    ("share", "Safe copy to share...", self.share_page),
                    (
                        "document_text",
                        "Export corrected document text...",
                        self.export_document_text,
                    ),
                    ("pdf", "Export searchable &PDF...", self.export_pdf),
                    ("working", "Save &working image copy...", self.export_working),
                    ("exit", "E&xit", self.Close),
                ],
            ),
            (
                "&Scan",
                [
                    ("refresh", "&Refresh scanners\tF4", self.refresh),
                    ("default", "Set as &default scanner", self.set_default),
                    ("scan", "Quick &scan and read\tF5", lambda: self.scan(True)),
                    ("get_ocr", "&Get Tesseract...", lambda: self.check_tesseract(True)),
                    ("ocr", "&OCR settings...", self.configure_ocr),
                    *self.inbox_commands(),
                    *self.book_commands(),
                    ("feeder", "Scan from feeder...", self.choose_feeder),
                    ("check", "Chec&k this page...", self.check_page),
                    ("left", "Rotate working copy left", lambda: self.turn_page("left")),
                    ("right", "Rotate working copy right", lambda: self.turn_page("right")),
                    ("half", "Rotate working copy 180 degrees", lambda: self.turn_page("half")),
                    ("undo", "Undo working rotation", lambda: self.turn_page("undo")),
                    ("reset", "Reset working orientation", lambda: self.turn_page("reset")),
                    ("review", "Review and replace with retry text...", self.review_retry),
                    (
                        "retry",
                        "Recognize current &page",
                        lambda: self.recognize_page(self.current, retry=True),
                    ),
                    ("raw", "Scan &without OCR\tShift+F5", lambda: self.scan(False)),
                    ("cancel", "S&top scan\tEsc", self.cancel),
                ],
            ),
            (
                "&View",
                [
                    ("editor", "Focus recognized &text\tCtrl+E", self.editor.SetFocus),
                    ("status", "Report &status\tF9", self.report),
                ],
            ),
            (
                "&Help",
                [
                    (
                        "help",
                        "Context &help\tF1",
                        lambda: app_context_help.show_help(wx.Window.FindFocus() or self),
                    ),
                    ("guide", "Open &user guide...\tCtrl+F1", lambda: self.open_doc("userguide")),
                    ("keys", "&Keyboard reference...", lambda: self.open_doc("keyboard-reference")),
                    ("changes", "What’s &new...", lambda: self.open_doc("CHANGELOG")),
                    ("about", "&About QUILL Scan...", self.about),
                ],
            ),
        ]:
            menu = wx.Menu()
            for key, label, action in entries:
                item = menu.Append(wx.ID_ANY, label)
                self.commands[key] = item
                self.Bind(wx.EVT_MENU, lambda e, fn=action: fn(), item)
            if title == "&Help":
                self.palette_id = menu_palette.append_palette_row(self, menu)
            bar.Append(menu, title)
        self.SetMenuBar(bar)
        self.Bind(wx.EVT_CLOSE, self.close)
        self.update()
        self.refresh()

    _show_modal_dialog = staticmethod(show_modal_dialog)

    def _announce(self, message):
        self.feedback.announce(message)

    def open_doc(self, stem):
        base = (
            Path(sys.executable).parent
            if getattr(sys, "frozen", False)
            else Path(__file__).resolve().parents[2] / "standalone" / "quillscan"
        )
        path = base / "docs" / (stem + ".html")
        if not path.is_file() or not wx.LaunchDefaultBrowser(path.as_uri()):
            self.say("Could not open the local guide. Check the docs folder.")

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
        selected = self.scanners.GetSelection() != wx.NOT_FOUND
        enabled = {
            **self.inbox_states(),
            "feeder": not self.busy,
            "book": not self.busy,
            "preset_run": not self.busy,
            "preset_save": selected and not self.busy,
            "find_back": self.find_origin is not None and not self.busy,
            "find_pages": bool(self.pages) and not self.busy,
            "text": bool(self.editor.GetLastPosition()),
            "image": self.current is not None,
            "refresh": not self.busy,
            "open": not self.busy,
            "document_text": bool(self.pages) and not self.busy,
            "pdf": bool(self.pages) and not self.busy,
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
        for key, value in enabled.items():
            self.commands[key].Enable(value)
        self.scanners.Enable(not self.busy)
        language = "English" if self.ocr.language == "eng" else self.ocr.language
        self.status = native_status_text([
            self.scanners.GetStringSelection() or "No scanner selected",
            "Flatbed, 300 DPI grayscale",
            "OCR: Windows" if self.ocr.engine == "Windows OCR" else f"OCR: Tesseract, {language}",
            self.state,
            f"Page {self.page_list.GetSelection() + 1} of {len(self.pages)}",
            "Unsaved work" if self.unsaved else "Ready",
        ])
        bar = sync_native_status_bar(self, self.status)
        if bar:
            bar.SetHelpText("Press F9 to review scanner, acquisition, recognition and page status.")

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

    def refresh(self):
        index = self.scanners.GetSelection()
        previous = self.devices[index][1:] if index != wx.NOT_FOUND else None
        self.busy = True
        self.say("Finding flatbed scanners.")

        def found(result):
            self.busy = False
            try:
                self.devices = result.result()
            except Exception:
                self.devices = []
                message = "Discovery unavailable. Check PageScan, WIA and scanner drivers."
            else:
                message = (
                    "Select a flatbed scanner."
                    if self.devices
                    else "No flatbed found. Check power and Windows Printers & scanners."
                )
            self.scanners.SetItems([d[0] for d in self.devices])
            index = find_source(self.devices, self.preferred or previous)
            self.scanners.SetSelection(index)
            if self.preferred and not result.exception():
                if index == wx.NOT_FOUND:
                    message = "Default scanner unavailable. Refresh or choose another flatbed."
                else:
                    message = f"Default scanner selected: {self.devices[index][0]}."
            self.say(message)

        self.worker(discover_flatbeds, found)

    def scan(self, recognize, book=False, replace_page=None):
        index = self.scanners.GetSelection()
        if self.busy or index == wx.NOT_FOUND:
            return
        self.busy = True
        self.say("Acquiring page.")
        try:
            self.handle = start_flatbed(
                *self.devices[index][1:],
                lambda page, issue: wx.CallAfter(
                    self.acquired, page, issue, recognize, book, replace_page
                ),
            )
        except Exception:
            self.finish("Could not start scanning. Refresh scanners and try again.")
        self.update()

    def configure_ocr(self):
        prefs = edit_preferences(self, self.ocr)
        if prefs is not None:
            try:
                prefs.save(self.ocr_path)
            except OSError:
                self.say("Could not save OCR settings. Check folder permissions.")
                return
            self.ocr = prefs
            self.say(f"Recognition engine set to {prefs.engine}.")
            if prefs.engine == "Tesseract":
                self.check_tesseract(offer=True)

    def cancel(self):
        if self.ocr_cancel is not None:
            self.ocr_cancel.set()
        if self.handle is not None:
            self.handle.cancel()
            self.say("Stopping scanner.")

    def finish(self, message):
        self.handle = None
        self.busy = False
        self.say(message)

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

    def read_working_page(self, record, turns, prefs, stop):
        with working_image(record.working_source, turns) as source:
            if prefs.engine == "Tesseract":
                return recognize_tesseract(source, prefs, stop)
            return ocr_image(source)

    def recognize_page(self, record, retry=False, book=False):
        self.busy = True
        stop = self.ocr_cancel = Event()
        prefs, turns = self.ocr, record.turns
        number = next(i for i, p in enumerate(self.pages, 1) if p is record)
        self.say(
            ("Page stored. Safe to turn the book page. " if book else "")
            + f"Recognizing page {number} with {prefs.engine}. Escape cancels."
        )

        def recognized(result):
            if self.ocr_cancel is not stop:
                return
            self.ocr_cancel = None
            if stop.is_set() or not any(p is record for p in self.pages) or turns != record.turns:
                self.finish(f"Page {number} recognition cancelled. Text retained.")
                return
            if result.exception():
                issue = result.exception()
                record.problem = (
                    str(issue)
                    if isinstance(issue, (RecognitionError, OcrUnavailableError))
                    else "Recognition failed. Check the image and installed OCR languages."
                )
                self.unsaved = True
                self.finish(f"Page {number}. Image retained. {record.problem}")
                return
            self.unsaved = True
            record.problem = ""
            text = result.result().text
            if retry:
                record.attempted = True
                record.candidate = text
                self.finish(
                    f"Page {number} retry ready. Choose Review and replace with retry text."
                )
                return
            record.recognize(text)
            if self.current is record and not record.edited:
                selection = self.editor.GetSelection()
                self.editor.ChangeValue(record.corrected)
                self.editor.SetSelection(*selection)
            self.finish("Page ready to read." if text else "Image retained. No text recognized.")

        self.worker(lambda: self.read_working_page(record, turns, prefs, stop), recognized)

    def save(self, image):
        kind = "PNG image (*.png)|*.png" if image else "Plain text (*.txt)|*.txt"
        with wx.FileDialog(
            self,
            "Save page image" if image else "Save recognized text",
            wildcard=kind,
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if show_modal_dialog(dialog, "Save page") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        try:
            if image:
                atomic_copy(self.current.image, target)
            else:
                with atomic_output(target) as temp:
                    temp.write_text(self.editor.GetValue(), encoding="utf-8")
        except OSError:
            self.say("Save failed. Check the destination and available space.")
            return
        self.say("Page image saved." if image else "Recognized text saved.")

    def session(self, saving):
        if self.busy or (not saving and not self.confirm_discard()):
            return
        label = "Save scan session" if saving else "Open scan session"
        style = (
            wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT if saving else wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
        )
        with wx.FileDialog(
            self, label, wildcard="QUILL Scan session (*.qscan)|*.qscan", style=style
        ) as dialog:
            if show_modal_dialog(dialog, label) != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        self.busy = True
        self.editor.SetEditable(False)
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
                self.page_list.SetItems([f"Page {i + 1}" for i in range(len(self.pages))])
                self.select_page(selected)
                old_storage.cleanup()
            self.unsaved = False
            self.finish("Session saved." if saving else "Session opened.")

        self.worker(task, complete)

    def about(self):
        with wx.Dialog(self, title="About QUILL Scan") as dialog:
            layout = wx.BoxSizer(wx.VERTICAL)
            layout.Add(
                wx.StaticText(
                    dialog,
                    label=(
                        f"QUILL Scan {VERSION} development build\nQUILL {get_short_version()}"
                        "\nCopyright 2026 Jeff Bishop\nScanning by Pneuma Solutions PageScan."
                    ),
                ),
                0,
                wx.ALL,
                10,
            )
            links = [
                (
                    "Tesseract OCR and Apache 2.0 license",
                    "https://github.com/tesseract-ocr/tesseract",
                ),
                ("QUILL project and support", "https://github.com/Community-Access/quill"),
                (
                    "Pneuma Solutions PageScan project",
                    "https://github.com/PneumaSolutions/pagescan",
                ),
                (
                    "PageScan MIT license",
                    "https://github.com/PneumaSolutions/pagescan/blob/v0.1.0/LICENSE",
                ),
                (
                    "PageScan third-party licenses",
                    "https://github.com/PneumaSolutions/pagescan/blob/v0.1.0/THIRD-PARTY-LICENSES.html",
                ),
            ]
            links.extend([
                ("Python runtime and license", "https://docs.python.org/3/license.html"),
                ("wxPython native controls and license", "https://wxpython.org/pages/license/"),
            ])
            notices = Path(sys.executable).parent / "licenses" / "index.html"
            if getattr(sys, "frozen", False) and notices.is_file():
                links.insert(
                    0, ("Read installed open-source license notices offline", notices.as_uri())
                )
            for label, url in links:
                link = wx.adv.HyperlinkCtrl(dialog, wx.ID_ANY, label, url)
                link.SetHelpText("Press Enter to open " + label + " in your browser.")
                layout.Add(link, 0, wx.ALL, 5)
            layout.Add(dialog.CreateButtonSizer(wx.OK), 0, wx.ALL, 5)
            dialog.SetSizerAndFit(layout)
            show_modal_dialog(dialog, "About QUILL Scan")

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
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.storage.cleanup()
        event.Skip()


def main():
    from quill.core.net import configure_ssl_trust

    configure_ssl_trust()
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()
    app = wx.App(False)
    frame = ScanWindow()
    frame.Show()
    app.MainLoop()
    return 0
