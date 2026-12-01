"""Behaviour of :mod:`quill.ui.read_only_text`, the one reading-field builder."""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui import read_only_text  # noqa: E402
from quill.ui.read_only_text import (  # noqa: E402
    READING_CHARS,
    READING_LINES,
    add_reading_field,
    reading_field,
    reading_min_size,
    reading_style,
    size_window_for_reading,
)


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    window = wx.Frame(None, title="Reading field test")
    yield window
    window.Destroy()


def test_style_is_multiline_read_only_and_word_wrapped(frame: Any) -> None:
    ctrl = reading_field(frame, "Text", name="Details")
    style = ctrl.GetWindowStyleFlag()
    assert style & wx.TE_MULTILINE
    assert style & wx.TE_READONLY
    assert style & wx.TE_WORDWRAP
    assert not style & wx.HSCROLL
    assert not style & wx.TE_RICH2  # the plain EDIT control JAWS reads by line
    assert ctrl.GetValue() == "Text"


def test_rich_urls_and_no_wrap_are_opt_in() -> None:
    assert reading_style(rich=True) & wx.TE_RICH2
    urls = reading_style(urls=True)
    assert urls & wx.TE_AUTO_URL and urls & wx.TE_RICH2  # only RichEdit finds links
    unwrapped = reading_style(wrap=False)
    assert unwrapped & wx.HSCROLL and not unwrapped & wx.TE_WORDWRAP


def test_the_accessible_name_is_spoken_and_keeps_the_help_name(frame: Any) -> None:
    from quill.ui.spoken_name import spoken_name

    ctrl = reading_field(frame, name="&Details:")
    assert ctrl.GetName() == "Details"
    assert spoken_name(ctrl) == "Details"


def test_minimum_size_is_measured_in_characters_from_the_font(
    frame: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(read_only_text, "_work_area_size", lambda _window: None)
    ctrl = reading_field(frame, name="Report")
    size = ctrl.GetMinSize()
    assert size.width >= ctrl.GetCharWidth() * READING_CHARS
    assert size.height >= ctrl.GetCharHeight() * READING_LINES
    smaller = reading_field(frame, name="Note", min_lines=4, min_chars=40)
    assert smaller.GetMinSize().width < size.width
    assert smaller.GetMinSize().height < size.height


class _Measured:
    """Just font metrics: what ``reading_min_size`` asks a control."""

    def __init__(self, char_width: int, char_height: int) -> None:
        self._metrics = (char_width, char_height)

    def GetCharWidth(self) -> int:
        return self._metrics[0]

    def GetCharHeight(self) -> int:
        return self._metrics[1]


def test_minimum_size_grows_with_the_font(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(read_only_text, "_work_area_size", lambda _window: None)
    small = reading_min_size(_Measured(7, 16), min_lines=10, min_chars=50)
    large = reading_min_size(_Measured(14, 32), min_lines=10, min_chars=50)
    assert large.width - small.width == 7 * 50
    assert large.height - small.height == 16 * 10


def test_minimum_size_never_claims_more_than_the_screen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(read_only_text, "_work_area_size", lambda _window: (1000, 600))
    size = reading_min_size(_Measured(40, 80))
    assert size.width <= 800
    assert size.height <= 300


def test_add_reading_field_grows_with_the_window(frame: Any) -> None:
    sizer = wx.BoxSizer(wx.VERTICAL)
    ctrl = reading_field(frame, name="Log")
    item = add_reading_field(sizer, ctrl, flag=wx.LEFT | wx.RIGHT, border=8)
    assert item.GetProportion() == 1
    assert item.GetFlag() & wx.EXPAND
    assert item.GetFlag() & wx.LEFT and not item.GetFlag() & wx.TOP
    assert item.GetBorder() == 8


def test_a_reading_window_is_generous_but_fits_the_screen(frame: Any) -> None:
    sizer = wx.BoxSizer(wx.VERTICAL)
    add_reading_field(sizer, reading_field(frame, name="Report"))
    frame.SetSizer(sizer)
    size_window_for_reading(frame)
    width, height = frame.GetSize()
    _x, _y, area_width, area_height = read_only_text.work_area(frame)
    assert width <= area_width and height <= area_height
    assert width >= sizer.GetMinSize().width
    assert height >= sizer.GetMinSize().height
