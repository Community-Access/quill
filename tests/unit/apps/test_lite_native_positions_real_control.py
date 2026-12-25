"""The real Windows edit control, checked against the arithmetic built on it (#3195, #3252).

Every "after an emoji" test in this folder runs over ``Utf16Control``, a
stand-in that counts positions in UTF-16 code units. That is only worth
anything if the real control counts the same way, so this file asks it: a rich
``wx.TextCtrl``, the kind both editors edit in, holding astral text.

If wxWidgets or Rich Edit ever changes how it counts, these fail first, and
they say which assumption moved.
"""

from __future__ import annotations

import sys
from typing import Any

import pytest

from quill.core.text_units import native_length, native_offset, text_index

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows edit control")

TEXT = "a\U0001f600b \U0001f389\U0001f389 café\nsecond \U0001f600 line\nend"


@pytest.fixture
def control(wx_session_app: Any):
    import wx

    frame = wx.Frame(None)
    box = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
    box.SetValue(TEXT)
    yield box
    frame.Destroy()


def test_the_control_counts_an_emoji_as_two_positions(control: Any) -> None:
    assert control.GetValue() == TEXT
    assert control.GetLastPosition() == native_length(TEXT)
    assert control.GetLastPosition() == len(TEXT) + TEXT.count("\U0001f600") + TEXT.count(
        "\U0001f389"
    )


@pytest.mark.parametrize("word", ["b", "café", "second", "line", "end"])
def test_an_index_converted_to_a_position_selects_that_text(control: Any, word: str) -> None:
    start = TEXT.index(word)
    control.SetSelection(native_offset(TEXT, start), native_offset(TEXT, start + len(word)))
    assert control.GetStringSelection() == word


def test_the_unconverted_index_selects_the_wrong_text(control: Any) -> None:
    """The bug itself, so nobody 'simplifies' the conversion away."""
    start = TEXT.index("second")
    control.SetSelection(start, start + len("second"))
    assert control.GetStringSelection() != "second"


@pytest.mark.parametrize("word", ["b", "café", "second", "end"])
def test_a_position_from_the_control_converts_back_to_its_index(control: Any, word: str) -> None:
    index = TEXT.index(word)
    control.SetInsertionPoint(native_offset(TEXT, index))
    assert text_index(TEXT, control.GetInsertionPoint()) == index


def test_get_range_returns_an_emoji_as_one_character(control: Any) -> None:
    """What Edit > Delete relies on to remove the whole of it."""
    at = native_offset(TEXT, TEXT.index("\U0001f600"))
    assert control.GetRange(at, at + 2) == "\U0001f600"


def test_delete_on_the_real_control_removes_the_whole_emoji(control: Any) -> None:
    from types import SimpleNamespace

    from quill.apps.lite_delete import delete_selection_or_next

    said: list[str] = []
    window = SimpleNamespace(
        control=control,
        _announce=said.append,
        _action=lambda _event, message: said.append(message),
    )
    control.SetInsertionPoint(native_offset(TEXT, TEXT.index("\U0001f600")))
    delete_selection_or_next(window)
    assert control.GetValue() == TEXT.replace("\U0001f600", "", 1)
    assert said == ["Deleted"]
