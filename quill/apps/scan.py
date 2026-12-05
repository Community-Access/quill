"""QUILL Scan single-page flatbed workspace."""

import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import perf_counter

import wx
import wx.adv

from quill import get_short_version
from quill.apps.scan_ai import ScanAiMixin
from quill.apps.scan_context_menus import ScanContextMenuMixin
from quill.apps.scan_export import ScanExportMixin
from quill.apps.scan_find import ScanFindMixin
from quill.apps.scan_get_tesseract import GetTesseractMixin
from quill.apps.scan_keyboard import ScanKeyboardMixin
from quill.apps.scan_menus import ScanMenuMixin
from quill.apps.scan_ocr_comparison import ScanOcrComparisonMixin
from quill.apps.scan_ocr_settings import edit_preferences
from quill.apps.scan_status import ScanStatusMixin
from quill.apps.scan_version import BUILD, VERSION
from quill.core.app_version import describe_version
from quill.core.atomic_io import atomic_copy, atomic_output
from quill.io.ocr import OcrCancelledError
from quill.io.scanning import discover_flatbeds, start_flatbed
from quill.io.scanning.document import ScanPage, ScanRecognition
from quill.io.scanning.models import TESSERACT_ID, model
from quill.io.scanning.preferences import find_source, read_default, save_default
from quill.io.scanning.recognition import Preferences, RecognitionError, recognize
from quill.io.scanning.session import read_session, write_session
from quill.platform.announce_engine import AnnouncementEngine
from quill.ui import app_context_help
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.keybinding_parse import KeybindingParseMixin
from quill.ui.keymap_editor import KeymapEditorMixin
from quill.ui.spoken_name import set_spoken_name


