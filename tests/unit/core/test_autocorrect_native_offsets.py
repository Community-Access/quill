"""AutoCorrect positions are the control's own units, so an emoji cannot shift them (#3245)."""

from __future__ import annotations

import sys

import pytest

from quill.core.abbreviations import AbbreviationLibrary
from quill.core.autocorrect import find_correction, note_declined, set_correction
from quill.core.text_units import text_index


def _library() -> AbbreviationLibrary:
    library = AbbreviationLibrary(version=2, abbreviations=[])
    set_correction(library, "teh", "the")
    return library


@pytest.fixture(autouse=True)
def _windows_units(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")  # UTF-16 control positions


def _utf16(text: str) -> bytes:
    return text.encode("utf-16-le")


def test_correction_after_an_emoji_does_not_eat_the_space() -> None:
    before = "\U0001f600 teh"
    match = find_correction(before, 0, _library())
    assert match is not None
    # In UTF-16 units: emoji = 2, space = 1, so the word is units 3..6.
    assert (match.start, match.end) == (3, 6)
    units = _utf16(before)
    assert units[match.start * 2 : match.end * 2].decode("utf-16-le") == "teh"
    rewritten = units[: match.start * 2] + _utf16(match.replacement) + units[match.end * 2 :]
    assert rewritten.decode("utf-16-le") == "\U0001f600 the"


def test_several_emoji_in_the_window() -> None:
    before = "\U0001f600\U0001f600\U0001f600 teh"
    match = find_correction(before, 10, _library())
    assert match is not None
    assert (match.start, match.end) == (10 + 7, 10 + 10)


def test_declining_a_correction_after_an_emoji_is_noticed() -> None:
    before = "\U0001f600 teh"
    match = find_correction(before, 0, _library())
    assert match is not None
    declined: set[str] = set()
    assert note_declined(match, before, 0, declined) is True
    assert declined == {"teh"}
    assert text_index(before, match.start) == 2
