"""Read, Diagnose blank page (Ctrl+Shift+B): why Scan judged a page blank.

A page is judged blank before any reading model runs (``page_quality``); with
Skip blank pages on it is skipped, and with it off it is read anyway (a reading
that then finds no text can be diagnosed too). When a
scanner's Windows driver hands Scan an all-white picture of a printed page, the
person hears "looks blank" and has nowhere to go. This window measures the
picture and shows a plain report (``quill.io.scanning.blank_diagnosis``): the
facts, where the page came from, which check judged it, and what to try, with
buttons for the two things most worth trying here: Read it anyway, and Turn off
Skip blank pages. Copy and Save report keep the words; Save diagnostic files
writes a folder only when asked, with the page picture only when ticked.

Nothing is sent anywhere. Outcomes are said through ``say``, which speaks and
brailles (GATE-BRAILLE); the report itself is the focused read-only field, so
the screen reader reads it and Scan does not say it again (GATE-13).
"""

from pathlib import Path

import wx

from quill.apps.scan_context import copy_text
from quill.apps.scan_reading import LOOKED_BLANK_NOTE, BlankPage
from quill.apps.scan_version import BUILD, VERSION
from quill.apps.scan_why_not import BUSY, NO_BLANK
from quill.core.app_version import describe_version
from quill.core.atomic_io import atomic_output
from quill.io.scanning import twain
from quill.io.scanning.acquisition import API, COLOR, DPI, TWAIN_API, PageSource
from quill.io.scanning.blank_diagnosis import diagnose, report, save_files
from quill.io.scanning.models import engine_label
from quill.stability.redaction import redact_home_folder
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

__all__ = ["BlankDiagnosisDialog", "DiagnosticFilesDialog", "ScanBlankDiagnosis", "flatbed_source"]

TITLE = "Diagnose blank page"
FILES_TITLE = "Save diagnostic files"
#: The picture checkbox's words: what ticking it means, before anyone ticks it.
PICTURE_LABEL = "Include the &page picture (it may show private information)"


def flatbed_source(name, device, source, *, dpi=DPI, color=COLOR):
    """What a flatbed scan asks for, and by which route: WIA or TWAIN."""
    api = TWAIN_API if twain.is_twain(device, source) else API
    return PageSource("flatbed", name, dpi=dpi, color=color, api=api)