class ScanWindow(
    ScanAiMixin,
    ScanOcrComparisonMixin,
    ScanExportMixin,
    ScanKeyboardMixin,
    KeymapEditorMixin,
    KeybindingParseMixin,
    ScanContextMenuMixin,
    ScanFindMixin,
    ScanMenuMixin,
    ScanStatusMixin,
    GetTesseractMixin,
    wx.Frame,
):
    def __init__(self):
        super().__init__(None, title="QUILL Scan", size=dip_size(None, 900, 680))
        self.frame = self
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.storage = TemporaryDirectory(prefix="quill-scan-")
        self.pages = []
        self.current = None
        self._init_scan_keyboard()
        self.settings_path = (
            Path(wx.StandardPaths.Get().GetUserConfigDir()) / "QUILL Scan" / "scanner.json"
        )
        self.ocr_path = self.settings_path.with_name("ocr.json")
        self.ocr = Preferences.load(self.ocr_path)
        self.ocr_cancel = None
        self.preferred = read_default(self.settings_path)
        self.feedback = AnnouncementEngine("prism")
        self.feedback.set_braille_enabled(True)
        self.devices = []
        self.handle = None
        self.busy = False
        self.closed = False
        self.unsaved = False
        self.state = "Ready. Refresh scanners to begin."
        self._last_scan_message = self.state
        app_context_help.activate()
        app_context_help.install(self)
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(wx.StaticText(panel, label="Flat&bed scanner"), 0, wx.ALL, 5)
        self.scanners = wx.Choice(panel, name="Flatbed scanner")
        self.scanners.SetHelpText(
            "Refresh scanners with F4, choose a flatbed with the arrows, then press F5 "
            "to scan. Shift+F10 or the Applications key opens scanner actions."
        )
        layout.Add(self.scanners, 0, wx.EXPAND | wx.ALL, 5)
        layout.Add(wx.StaticText(panel, label="&Pages"), 0, wx.ALL, 5)
        self.page_list = wx.ListBox(panel, name="Scanned pages")
        self.page_list.SetHelpText(
            "Arrow to a page. Press Ctrl+E to edit its text. Shift+F10 or the "
            "Applications key opens page, OCR and save actions."
        )
        self.page_list.Bind(
            wx.EVT_LISTBOX, lambda e: self.select_page(self.page_list.GetSelection())
        )
        self.page_list.SetMinSize(dip_size(self.page_list, -1, 100))
        layout.Add(self.page_list, 1, wx.EXPAND | wx.ALL, 5)
        layout.Add(wx.StaticText(panel, label="&Recognized text"), 0, wx.ALL, 5)
        self.editor = wx.TextCtrl(panel, style=wx.TE_MULTILINE, name="Recognized text")
        self.editor.SetEditable(False)
        self.editor.SetHelpText(
            "Read or edit with standard text keys. Shift+F10 or the Applications "
            "key opens editing, recognition and export actions. Ctrl+S saves the text."
        )
        self.editor.SetMinSize(dip_size(self.editor, -1, 180))
        layout.Add(self.editor, 2, wx.EXPAND | wx.ALL, 5)
        for control in (self.scanners, self.page_list, self.editor):
            set_spoken_name(control, control.GetName())
        panel.SetSizer(layout)
        self.scanners.Bind(wx.EVT_CHOICE, lambda e: self.update())
        self.editor.Bind(wx.EVT_TEXT, self.edited)
        self.editor.Bind(
            wx.EVT_KEY_UP,
            lambda event: (self.refresh_scan_menu_items(), event.Skip()),
        )
        self.editor.Bind(
            wx.EVT_LEFT_UP,
            lambda event: (self.refresh_scan_menu_items(), event.Skip()),
        )
        self._build_ai_line(panel, layout, border=5)
        self._init_scan_find()
        self._init_scan_status_bar()
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(panel, 1, wx.EXPAND)
        root.Add(self.status_panel, 0, wx.EXPAND)
        self.SetSizer(root)
        self.SetMinSize(dip_size(self, 700, 560))
        self._build_scan_menu_bar()
        self._bind_scan_context_menus()
        self.Bind(wx.EVT_CLOSE, self.close)
        self.update()
        self.refresh()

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
        self.scanners.Enable(not self.busy)
        self.refresh_scan_menu_items()
        self.refresh_scan_status()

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
        text = self.editor.GetValue()
        if text == self.current.corrected:
            event.Skip()
            return
        self.current.corrected = text
        self.current.edited = True
        self.unsaved = True
        self.update()
        event.Skip()

    def report(self):
        show_message_box(self.status, "QUILL Scan status", wx.OK, self)

    def say(self, message):
        self.state = message
        self._last_scan_message = message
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
            except ModuleNotFoundError as exc:
                self.devices = []
                if exc.name == "pagescan":
                    message = (
                        "PageScan is missing from this development Python environment. "
                        "Install pneuma-pagescan 0.1.0, then refresh scanners."
                    )
                else:
                    message = "Discovery unavailable. Check PageScan, WIA and scanner drivers."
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

    def confirm_discard(self):
        return (
            not self.unsaved
            or show_message_box(
                "Discard unsaved changes? Save a session or export the pages you want to keep.",
                "QUILL Scan",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            == wx.YES
        )

    def scan(self, recognize, *, another=False):
        index = self.scanners.GetSelection()
        if self.busy or index == wx.NOT_FOUND:
            return
        self.busy = True
        if another:
            self.say(f"Acquiring page {len(self.pages) + 1}.")
        else:
            self.say("Acquiring page.")
        try:
            self.handle = start_flatbed(
                *self.devices[index][1:],
                lambda page, issue: wx.CallAfter(self.acquired, page, issue, recognize),
            )
        except Exception:
            self.finish("Could not start scanning. Refresh scanners and try again.")
        self.update()

    def scan_another_page(self):
        if not self.pages:
            self.say("Scan or open the first page before continuing.")
            return
        self.scan(True, another=True)

    def configure_ocr(self):
        prefs = edit_preferences(self, self.ocr)
        if prefs is not None:
            try:
                prefs.save(self.ocr_path)
            except OSError:
                self.say("Could not save OCR settings. Check folder permissions.")
                return
            self.ocr = prefs
            selected = model(prefs.engine)
            self.say(
                f"Recognition engine set to "
                f"{selected.short_name if selected is not None else prefs.engine}."
            )
            if prefs.engine == TESSERACT_ID:
                self.check_tesseract(offer=True)

    def cancel(self):
        if self.ocr_cancel is not None:
            self.ocr_cancel.set()
        if self.handle is not None:
            self.handle.cancel()
            self.say("Stopping scanner.")
        elif self.ocr_cancel is not None:
            self.say("Stopping OCR recognition.")

    def finish(self, message):
        self.handle = None
        self.busy = False
        self.say(message)

    def acquired(self, page, issue, recognize):
        if self.closed:
            return
        self.handle = None
        if page is None:
            self.finish(issue)
            return
        self.say("Acquisition ended. Saving image.")
        record = ScanPage(Path(self.storage.name) / f"page-{len(self.pages) + 1}.png")

        def spool():
            with atomic_output(record.image, require_nonempty=True) as dest:
                dest.write_bytes(page.to_png())

        def saved(result):
            if result.exception():
                self.finish("Could not store the new image. Check available disk space.")
                return
            self.pages.append(record)
            self.page_list.Append(f"Page {len(self.pages)}")
            if self.current is None:
                self.select_page(0)
            self.unsaved = True
            if not recognize or issue:
                ending = (issue + " Page retained.").strip() if issue else "Page image ready."
                self.finish(f"{ending} Press Ctrl+F5 to scan another page.")
                return
            self.recognize_page(record)

        self.worker(spool, saved)

    def recognize_page(self, record, *, engine=None):
        if record is None:
            self.say("Scan or open a page before recognizing it.")
            return
        prefs = replace(self.ocr, engine=engine) if engine else self.ocr
        self.busy = True
        self.ocr_cancel = Event()
        cancel = self.ocr_cancel

        def recognized(result):
            self.ocr_cancel = None
            if isinstance(result.exception(), OcrCancelledError):
                self.finish("Recognition stopped. The page image is still here.")
                return
            if isinstance(result.exception(), RecognitionError):
                self.finish(f"Image retained. {result.exception()}")
                if prefs.engine == TESSERACT_ID:
                    wx.CallAfter(self.check_tesseract, True)
                return
            if result.exception():
                self.finish(
                    "Image retained. Recognition failed. Check installed Windows OCR languages."
                )
                return
            self.unsaved = True
            recognized_result, elapsed_ms = result.result()
            text = recognized_result.text
            attempt = ScanRecognition.from_result(
                prefs.engine, recognized_result, elapsed_ms=elapsed_ms
            )
            record.remember(attempt)
            if self.current is record and not record.edited:
                selection = self.editor.GetSelection()
                self.editor.ChangeValue(record.corrected)
                self.editor.SetSelection(*selection)
            ready = "Page ready to read." if text else "Image retained. No text recognized."
            self.finish(f"{ready} Press Ctrl+F5 to scan another page.")

        selected = model(prefs.engine)
        label = selected.short_name if selected is not None else prefs.engine
        self.say(f"Image retained. Recognizing with {label}.")

        def work():
            started = perf_counter()
            recognized_result = recognize(record.image, prefs, cancel)
            return recognized_result, round((perf_counter() - started) * 1000)

        self.worker(work, recognized)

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
                        f"QUILL Scan {describe_version(VERSION, build=BUILD)}\n"
                        f"QUILL {get_short_version()}"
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
            links.extend([
                (
                    "RapidOCR and PaddleOCR models",
                    "https://github.com/RapidAI/RapidOCR",
                ),
                (
                    "Granite Docling 258M",
                    "https://huggingface.co/ibm-granite/granite-docling-258M",
                ),
                (
                    "PP-OCRv5 ONNX models",
                    "https://huggingface.co/monkt/paddleocr-onnx",
                ),
                (
                    "PP-OCRv5 OpenVINO models",
                    "https://huggingface.co/mlboydaisuke/PP-OCRv5-OpenVINO",
                ),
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
            buttons = dialog.CreateButtonSizer(wx.OK)
            if buttons is not None:
                layout.Add(buttons, 0, wx.EXPAND | wx.ALL, 5)
            ok = dialog.FindWindowById(wx.ID_OK)
            if ok is not None:
                ok.SetDefault()
            apply_modal_ids(
                dialog,
                affirmative_id=wx.ID_OK,
                cancel_id=wx.ID_OK,
                escape_id=wx.ID_OK,
            )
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
    from quill.ui.window_state import apply_window_geometry

    enable_dpi_awareness()
    app = wx.App(False)
    frame = ScanWindow()
    apply_window_geometry(frame, "quillscan", default_size=tuple(dip_size(frame, 900, 680)))
    frame.Show()
    app.MainLoop()
    return 0
