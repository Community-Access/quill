"""Comparing OCR models in the Scan window: nothing changes without a choice.

A stand-in window, recorded dialogs and fictional results; no OCR engine runs.
"""

from concurrent.futures import Future
from types import SimpleNamespace
from zipfile import ZipFile

import pytest
from PIL import Image

from quill.apps import scan_ocr_compare as module
from quill.io.ocr import OcrFailedError, OcrLine, OcrResult
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.document import ScanPage
from quill.io.scanning.models import RAPIDOCR_V6_ID, TESSERACT_ID, WINDOWS_ID
from quill.io.scanning.recognition import Preferences


class Editor:
    def __init__(self):
        self.value, self.selection = "my correction", (3, 5)

    def ChangeValue(self, value):
        self.value = value

    def SetSelection(self, start, end):
        self.selection = (start, end)


class Picker:
    """Stands in for both wx.MultiChoiceDialog and wx.FileDialog."""

    picked = None
    path = ""
    offered = None

    def __init__(self, *args, **kwargs):
        type(self).offered = args[3] if len(args) > 3 else None

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def SetSelections(self, selections):
        self.default = selections

    def GetSelections(self):
        return self.default if self.picked is None else self.picked

    def GetPath(self):
        return self.path


@pytest.fixture
def window(tmp_path, monkeypatch, wx_call_after):
    import wx

    wx_call_after()
    image = tmp_path / "fictional.png"
    Image.new("RGB", (3, 2), "white").save(image)

    class Window(module.OcrComparison):
        def __init__(self):
            self.pages = [ScanPage(image, "old ocr", "my correction", edited=True)]
            self.current = self.pages[0]
            self.busy = self.unsaved = False
            self.ocr_cancel = None
            self.ocr = Preferences()
            self.editor = Editor()
            self.said, self.read = [], []
            self.fail = False

        def say(self, message):
            self.said.append(message)

        def finish(self, message):
            self.busy = False
            self.say(message)

        def worker(self, task, callback):
            future = Future()
            try:
                future.set_result(task())
            except Exception as error:  # noqa: BLE001 - delivered like the pool does
                future.set_exception(error)
            callback(future)

        def read_working_page(self, record, turns, prefs, stop):
            self.read.append((record, turns, prefs.engine))
            if self.fail:
                stop.set()
            if prefs.engine == TESSERACT_ID:
                raise OcrFailedError("Language data missing.")
            text = "Totl" if prefs.engine == WINDOWS_ID else "Total"
            return OcrResult(text, prefs.engine, lines=[OcrLine(text, 80.0)])

    state = SimpleNamespace(modal=[], answer=wx.ID_OK, review=wx.ID_OK, choose=1, boxes=[])
    state.box = wx.YES

    def modal(dialog, label):
        state.modal.append(label)
        if not isinstance(dialog, Review):
            return state.answer
        if state.review == wx.ID_OK:
            dialog.chosen = dialog.results[state.choose]
        return state.review

    def box(message, title, style, parent):
        state.boxes.append((message, style))
        return state.box

    monkeypatch.setattr(module, "show_modal_dialog", modal)
    monkeypatch.setattr(module, "show_message_box", box)
    monkeypatch.setattr(module.wx, "MultiChoiceDialog", Picker)
    monkeypatch.setattr(module.wx, "FileDialog", Picker)
    monkeypatch.setattr(
        module,
        "OcrComparisonDialog",
        lambda parent, results, number, ask_ai=False, page_text=None: Review(results, page_text),
    )
    monkeypatch.setattr(module, "available_engines", lambda prefs: state.ready)
    state.ready = (WINDOWS_ID, TESSERACT_ID, RAPIDOCR_V6_ID)
    Picker.picked, Picker.path = None, str(tmp_path / "all.zip")
    return Window(), state


class Review(module.OcrComparisonDialog):
    """The review dialog's state without a native window."""

    def __init__(self, results, page_text=None):
        self.results, self.chosen, self.wants_ai = list(results), None, False
        self.page_text = page_text

    def Destroy(self):
        return True


def test_one_ready_model_says_how_to_get_another_and_runs_nothing(window):
    frame, state = window
    state.ready = (WINDOWS_ID,)
    frame.compare_ocr_models()
    assert frame.read == [] and state.modal == []
    assert frame.said == [
        "Only one OCR model is ready. Open Read, Reading models and settings to set up "
        "another, then compare."
    ]


