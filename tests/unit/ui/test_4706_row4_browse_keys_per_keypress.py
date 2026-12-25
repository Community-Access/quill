"""Browse mode M and the skip-container keys do no whole-document work per press.

#4706 row 4. M keeps the misspellings it found until the text, the dictionary
or the document changes; the skip keys read only the lines of the list or
table the caret is in. Both still answer for the text as it is now.
"""

from __future__ import annotations

import random
import re
from types import SimpleNamespace
from typing import Any

import pytest

import quill.core.spellcheck as spellcheck
from quill.ui.main_frame_browse_pages import BrowsePagesMixin, container_skip_target


class _Editor:
    def __init__(self, text: str, caret: int = 0) -> None:
        self.text = text
        self.caret = caret
        self.selection = (caret, caret)
        self.focused = 0

    def GetValue(self) -> str:  # noqa: N802 - wx API shape
        return self.text

    def GetInsertionPoint(self) -> int:  # noqa: N802
        return self.caret

    def GetLastPosition(self) -> int:  # noqa: N802
        return len(self.text)

    def SetSelection(self, start: int, end: int) -> None:  # noqa: N802
        self.selection = (start, end)

    def SetFocus(self) -> None:  # noqa: N802
        self.focused += 1


class _Browser(BrowsePagesMixin):
    def __init__(self, text: str, caret: int = 0) -> None:
        self.editor = _Editor(text, caret)
        self.document = SimpleNamespace(path=None)
        self.settings = SimpleNamespace(browse_mode_wrap=True)
        self.said: list[str] = []
        self.dictionary: set[str] = set()
        self._location_ring = SimpleNamespace(record=lambda _p: None)

    def _browse_text(self) -> str:
        return self.editor.GetValue()

    def _spell_dictionary(self) -> set[str]:
        return self.dictionary  # the same object until a word is taught

    def _quill_feedback(self, message: str, **_kwargs: object) -> None:
        self.said.append(message)

    def _record_location_before_jump(self) -> None:
        pass

    def _move_point(self, position: int) -> None:
        self.editor.caret = position

    def _parse_list_manager_line(self, line: str) -> Any:
        return True if re.match(r"^\s*(?:[-*+]|\d+\.)\s+", line) else None

    def _browse_not_found(self, noun: str, _surface: str) -> None:
        self.said.append(f"No {noun} found.")

    def _browse_feedback_move(self, prefix: str, line: int, column: int) -> None:
        self.said.append(f"{prefix}, line {line}, column {column}")