class BlankDiagnosisDialog(wx.Dialog):
    """The report, read only, with what can be done about it."""

    def __init__(self, window, found, target):
        super().__init__(window, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.window, self.found, self.target = window, found, target
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="Re&port:"), 0, wx.LEFT | wx.TOP, 8)
        self.body = wx.TextCtrl(
            self,
            value=report(found),
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 640, 360),
        )
        self.body.SetHelpText(
            "Why Scan judged this page blank: the picture's measurements, where it came "
            "from, the check that was used, and what to try next."
        )
        root.Add(self.body, 1, wx.EXPAND | wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        buttons = (
            ("copy", "&Copy", "Put the report on the clipboard.", self.on_copy),
            ("save", "Sa&ve report...", "Save the report as a text file.", self.on_save),
            (
                "read",
                "R&ead it anyway",
                "Bring the page back if it was skipped, and read it with the blank check "
                "ignored, using your chosen reading model.",
                self.on_read,
            ),
            (
                "skip",
                "Turn &off Skip blank pages",
                "From now on Scan will read every page, even ones that look blank, "
                "instead of skipping them. Turn it on again in Scan, Scanning options.",
                self.on_skip,
            ),
            (
                "files",
                "Save &diagnostic files...",
                "Write the report and its measurements to a folder you choose. The page "
                "picture goes in only if you check the box for it. Nothing is sent.",
                self.on_files,
            ),
        )
        self.buttons = {}
        for key, label, help_text, handler in buttons:
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, handler)
            row.Add(button, 0, wx.RIGHT, 6)
            self.buttons[key] = button
        self.buttons["skip"].Enable(bool(window.options.skip_blank))
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close this window.")
        row.Add(close, 0)
        root.Add(row, 0, wx.ALL, 8)
        apply_modal_ids(self, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        self.SetSizerAndFit(root)
        self.body.SetFocus()

    def on_copy(self, _event=None):
        self.window.say(
            "Report copied." if copy_text(self.body.GetValue()) else "Clipboard unavailable."
        )

    def on_save(self, _event=None):
        self.window.save_blank_report(self.found)

    def on_read(self, _event=None):
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        self.window.read_blank_anyway(self.target)

    def on_skip(self, _event=None):
        if self.window.options.skip_blank:
            self.window.flip_option("skip_blank")
        self.buttons["skip"].Enable(False)
        self.body.SetFocus()

    def on_files(self, _event=None):
        self.window.save_blank_files(self.found, self.target)


class DiagnosticFilesDialog(wx.Dialog):
    """What Save diagnostic files writes, and the picture, off unless ticked."""

    def __init__(self, parent):
        super().__init__(parent, title=FILES_TITLE)
        root = wx.BoxSizer(wx.VERTICAL)
        words = wx.StaticText(
            self,
            label=(
                "Scan writes a new folder inside the folder you choose next: the report "
                "and a file of its measurements. Folder names in them under your user "
                "folder are replaced with [PATH]. Nothing is sent anywhere."
            ),
        )
        words.Wrap(dip_size(self, 460, 0).width)
        root.Add(words, 0, wx.ALL, 8)
        self.picture = wx.CheckBox(self, label=PICTURE_LABEL)
        self.picture.SetValue(False)
        self.picture.SetHelpText(
            "Off unless you check it. The page picture shows whatever was on the glass, "
            "which may include names, addresses, numbers or signatures."
        )
        root.Add(self.picture, 0, wx.ALL, 8)
        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        root.Add(buttons, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.SetSizerAndFit(root)
        self.picture.SetFocus()


def diagnosable(page):
    """Whether *page* is one Diagnose blank page can explain.

    Judged blank and not read (skipped, or flagged); or, with Skip blank pages
    off, read anyway because it looked blank, and the reading found no text.
    """
    if page.reading is None:
        return "Blank page." in page.notes
    return LOOKED_BLANK_NOTE in page.notes and not (page.reading.text or "").strip()


class ScanBlankDiagnosis:
    def diagnose_commands(self):
        return [("diagnose_blank", "Diagnose blank page...", self.diagnose_blank)]

    def blank_target(self):
        """The page to diagnose: the current page if it was judged blank, else the last."""
        page = self.current
        if page is not None and any(p is page for p in self.pages) and diagnosable(page):
            number = next(i for i, p in enumerate(self.pages, 1) if p is page)
            engine = page.reading.model_id if page.reading is not None else self.ocr.engine
            return BlankPage(page, number, None, engine)
        last = getattr(self, "last_blank", None)
        if last is None or not diagnosable(last.record):
            return None  # read since (with text), so no longer a blank page
        return last

    def diagnose_blank(self):
        target = self.blank_target()
        if target is None:
            self.say(NO_BLANK)
            return
        record = target.record
        skipped = not any(p is record for p in self.pages)
        source = record.acquired or (
            PageSource("file", file_name=Path(record.source_file).name)
            if record.source_file
            else PageSource("unknown")
        )

        def measure():
            return diagnose(
                record.working_source,
                page_number=target.number,
                skipped=skipped,
                source=source,
                engine=engine_label(target.engine),
                app_version=describe_version(VERSION, build=BUILD),
                read=record.reading is not None,
            )

        def measured(result):
            if result.exception():
                self.say(f"Could not measure page {target.number}. {result.exception()}")
                return
            dialog = BlankDiagnosisDialog(self, result.result(), target)
            try:
                show_modal_dialog(dialog, TITLE)
            finally:
                dialog.Destroy()

        self.worker(measure, measured)

    def read_blank_anyway(self, target):
        """Bring a skipped page back, then read it with the blank check ignored."""
        if self.busy:
            self.say(BUSY)
            return
        record = target.record
        if not any(p is record for p in self.pages):
            index = target.index if target.index is not None else len(self.pages)
            self.pages.insert(min(index, len(self.pages)), record)
            self.redraw_pages(record)
        self.recognize_page(record, retry=True)

    def save_blank_report(self, found):
        with wx.FileDialog(
            self,
            "Save blank page report",
            defaultFile=f"QUILL Scan blank page {found.page_number}.txt",
            wildcard="Text (*.txt)|*.txt",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if show_modal_dialog(dialog, "Save blank page report") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        try:
            with atomic_output(target) as temp:
                temp.write_text(redact_home_folder(report(found)), encoding="utf-8")
        except OSError as error:
            self.say(f"Report not saved. {error.strerror or error}")
            return
        self.say(f"Report saved as {target.name}.")

    def save_blank_files(self, found, target):
        choice = DiagnosticFilesDialog(self)
        try:
            if show_modal_dialog(choice, FILES_TITLE) != wx.ID_OK:
                return
            with_picture = choice.picture.GetValue()
        finally:
            choice.Destroy()
        with wx.DirDialog(self, "Choose where to save the diagnostic files") as dialog:
            if show_modal_dialog(dialog, FILES_TITLE) != wx.ID_OK:
                return
            folder = Path(dialog.GetPath())
        picture = target.record.working_source if with_picture else None
        try:
            written = save_files(folder, found, picture=picture)
        except OSError as error:
            self.say(f"Diagnostic files not saved. {error.strerror or error}")
            return
        what = (
            "the report, its measurements and the page picture"
            if with_picture
            else ("the report and its measurements, without the page picture")
        )
        self.say(f"Saved {what} in the folder {written.name}.")
