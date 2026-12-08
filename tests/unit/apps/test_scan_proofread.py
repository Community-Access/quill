"""Proofreading by doubtful lines, spelling a word, and one line from Compare (stage 6)."""

from pathlib import Path

import pytest

from quill.apps import scan_proofread
from quill.io.ocr import OcrLine, OcrResult
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.comparison import differing_lines, take_line
from quill.io.scanning.document import ScanPage


class Editor:
    def __init__(self, value):
        self.value, self.selection, self.focused = value, (0, 0), False

    def GetValue(self):  # noqa: N802 - wx's name
        return self.value

    def GetSelection(self):  # noqa: N802 - wx's name
        return self.selection

    def SetSelection(self, *selection):  # noqa: N802 - wx's name
        self.selection = selection

    def ShowPosition(self, _position):  # noqa: N802 - wx's name
        pass

    def SetFocus(self):  # noqa: N802 - wx's name
        self.focused = True


TEXT = "Dear reader\nThc quick fox\nall is well\nlazy dcg"


class Window(scan_proofread.ScanProofread):
    def __init__(self, page):
        self.current, self.said = page, []
        self.editor = Editor(page.corrected if page else "")

    def say(self, message):
        self.said.append(message)


@pytest.fixture
def window(monkeypatch):
    monkeypatch.setattr(scan_proofread, "text_index", lambda _c, _t, i: i)
    monkeypatch.setattr(scan_proofread, "editor_offset", lambda _c, _t, i: i)
    page = ScanPage(Path("page.png"))
    page.recognize(TEXT)
    lines = [
        OcrLine("Dear reader", 95),
        OcrLine("Thc quick fox", 40),
        OcrLine("all is well", 92),
        OcrLine("lazy dcg", 30),
    ]
    result = OcrResult(text=TEXT, engine="x", lines=lines)
    page.reading = ScanRecognition.from_result("w", result, elapsed_ms=0)
    return Window(page)


def test_f7_moves_through_the_doubtful_lines_and_wraps(window):
    window.step_check(1)
    assert window.said[-1] == "Line to check, 1 of 2: Thc quick fox"
    assert window.editor.selection == (12, 25)
    window.step_check(1)
    assert window.said[-1] == "Line to check, 2 of 2: lazy dcg"
    window.step_check(1)
    assert window.said[-1] == "Line to check, 1 of 2: Thc quick fox Wrapped to the first."


def test_shift_f7_goes_back(window):
    window.step_check(-1)
    assert window.said[-1] == "Line to check, 2 of 2: lazy dcg Wrapped to the last."


def test_a_page_without_a_reading_has_nothing_to_check(window):
    window.current.reading = None
    window.step_check(1)
    assert window.said == ["This page has no lines to check."]


def test_no_page_says_how_to_get_one():
    stand = Window(None)
    stand.step_check(1)
    stand.spell_at_cursor()
    assert stand.said == ["There is no page yet. Press F5 to scan one."] * 2


def test_ctrl_f7_spells_the_word_at_the_cursor(window):
    window.editor.selection = (14, 14)
    window.spell_at_cursor()
    assert window.said[-1] == "T h c"


def test_ctrl_f7_spells_a_selection_with_names_for_marks(window):
    window.editor.value = "Mr. O'Neil"
    window.editor.selection = (0, 10)
    window.spell_at_cursor()
    assert window.said[-1] == "M r period space O apostrophe N e i l"


def test_differing_lines_pair_and_take_one_line():
    mine = "Dear reader\nThc quick fox\nall is well\n"
    theirs = "Dear reader\nThe quick fox\nall is well\n"
    pairs = differing_lines(mine, theirs)
    assert pairs == [(2, "Thc quick fox", "The quick fox")]
    assert take_line(mine, *pairs[0]) == theirs


def test_a_run_of_different_length_is_taken_whole():
    mine = "one\ntw o\nthr ee\nfour"
    theirs = "one\ntwo three\nfour"
    [(number, old, new)] = differing_lines(mine, theirs)
    assert (number, old, new) == (2, "tw o\nthr ee", "two three")
    assert take_line(mine, number, old, new) == "one\ntwo three\nfour"


def test_taking_a_line_from_changed_text_refuses():
    with pytest.raises(ValueError, match="changed"):
        take_line("a\nb\n", 2, "x", "y")


def test_f11_moves_between_headings_and_says_when_there_are_none(window):
    window.current.recognize("BILL\nAmount due today.\nPAYMENT\nPay online.")
    lines = [OcrLine("BILL", 90), OcrLine("Amount due today.", 90)]
    lines += [OcrLine("PAYMENT", 90), OcrLine("Pay online.", 90)]
    result = OcrResult(text=window.current.corrected, engine="x", lines=lines)
    window.current.reading = ScanRecognition.from_result("w", result, elapsed_ms=0)
    window.editor.value = window.current.corrected
    window.step_heading(1)
    assert window.said[-1] == "Heading, 1 of 2: BILL"
    window.editor.selection = (0, 4)
    window.step_heading(1)
    assert window.said[-1] == "Heading, 2 of 2: PAYMENT"
    window.step_heading(-1)
    assert window.said[-1] == "Heading, 1 of 2: BILL"
    window.current.reading = None
    window.step_heading(1)
    assert window.said[-1] == "No headings found on this page."
