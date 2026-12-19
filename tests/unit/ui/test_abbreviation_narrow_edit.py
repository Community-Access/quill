"""QUILL's abbreviations rewrite only the matched span, as one undo step (#4526),
and keep numbered bookmarks on their text (#4543).

Live wx on Windows: the claims are about a real Rich Edit control's positions
(an emoji is two of them) and its undo history.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary  # noqa: E402
from quill.ui.main_frame_abbreviations import AbbreviationsMixin  # noqa: E402

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Rich Edit positions")


class _Host(AbbreviationsMixin):
    def __init__(self, editor) -> None:
        self.editor = editor
        self.frame = None
        self.settings = SimpleNamespace(
            abbreviation_expansion=True, abbreviation_backspace_behavior="revert"
        )
        self.document = SimpleNamespace(set_text=lambda text: setattr(self, "mirror", text))
        self._abbreviation_library = AbbreviationLibrary(
            version=1,
            abbreviations=[Abbreviation(id="a1", abbreviation="brb", expansion="be right back")],
        )
        self._abbreviation_expansion_guard = False
        self._snippet_expansion_guard = False
        self._pending_undo = None
        self.announced: list[str] = []
        self.reanchored: list[str] = []

    def _announce(self, message: str) -> None:
        self.announced.append(message)

    def _play_abbreviation_sound(self) -> None:
        pass

    def _record_abbreviation_use(self, _id: str) -> None:
        pass

    def _get_clipboard_text_for_abbreviation(self) -> str:
        return ""

    def reanchor_numbered_bookmarks(self, text: str) -> None:
        self.reanchored.append(text)


@pytest.fixture
def editor(wx_session_app):
    frame = wx.Frame(None)
    ctrl = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
    yield ctrl
    frame.Destroy()


def _type(ctrl, text: str) -> None:
    ctrl.SetInsertionPointEnd()
    ctrl.WriteText(text)


def test_typed_expansion_after_an_emoji_is_one_narrow_undo_step(editor) -> None:
    host = _Host(editor)
    editor.ChangeValue("Smile \U0001f600 first line\n")
    _type(editor, "then brb ")
    before = editor.GetValue()

    assert host._expand_abbreviation_if_match(before) is True

    assert editor.GetValue() == "Smile \U0001f600 first line\nthen be right back "
    # The caret sits after the trigger, in the control's own units.
    assert editor.GetInsertionPoint() == editor.GetLastPosition()
    assert host.reanchored[-1] == editor.GetValue(), "bookmarks follow the edit (#4543)"
    assert host.mirror == editor.GetValue()
    editor.Undo()
    assert editor.GetValue() == before, "one Undo takes back exactly the expansion"
    editor.Undo()
    assert editor.GetValue() == "Smile \U0001f600 first line\n", "earlier typing survived"


def test_manual_expansion_at_the_caret(editor) -> None:
    host = _Host(editor)
    editor.ChangeValue("\U0001f600 x ")
    _type(editor, "brb")
    host.expand_abbreviation_at_cursor()
    assert editor.GetValue() == "\U0001f600 x be right back"
    assert editor.GetInsertionPoint() == editor.GetLastPosition()


def test_backspace_after_an_expansion_reverts_narrowly(editor) -> None:
    host = _Host(editor)
    editor.ChangeValue("\U0001f600 ")
    _type(editor, "brb ")
    host._expand_abbreviation_if_match(editor.GetValue())
    # One backspace, as the control would make it.
    end = editor.GetLastPosition()
    editor.Remove(end - 1, end)
    assert host._expand_abbreviation_if_match(editor.GetValue()) is True
    assert editor.GetValue() == "\U0001f600 brb"
    assert host.announced[-1] == "Reverted to: brb"