def test_cancelling_the_choice_or_choosing_one_model_changes_nothing(window):
    import wx

    frame, state = window
    state.answer = wx.ID_CANCEL
    frame.compare_ocr_models()
    assert frame.read == [] and frame.said == [] and not frame.busy
    state.answer, Picker.picked = wx.ID_OK, [0]
    frame.compare_ocr_models()
    assert frame.read == [] and frame.said == ["Choose at least two OCR models to compare."]


def test_every_model_reads_the_working_page_and_the_result_is_kept_not_applied(window):

    frame, state = window
    page = frame.current
    page.turns = 1
    frame.compare_ocr_models()
    assert len(Picker.offered) == 3 and all(row.endswith(")") for row in Picker.offered)
    assert [(turns, engine) for _page, turns, engine in frame.read] == [
        (1, WINDOWS_ID),
        (1, TESSERACT_ID),
        (1, RAPIDOCR_V6_ID),
    ]
    assert [row.model_id for row in page.comparison] == [WINDOWS_ID, TESSERACT_ID, RAPIDOCR_V6_ID]
    assert "Language data missing" in page.comparison[1].error
    assert frame.unsaved and not frame.busy and frame.ocr_cancel is None
    assert frame.said[0] == "Comparing 3 OCR models on page 1. Escape cancels."
    assert any(
        said.startswith("OCR comparison ready. The OCR models disagree.") for said in frame.said
    )
    # A failed row can never be applied, even if a dialog handed it back.
    assert state.boxes == [] and page.corrected == "my correction"
    assert frame.said[-1] == "Nothing replaced. The comparison stays with this page."


def test_use_this_result_asks_before_replacing_corrections(window):
    import wx

    frame, state = window
    page = frame.current
    state.choose, state.box = 2, wx.NO
    frame.compare_ocr_models()
    assert page.corrected == "my correction" and page.edited
    assert frame.said[-1] == "Your corrected text was kept."
    state.box = wx.YES
    frame.compare_ocr_models()
    assert (page.original, page.corrected, page.edited) == ("Total", "Total", False)
    assert frame.editor.value == "Total" and frame.editor.selection == (0, 0)
    assert frame.said[-1] == "Page 1 now uses the text from RapidOCR v6 Small."
    state.boxes.clear()
    state.choose = 0
    frame.compare_ocr_models()
    assert state.boxes == [] and page.corrected == "Totl", "an unedited page is not asked about"


def test_closing_the_review_or_cancelling_the_run_keeps_the_text(window):
    import wx

    frame, state = window
    page = frame.current
    state.review = wx.ID_CANCEL
    frame.compare_ocr_models()
    assert page.corrected == "my correction" and len(page.comparison) == 3
    assert frame.said[-1] == "Nothing replaced. The comparison stays with this page."
    page.comparison, frame.fail = [], True
    frame.compare_ocr_models()
    assert page.comparison == [] and not frame.busy and frame.ocr_cancel is None
    assert frame.said[-1] == "OCR comparison cancelled. Text retained."


def test_rows_and_details_are_plain_text_a_reader_can_follow():
    first = ScanRecognition(WINDOWS_ID, "Windows OCR", "Totl", elapsed_ms=40)
    second = ScanRecognition(RAPIDOCR_V6_ID, "RapidOCR", "Total", elapsed_ms=90, lines=())
    failed = ScanRecognition(TESSERACT_ID, "Tesseract 5", error="Language data missing.")
    assert module.row_text(first) == "Windows OCR: 40 ms, no confidence reported, 0 lines to review"
    assert module.row_text(failed) == "Tesseract: not available"
    detail = module.detail_text(second, [first, failed, second])
    assert "Recognized text:\nTotal" in detail and "Differences from Windows OCR:" in detail
    assert "-Totl" in detail and "+Total" in detail
    assert "Differences" not in module.detail_text(first, [first, second])
    assert module.detail_text(failed, [first, failed]).endswith(
        "Not available: Language data missing."
    )


def test_commands_and_states_follow_the_window(window):
    frame, _state = window
    assert [row[0] for row in frame.compare_commands() + frame.all_pages_commands()] == [
        "compare",
        "all_pages",
    ]
    assert frame.compare_states() == {"compare": True, "all_pages": True}
    frame.busy = True
    assert frame.compare_states() == {"compare": False, "all_pages": False}
    frame.busy, frame.current, frame.pages = False, None, []
    assert frame.compare_states() == {"compare": False, "all_pages": False}


