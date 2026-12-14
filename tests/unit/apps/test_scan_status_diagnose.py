"""QUILL Scan 1.1: Add files, the status window's Copy Text, and Diagnose blank page.

Real wx windows on the session App; the file dialogs, the clipboard and the
reading models are fakes, so nothing touches this computer's clipboard, files
outside tmp_path, or a scanner.
"""

from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.apps import scan_diagnose, scan_inbox, scan_status
from quill.apps.scan_reading import ScanReading
from quill.apps.scan_version import BUILD, VERSION
from quill.io.ocr import OcrLine, OcrResult
from quill.io.scanning.acquisition import API, COLOR, DPI, PageSource
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.document import ScanPage
from quill.io.scanning.models import RAPIDOCR_V6_ID
from quill.io.scanning.options import ScanOptions
from quill.io.scanning.recognition import Preferences

wx = pytest.importorskip("wx")


def inline(task, callback):
    future = Future()
    try:
        future.set_result(task())
    except Exception as error:  # noqa: BLE001 - delivered like the pool does
        future.set_exception(error)
    callback(future)


def click(button):
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.ProcessWindowEvent(event)


def access_keys(window):
    keys = []
    for child in window.GetChildren():
        label = child.GetLabel()
        if "&" in label and not label.endswith("&"):
            keys.append(label[label.index("&") + 1].lower())
    return keys


class Window(scan_diagnose.ScanBlankDiagnosis, ScanReading, wx.Frame):
    """Scan's reading and diagnosis on a bare frame, with an inline worker."""

    def __init__(self, tmp_path, options=None, table=None):
        wx.Frame.__init__(self, None)
        self.pages, self.current, self.busy = [], None, False
        self.said, self.move_history, self.flipped = [], [], []
        self.table = table or {}
        self.ocr = Preferences(engine=RAPIDOCR_V6_ID)
        self.ocr_path = tmp_path / "ocr.json"
        self.options = options or ScanOptions(auto_turn=False)
        self.editor = SimpleNamespace(
            ChangeValue=lambda value: None,
            GetSelection=lambda: (0, 0),
            SetSelection=lambda *a: None,
        )
        self.ocr_cancel, self.unsaved = None, False
        self.status = "Ready."
        self.worker = inline

    def read_working_page(self, record, turns, prefs, stop):
        return self.table[prefs.engine]

    def finish(self, message):
        self.busy = False
        self.said.append(message)

    say = finish

    def remove_record(self, record):
        self.pages.remove(record)

    def remember(self, undo):
        self.move_history.append(undo)

    def redraw_pages(self, focus):
        self.current = focus

    def flip_option(self, option):
        self.flipped.append(option)
        self.options = ScanOptions(auto_turn=False, **{option: not getattr(self.options, option)})


def white_page(tmp_path, source=None):
    path = tmp_path / "white.png"
    Image.new("L", (120, 160), 255).save(path)
    return ScanPage(path, acquired=source)


