"""Quill Weather's reading boxes are plain EDIT boxes, not RichEdit.

A braille tester's probe runs (JAWS 2027, Structured mode) showed every
RICHEDIT50W box blank on the display, only a cursor, while plain EDIT boxes
were right every time. NVDA brailled both. So the report box, and every other
read-only box Weather builds through ``reading_box.style``, must be plain.
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui.weather import reading_box  # noqa: E402


def test_the_reading_style_is_plain_edit() -> None:
    style = reading_box.style(wx)
    assert style & wx.TE_MULTILINE
    assert style & wx.TE_READONLY
    assert style & wx.TE_WORDWRAP
    assert not style & wx.TE_RICH2
    assert not style & wx.TE_RICH


def test_only_links_ask_for_richedit() -> None:
    # TE_AUTO_URL needs RichEdit, so the one opt-in keeps it.
    style = reading_box.style(wx, links=True)
    assert style & wx.TE_RICH2
    assert style & wx.TE_AUTO_URL


def test_a_built_box_is_the_windows_edit_class(wx_session_app: Any) -> None:
    frame = wx.Frame(None)
    try:
        box = wx.TextCtrl(frame, style=reading_box.style(wx))
        box.SetValue("Line one\nLine two")
        assert box.IsMultiLine()
        if wx.Platform == "__WXMSW__":
            import ctypes

            name = ctypes.create_unicode_buffer(64)
            ctypes.windll.user32.GetClassNameW(box.GetHandle(), name, 64)
            assert name.value == "Edit"
    finally:
        frame.Destroy()


def test_long_reports_are_not_cut_off(wx_session_app: Any) -> None:
    # A plain EDIT box starts with a 32K/64K limit; wx raises it as text grows.
    frame = wx.Frame(None)
    try:
        box = wx.TextCtrl(frame, style=reading_box.style(wx))
        report = "Hourly forecast line with some words in it.\n" * 4000
        box.SetValue(report)
        assert box.GetLastPosition() >= len(report) - 4000  # newlines may fold
        assert box.GetValue().replace("\r\n", "\n") == report
    finally:
        frame.Destroy()