def test_save_all_pages_writes_the_archive_and_says_the_outcome(window, tmp_path):
    import wx

    frame, state = window
    frame.current.comparison = [ScanRecognition(WINDOWS_ID, "Windows OCR", "Totl")]
    frame.save_all_pages()
    assert frame.said == [
        "Saving 1 pages with their images and text.",
        "Saved 1 pages, images and text to all.zip.",
    ]
    with ZipFile(tmp_path / "all.zip") as archive:
        assert "text/page-001-windows-ocr.txt" in archive.namelist()
    frame.pages[0].image = tmp_path / "gone.png"
    frame.save_all_pages()
    assert frame.said[-1].startswith("All-pages export failed.") and not frame.busy
    state.answer = wx.ID_CANCEL
    before = list(frame.said)
    frame.save_all_pages()
    assert frame.said == before


def test_scan_window_wires_the_commands():
    import inspect

    from quill.apps import scan
    from quill.apps.scan_menu_table import ScanMenus

    assert issubclass(scan.ScanWindow, module.OcrComparison)
    source = (
        inspect.getsource(scan.ScanWindow)
        + inspect.getsource(ScanMenus)
        + inspect.getsource(scan.ScanWindow.feature_rows)
    )
    for wiring in (
        "*self.compare_commands()",
        "*self.all_pages_commands()",
        "**self.compare_states()",
    ):
        assert wiring in source


def take_lines_then(window, monkeypatch, outcome):
    """Run a comparison where Use This Line changed the page, then *outcome* closes."""
    import wx

    frame, state = window
    earlier = module.show_modal_dialog

    def modal(dialog, label):
        if isinstance(dialog, Review):
            dialog.page_text = "my correction, with a line taken"
            if outcome == wx.ID_OK:
                dialog.chosen = dialog.results[state.choose]
            return outcome
        return earlier(dialog, label)

    monkeypatch.setattr(module, "show_modal_dialog", modal)
    frame.compare_ocr_models()
    return frame, state


def test_close_keeps_the_lines_taken_and_says_so(window, monkeypatch):
    import wx

    frame, state = take_lines_then(window, monkeypatch, wx.ID_CANCEL)
    page = frame.current
    assert page.corrected == "my correction, with a line taken" and page.edited
    assert frame.editor.value == page.corrected
    assert frame.said[-1] == "The lines you chose are in your page."
    assert state.boxes == []


def test_use_this_result_after_taking_lines_asks_rather_than_dropping_them(window, monkeypatch):
    """Use This Result used to replace the page without a word about the lines
    taken with Use This Line. They go in first, and the question names them."""
    import wx

    frame, state = window
    page = frame.current
    page.edited = False  # no corrections of its own: only the lines taken
    state.choose, state.box = 2, wx.NO
    take_lines_then(window, monkeypatch, wx.ID_OK)
    [(question, _style)] = state.boxes
    assert "Use This Line" in question and "those lines too" in question
    assert page.corrected == "my correction, with a line taken"
    assert frame.said[-1] == "Your text was kept, with the lines you chose."
    state.box = wx.YES
    take_lines_then(window, monkeypatch, wx.ID_OK)
    assert page.corrected == "Total"
    assert frame.said[-1] == "Page 1 now uses the text from RapidOCR v6 Small."


def test_close_help_tells_the_truth_and_enter_in_the_lines_takes_one(wx_session_app, monkeypatch):
    """The real dialog: Close's help says taken lines stay; Enter in the lines list
    is caught at the dialog (EVT_CHAR_HOOK), where a screen reader cannot eat it."""
    import wx

    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText keeps nothing without one
    result = OcrResult("Total due", RAPIDOCR_V6_ID, lines=[OcrLine("Total due", 80.0)])
    item = ScanRecognition.from_result(RAPIDOCR_V6_ID, result, elapsed_ms=5)
    parent = wx.Frame(None)
    said = []
    parent.say = said.append
    dialog = module.OcrComparisonDialog(parent, [item], 1, page_text="Totl due")
    try:
        close = dialog.FindWindowById(wx.ID_CANCEL)
        assert "Lines you took with Use This Line stay in your page" in close.GetHelpText()
        monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: dialog.lines))
        event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        event.SetKeyCode(wx.WXK_RETURN)
        dialog.line_key(event)
        assert dialog.page_text == "Total due" and said[-1].startswith("Line 1 now uses")
    finally:
        dialog.Destroy()
        parent.Destroy()
