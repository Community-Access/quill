"""#3199. Count native reads and offsets through Lite's post-keystroke hook."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.apps.lite_window_abbreviations import DocumentAbbreviationsMixin
from quill.core import text_units
from quill.core.abbreviations import AbbreviationLibrary


class _Document:
    """A large virtual prefix, a UTF-16 tail and an optional selection for the write."""

    def __init__(self, before: str, after: str = "", prefix: int = 50_000_000):
        self.prefix = prefix
        self.text = (before + after).encode("utf-16-le")
        self.caret = prefix + text_units.utf16_length(before)
        self.reads: list[int] = []
        self.full_reads = 0
        self.selection = (self.caret, self.caret)
        self.edits = 0

    def GetValue(self):
        self.full_reads += 1
        raise AssertionError("the typing hook must never read the entire document")

    def GetInsertionPoint(self):
        return self.caret

    def GetLastPosition(self):
        return self.prefix + len(self.text) // 2

    def GetRange(self, start, end):
        self.reads.append(end - start)
        assert 0 <= start <= end <= self.GetLastPosition()
        if end - start > 2048:
            raise AssertionError("oversized read")
        pad = " " * max(0, self.prefix - start)
        text = self.text[max(0, start - self.prefix) * 2 : (end - self.prefix) * 2]
        return pad + text.decode("utf-16-le", errors="replace")

    def SetSelection(self, start, end):
        self.selection = start, end

    def WriteText(self, value):
        start, end = self.selection
        assert start >= self.prefix
        self.text = (
            self.text[: (start - self.prefix) * 2]
            + value.encode("utf-16-le")
            + self.text[(end - self.prefix) * 2 :]
        )
        self.edits += 1
        self.caret = start + text_units.utf16_length(value)

    def SetInsertionPoint(self, value):
        self.caret = value


@pytest.fixture
def expand(monkeypatch):
    monkeypatch.setattr(text_units, "sys", SimpleNamespace(platform="win32"))

    def run(doc, shortcut="btw", replacement="by the way"):
        library = AbbreviationLibrary(1, [])
        library.add(shortcut, replacement)
        window = DocumentAbbreviationsMixin()
        window.app = SimpleNamespace(abbreviations=library)
        window.control = doc
        window._cue = window._set_modified = window._touch_status = window._announce = Mock()
        window._clipboard_text = Mock(return_value="clipboard")
        window._maybe_expand()
        assert doc.full_reads == 0
        return window

    return run


@pytest.mark.parametrize("trigger", [" ", ".", "\n", "!"])
def test_regular_triggers_only_read_a_short_range(expand, trigger):
    doc = _Document("words btw" + trigger, "after")
    win = expand(doc)
    assert max(doc.reads) <= 64
    assert doc.text.decode("utf-16-le") == f"words by the way{trigger}after"
    assert doc.edits == 1
    win._clipboard_text.assert_not_called()


def test_utf16_before_and_in_the_token_and_expansion(expand):
    doc = _Document("before 🔆\n💡 sig🌲 ", "after")
    expand(doc, "sig🌲", "🟦Hi${cursor} there")
    assert doc.text.decode("utf-16-le") == "before 🔆\n💡 🟦Hi there after"
    assert doc.caret == doc.prefix + text_units.utf16_length("before 🔆\n💡 🟦Hi")


def test_next_character_after_emoji_expansion_is_not_split(expand):
    doc = _Document("btw ", prefix=0)
    expand(doc, replacement="done 🟧")
    assert doc.caret == text_units.utf16_length("done 🟧")


def test_no_partial_token_match_or_clipboard_read_on_a_long_word(expand):
    doc = _Document("x" * 800 + "btw ")
    win = expand(doc, replacement="${clipboard}")
    assert doc.edits == 0
    assert max(doc.reads) <= 64
    win._clipboard_text.assert_not_called()


def test_long_configured_shortcut_still_matches(expand):
    shortcut = "W" * 140
    doc = _Document("words " + shortcut + "!")
    win = expand(doc, shortcut, "${clipboard}")
    assert doc.text.decode("utf-16-le") == "words clipboard!"
    assert max(doc.reads) <= 2 * len(shortcut) + 2
    win._clipboard_text.assert_called_once()


def test_no_trigger_reads_one_character_only(expand):
    doc = _Document("words btw")
    expand(doc)
    assert doc.reads == [1] and doc.edits == 0


def test_unmatched_space_in_large_lite_window_never_requests_the_buffer(lite_window):
    text = "plain text " * 200_000
    win = lite_window(text, cursor=len(text), mode="plain")
    win.app.abbreviations = AbbreviationLibrary(1, [])
    win.app.abbreviations.add("btw", "by the way")
    win.control.value_reads = 0
    win._maybe_expand()
    assert win.control.value_reads == 0
    assert win.control.GetInsertionPoint() == len(text)


@pytest.mark.skipif(sys.platform != "win32", reason="Real wxMSW Rich Edit positions")
def test_native_lite_rich_edit_keeps_caret_after_a_supplementary_character(lite_window, wx_app):
    import wx

    frame = wx.Frame(None)
    try:
        control = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
        prefix = "text " * 50 + "🎵 "
        control.SetValue(prefix + "brb ")
        control.SetInsertionPointEnd()
        win = lite_window("", cursor=0)
        win.app.abbreviations = AbbreviationLibrary(1, [])
        win.app.abbreviations.add("brb", "🎼${cursor}soon")
        win.control = control
        win._maybe_expand()
        assert control.GetValue() == prefix + "🎼soon "
        assert control.GetInsertionPoint() == text_units.utf16_length(prefix + "🎼")
    finally:
        frame.Destroy()