@pytest.fixture
def frames(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText stores nothing without one
    made = []
    yield made
    for frame in made:
        frame.Destroy()


def scanned_blank(tmp_path, frames, options=None, table=None):
    window = Window(tmp_path, options, table)
    frames.append(window)
    source = PageSource("flatbed", "Canon LiDE 120", dpi=DPI, color=COLOR, api=API)
    window.pages = [white_page(tmp_path, source)]
    window.current = window.pages[0]
    window.recognize_page(window.pages[0])
    return window


@pytest.fixture
def shown(monkeypatch):
    """Every modal shown, by title; each answers with what the test sets."""
    seen = []
    answers = {}

    def show(dialog, title):
        seen.append((title, dialog))
        answer = answers.get(title, wx.ID_CANCEL)
        return answer(dialog) if callable(answer) else answer

    monkeypatch.setattr(scan_diagnose, "show_modal_dialog", show)
    return SimpleNamespace(seen=seen, answers=answers)


# -- blank pages say which check judged them -------------------------------------------


def test_a_skipped_blank_page_says_who_judged_it_and_offers_the_diagnosis(tmp_path, frames):
    window = scanned_blank(tmp_path, frames)
    assert window.pages == []
    said = window.said[-1]
    assert said.startswith("Page 1 looks blank, so Scan skipped it.")
    assert "Scan's blank check judged it before RapidOCR v6 Small could read it." in said
    assert "Page, Arrange, Undo last arrangement brings it back." in said
    assert "Read, Diagnose blank page (Ctrl+Shift+B)" in said
    assert window.blank_target().index == 0


# -- Diagnose blank page ------------------------------------------------------------------


def test_diagnose_shows_the_report_for_the_skipped_page(tmp_path, frames, shown):
    window = scanned_blank(tmp_path, frames)
    window.diagnose_blank()
    title, dialog = shown.seen[-1]
    assert title == "Diagnose blank page"
    text = dialog.body.GetValue()
    assert "Scan judged this page blank and skipped it before reading." in text
    assert "Flatbed scanner Canon LiDE 120" in text
    assert "It never ran, because the page was judged blank before reading." in text
    assert f"QUILL Scan {VERSION} (build {BUILD})" in text
    assert dialog.body.GetHelpText()
    assert all(button.GetHelpText() for button in dialog.buttons.values())
    keys = access_keys(dialog)
    assert len(keys) == len(set(keys)), keys


def test_diagnose_with_nothing_blank_says_why(tmp_path, frames, shown):
    window = Window(tmp_path)
    frames.append(window)
    window.diagnose_blank()
    assert shown.seen == []
    assert window.said == [scan_diagnose.NO_BLANK]


def test_read_it_anyway_brings_the_page_back_and_reads_it(tmp_path, frames, shown):
    table = {
        RAPIDOCR_V6_ID: OcrResult(text="Dear Jeff", engine="x", lines=[OcrLine("Dear Jeff", 95)])
    }
    window = scanned_blank(tmp_path, frames, table=table)
    record = window.blank_target().record
    shown.answers["Diagnose blank page"] = lambda dialog: click(dialog.buttons["read"]) or 0
    window.diagnose_blank()
    assert window.pages == [record]
    assert record.corrected == "Dear Jeff"
    assert window.said[-1] == "Page 1 read again. The new reading is now its text."
    window.move_history[-1]()  # the old undo no longer adds a second copy
    assert window.pages == [record]


def test_turn_off_skip_blank_pages_from_the_report(tmp_path, frames, shown):
    window = scanned_blank(tmp_path, frames)

    def press(dialog):
        click(dialog.buttons["skip"])
        assert not dialog.buttons["skip"].IsEnabled()
        return wx.ID_CANCEL

    shown.answers["Diagnose blank page"] = press
    window.diagnose_blank()
    assert window.flipped == ["skip_blank"]


def test_turn_off_skip_blank_pages_says_pages_will_be_read(tmp_path, frames, shown):
    window = scanned_blank(tmp_path, frames)
    window.diagnose_blank()
    _title, dialog = shown.seen[-1]
    help_text = dialog.buttons["skip"].GetHelpText()
    assert "read every page" in help_text
    assert "Read every page from now on" in dialog.body.GetValue()


def test_with_skipping_off_a_blank_looking_page_is_read_and_can_be_diagnosed(
    tmp_path, frames, shown
):
    empty = {RAPIDOCR_V6_ID: OcrResult(text="", engine="x", lines=[])}
    window = scanned_blank(tmp_path, frames, ScanOptions(auto_turn=False, skip_blank=False), empty)
    record = window.current
    assert window.pages == [record] and record.reading is not None
    assert "It looked blank to Scan's check and was read anyway" in window.said[-1]
    assert window.blank_target().record is record
    window.diagnose_blank()
    _title, dialog = shown.seen[-1]
    text = dialog.body.GetValue()
    assert "read it anyway, because Skip blank pages is off" in text
    assert "RapidOCR v6 Small ran and found no text." in text
    assert "It never ran" not in text
    assert not dialog.buttons["skip"].IsEnabled()  # already off


def test_copy_puts_the_report_on_the_clipboard(tmp_path, frames, shown, monkeypatch):
    window = scanned_blank(tmp_path, frames)
    copied = []
    monkeypatch.setattr(scan_diagnose, "copy_text", lambda text: copied.append(text) or True)
    shown.answers["Diagnose blank page"] = lambda dialog: click(dialog.buttons["copy"]) or 0
    window.diagnose_blank()
    assert copied[0].startswith("Blank page diagnosis, page 1")
    assert window.said[-1] == "Report copied."


def test_save_report_writes_the_text(tmp_path, frames, shown, monkeypatch):
    window = scanned_blank(tmp_path, frames)
    target = tmp_path / "report.txt"

    class FileDialog:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def GetPath(self):  # noqa: N802 - wx's name
            return str(target)

    monkeypatch.setattr(scan_diagnose.wx, "FileDialog", FileDialog)
    shown.answers["Save blank page report"] = wx.ID_OK
    shown.answers["Diagnose blank page"] = lambda dialog: click(dialog.buttons["save"]) or 0
    window.diagnose_blank()
    assert target.read_text(encoding="utf-8").startswith("Blank page diagnosis, page 1")
    assert window.said[-1] == "Report saved as report.txt."


@pytest.mark.parametrize("tick", [False, True])
def test_diagnostic_files_leave_the_picture_out_unless_ticked(
    tmp_path, frames, shown, monkeypatch, tick
):
    window = scanned_blank(tmp_path, frames)
    out = tmp_path / "out"
    out.mkdir()

    class DirDialog:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def GetPath(self):  # noqa: N802 - wx's name
            return str(out)

    def choose(dialog):
        assert dialog.picture.GetValue() is False  # off until ticked
        assert "private information" in dialog.picture.GetLabel()
        dialog.picture.SetValue(tick)
        return wx.ID_OK

    monkeypatch.setattr(scan_diagnose.wx, "DirDialog", DirDialog)
    shown.answers["Save diagnostic files"] = lambda dialog: (
        choose(dialog) if isinstance(dialog, scan_diagnose.DiagnosticFilesDialog) else wx.ID_OK
    )
    shown.answers["Diagnose blank page"] = lambda dialog: click(dialog.buttons["files"]) or 0
    window.diagnose_blank()
    (folder,) = out.iterdir()
    names = sorted(p.name for p in folder.iterdir())
    expected = ["measurements.json", "report.txt"] + (["page 1.png"] if tick else [])
    assert names == sorted(expected)
    assert window.said[-1].startswith("Saved the report")


def test_diagnostic_files_cancelled_write_nothing(tmp_path, frames, shown):
    window = scanned_blank(tmp_path, frames)
    shown.answers["Diagnose blank page"] = lambda dialog: click(dialog.buttons["files"]) or 0
    before = set(tmp_path.iterdir())
    window.diagnose_blank()
    assert set(tmp_path.iterdir()) == before


# -- the status window and Copy Text ----------------------------------------------------------


def status_window(tmp_path, frames, text="Dear Jeff, thank you."):
    window = Window(tmp_path)
    frames.append(window)
    page = ScanPage(tmp_path / "p.png")
    page.recognize(text)
    page.reading = ScanRecognition(model_id=RAPIDOCR_V6_ID, engine="rapidocr", text=text)
    window.pages, window.current = [page], page
    window.status = "Page 1 ready to read."
    return window


def test_status_names_the_chosen_model_and_the_one_that_read_the_page(tmp_path, frames):
    window = status_window(tmp_path, frames)
    text = scan_status.status_text(window)
    name = scan_status.model_name(RAPIDOCR_V6_ID)
    assert text.splitlines() == [
        "Status: Page 1 ready to read.",
        f"Reading model chosen: {name}.",
        f"Page 1 of 1: read by {name}.",
    ]


def test_status_says_a_skipped_page_was_judged_before_reading(tmp_path, frames):
    window = scanned_blank(tmp_path, frames)
    text = scan_status.status_text(window)
    assert (
        "Page 1 was skipped as blank by Scan's blank check before RapidOCR v6 Small could "
        "read it. Read, Diagnose blank page says why."
    ) in text


def test_copy_text_button_copies_the_page_and_says_so(tmp_path, frames, monkeypatch):
    window = status_window(tmp_path, frames)
    copied = []
    monkeypatch.setattr(scan_status, "copy_text", lambda text: copied.append(text) or True)
    dialog = scan_status.ScanStatusDialog(window, scan_status.status_text(window))
    try:
        assert dialog.copy.GetLabel() == "Copy &Text"
        assert dialog.copy.GetHelpText()
        keys = access_keys(dialog)
        assert len(keys) == len(set(keys)), keys
        click(dialog.copy)
    finally:
        dialog.Destroy()
    assert copied == ["Dear Jeff, thank you."]
    assert window.said == ["Page text copied, 4 words."]


def test_copy_text_with_no_text_or_no_clipboard_says_so(tmp_path, frames, monkeypatch):
    window = status_window(tmp_path, frames, text="")
    scan_status.copy_page_text(window)
    assert window.said == ["This page has no recognized text to copy."]
    window = status_window(tmp_path, frames)
    monkeypatch.setattr(scan_status, "copy_text", lambda text: False)
    scan_status.copy_page_text(window)
    assert window.said == ["Clipboard unavailable."]


def test_report_status_opens_the_status_window(tmp_path, frames, monkeypatch):
    window = status_window(tmp_path, frames)
    seen = []
    monkeypatch.setattr(
        scan_status, "show_modal_dialog", lambda dialog, title: seen.append((title, dialog)) or 0
    )
    scan_status.show_status(window)
    assert seen[0][0] == "QUILL Scan status"
    assert "read by" in seen[0][1].body.GetValue()


# -- Add files --------------------------------------------------------------------------------


class FakeFileDialog:
    made = []

    def __init__(self, parent, message, wildcard="", style=0):
        self.message, self.wildcard, self.style = message, wildcard, style
        FakeFileDialog.made.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def GetPaths(self):  # noqa: N802 - wx's name
        return [r"C:\qs\test.png", r"C:\qs\letter.pdf"]


def test_add_files_hands_the_chosen_files_to_the_same_path_as_paste(monkeypatch):
    added = []
    window = SimpleNamespace(busy=False)
    window.add_pictures = lambda paths, *a, **k: added.append(paths)
    monkeypatch.setattr(scan_inbox.wx, "FileDialog", FakeFileDialog)
    monkeypatch.setattr(scan_inbox, "show_modal_dialog", lambda dialog, title: wx.ID_OK)
    scan_inbox.ScanInbox.import_images(window)
    assert added == [[Path(r"C:\qs\test.png"), Path(r"C:\qs\letter.pdf")]]
    made = FakeFileDialog.made[-1]
    assert made.style & wx.FD_MULTIPLE
    for suffix in ("*.png", "*.jpg", "*.tif", "*.bmp", "*.pdf"):
        assert suffix in made.wildcard


def test_add_files_cancelled_adds_nothing(monkeypatch):
    added = []
    window = SimpleNamespace(busy=False, add_pictures=lambda *a, **k: added.append(a))
    monkeypatch.setattr(scan_inbox.wx, "FileDialog", FakeFileDialog)
    monkeypatch.setattr(scan_inbox, "show_modal_dialog", lambda dialog, title: wx.ID_CANCEL)
    scan_inbox.ScanInbox.import_images(window)
    assert added == []


def test_pasted_files_use_add_pictures_too():
    """The one way in: paste, drop and Add files all end in add_pictures."""
    import inspect

    from quill.apps import scan_arrivals

    assert "self.add_pictures(files" in inspect.getsource(scan_arrivals.ScanArrivals.paste_picture)
    assert "self.add_pictures(paths)" in inspect.getsource(scan_inbox.ScanInbox.import_images)


def test_a_flatbed_page_records_whether_it_came_through_wia_or_twain():
    from quill.io.scanning.acquisition import TWAIN_API
    from quill.io.scanning.twain import SOURCE

    wia = scan_diagnose.flatbed_source("Canon LiDE 120", "wia-id", "flatbed-id")
    assert (wia.kind, wia.device, wia.dpi, wia.color, wia.api) == (
        "flatbed",
        "Canon LiDE 120",
        DPI,
        COLOR,
        API,
    )
    twain = scan_diagnose.flatbed_source("Epson V39", "twain:abc", SOURCE)
    assert twain.api == TWAIN_API