@pytest.fixture
def spell_calls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every text handed to the whole-document spelling pass."""
    calls: list[str] = []
    real = spellcheck.list_misspellings

    def counting(text: str, dictionary: set[str], **kwargs: Any) -> Any:
        calls.append(text)
        return real(text, dictionary, **kwargs)

    monkeypatch.setattr(spellcheck, "list_misspellings", counting)
    return calls


TEXT = "A good line.\nThe recieve form is here.\nAnd teh end.\nOne mroe line.\n"


# -- M and Shift+M ------------------------------------------------------------- #


def test_repeated_m_checks_the_document_once(spell_calls) -> None:
    browser = _Browser(TEXT)

    for _ in range(3):
        browser._browse_misspelling(reverse=False)
    browser._browse_misspelling(reverse=True)

    assert len(spell_calls) == 1, "one spelling pass, not one per keypress"
    assert browser.said == [
        "Misspelled: recieve, line 2",
        "Misspelled: teh, line 3",
        "Misspelled: mroe, line 4",
        "Misspelled: teh, line 3",
    ]
    assert browser.editor.selection == (TEXT.index("teh"), TEXT.index("teh") + 3)


def test_an_equal_copy_of_the_text_is_not_checked_again(spell_calls) -> None:
    browser = _Browser(TEXT)
    browser._browse_misspelling(reverse=False)
    browser.editor.text = "".join(list(TEXT))  # what GetValue returns: a new, equal string
    assert browser.editor.text is not TEXT

    browser._browse_misspelling(reverse=False)

    assert len(spell_calls) == 1
    assert browser.said[-1] == "Misspelled: teh, line 3"


def test_m_sees_an_edit_made_since_the_last_press(spell_calls) -> None:
    browser = _Browser(TEXT)
    browser._browse_misspelling(reverse=False)  # recieve

    # The user corrects "teh" and mistypes a new word on the first line.
    edited = TEXT.replace("teh", "the").replace("A good", "A godo")
    browser.editor.text = edited
    browser.editor.caret = 0

    browser._browse_misspelling(reverse=False)
    assert browser.said[-1] == "Misspelled: godo, line 1"
    browser._browse_misspelling(reverse=False)
    assert browser.said[-1] == "Misspelled: recieve, line 2"
    browser._browse_misspelling(reverse=False)
    assert browser.said[-1] == "Misspelled: mroe, line 4", "the corrected word is not offered"
    assert len(spell_calls) == 2


def test_m_sees_a_word_taught_to_the_dictionary(spell_calls) -> None:
    browser = _Browser(TEXT)
    browser._browse_misspelling(reverse=False)  # recieve
    browser.dictionary = {"teh"}  # a new dictionary object, as after Add to Dictionary

    browser._browse_misspelling(reverse=False)

    assert browser.said[-1] == "Misspelled: mroe, line 4"
    assert len(spell_calls) == 2


def test_m_in_another_document_is_read_afresh(spell_calls) -> None:
    browser = _Browser(TEXT)
    browser._browse_misspelling(reverse=False)
    browser.document = SimpleNamespace(path=None)  # another tab, same words

    browser._browse_misspelling(reverse=False)

    assert len(spell_calls) == 2


def test_m_wraps_or_stops_at_the_ends() -> None:
    browser = _Browser(TEXT, caret=len(TEXT))
    browser._browse_misspelling(reverse=False)
    assert browser.said[-1] == "Misspelled: recieve, line 2", "wraps to the first"

    browser.editor.caret = 0
    browser._browse_misspelling(reverse=True)
    assert browser.said[-1] == "Misspelled: mroe, line 4", "wraps to the last"

    browser.settings.browse_mode_wrap = False
    browser.editor.caret = len(TEXT)
    browser._browse_misspelling(reverse=False)
    assert browser.said[-1] == "No next misspelled word."
    browser.editor.caret = 0
    browser._browse_misspelling(reverse=True)
    assert browser.said[-1] == "No previous misspelled word."


def test_m_from_inside_a_misspelling_moves_off_it() -> None:
    browser = _Browser(TEXT, caret=TEXT.index("recieve"))
    browser._browse_misspelling(reverse=False)
    assert browser.said[-1] == "Misspelled: teh, line 3"
    browser._browse_misspelling(reverse=True)
    assert browser.said[-1] == "Misspelled: recieve, line 2"


def test_m_in_a_clean_document_says_there_is_nothing() -> None:
    browser = _Browser("A good line.\n")
    browser._browse_misspelling(reverse=False)
    assert browser.said == ["No misspelled words in this document."]


# -- skip out of a list or table --------------------------------------------- #


def _kind(line: str) -> str | None:
    if re.match(r"^\s*[-*+]\s+", line):
        return "list"
    if re.match(r"^\s*\|.+\|\s*$", line):
        return "table"
    return None


def _reference(text: str, cursor: int, *, reverse: bool) -> tuple[str | None, int | None]:
    """The old whole-document algorithm, kept here as the oracle."""
    position = max(0, min(cursor, len(text)))
    line_start = text.rfind("\n", 0, position) + 1
    starts = [0] + [i + 1 for i, ch in enumerate(text) if ch == "\n"]
    current = max(i for i, start in enumerate(starts) if start <= line_start)

    def line_text(index: int) -> str:
        end = starts[index + 1] if index + 1 < len(starts) else len(text)
        return text[starts[index] : end].rstrip("\r\n")

    kind = _kind(line_text(current))
    if kind is None:
        return None, None
    top = current
    while top > 0 and _kind(line_text(top - 1)) == kind:
        top -= 1
    bottom = current
    while bottom + 1 < len(starts) and _kind(line_text(bottom + 1)) == kind:
        bottom += 1
    if reverse:
        return kind, (None if top == 0 else starts[top - 1])
    return kind, (None if bottom + 1 >= len(starts) else starts[bottom + 1])


def test_skip_target_matches_the_whole_document_algorithm() -> None:
    rng = random.Random(4706)
    lines = ["Plain text.", "- item", "* other", "| a | b |", "", "More text", "- last\r"]
    for _ in range(300):
        body = "\n".join(rng.choice(lines) for _ in range(rng.randint(0, 12)))
        text = body + rng.choice(["", "\n"])
        for cursor in range(len(text) + 1):
            for reverse in (False, True):
                assert container_skip_target(text, cursor, _kind, reverse=reverse) == _reference(
                    text, cursor, reverse=reverse
                ), (text, cursor, reverse)


def test_skip_reads_only_the_container_not_the_book() -> None:
    before = "Paragraph of prose.\n" * 50_000
    table = "| a | b |\n| - | - |\n| 1 | 2 |\n"
    after = "More prose.\n" * 50_000
    text = before + "- one\n- two\n- three\n" + "After the list.\n" + table + after
    seen: list[str] = []

    def kind(line: str) -> str | None:
        seen.append(line)
        return _kind(line)

    caret = len(before) + len("- one\n") + 2  # inside "- two"

    assert container_skip_target(text, caret, kind, reverse=False) == (
        "list",
        text.index("After the list."),
    )
    assert container_skip_target(text, caret, kind, reverse=True) == (
        "list",
        len(before) - len("Paragraph of prose.\n"),
    )
    assert len(seen) <= 10, f"read {len(seen)} lines of a 100,000-line document"


def test_the_skip_keys_move_and_say_where() -> None:
    text = "Intro.\n- one\n- two\nAfter.\n"
    browser = _Browser(text, caret=text.index("- two") + 1)

    browser._browse_skip_container(reverse=False)
    assert browser.editor.caret == text.index("After.")
    assert browser.said[-1] == "Moved to next line after list, line 4, column 1"
    assert browser.editor.focused == 1

    browser.editor.caret = text.index("- two")
    browser._browse_skip_container(reverse=True)
    assert browser.editor.caret == 0
    assert browser.said[-1] == "Moved to previous line before list, line 1, column 1"


def test_the_skip_keys_see_an_edit_made_since_the_last_press() -> None:
    text = "- one\n- two\nAfter.\n"
    browser = _Browser(text, caret=0)
    browser._browse_skip_container(reverse=False)
    assert browser.editor.caret == text.index("After.")

    # A third item is typed at the end of the list.
    edited = "- one\n- two\n- three\nAfter.\n"
    browser.editor.text = edited
    browser.editor.caret = 0
    browser._browse_skip_container(reverse=False)

    assert browser.editor.caret == edited.index("After.")
    assert browser.said[-1] == "Moved to next line after list, line 4, column 1"


def test_the_skip_keys_say_when_there_is_nowhere_to_go() -> None:
    browser = _Browser("Prose only.\n", caret=2)
    browser._browse_skip_container(reverse=False)
    assert browser.said[-1] == "No list or table at cursor found."

    browser = _Browser("- one\n- two", caret=1)
    browser._browse_skip_container(reverse=False)
    assert browser.said[-1] == "No next line after container found."
    browser._browse_skip_container(reverse=True)
    assert browser.said[-1] == "No previous line before container found."
    assert browser.editor.caret == 1, "nothing moved"


def test_main_frame_uses_this_skip_key_and_no_second_copy() -> None:
    from quill.ui.main_frame import MainFrame
    from quill.ui.main_frame_browse import BrowseModeMixin

    assert "_browse_skip_container" not in vars(BrowseModeMixin)
    assert MainFrame._browse_skip_container is BrowsePagesMixin._browse_skip_container
