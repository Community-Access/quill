"""Dictation Context: browsing the saved list must not overwrite typed text (#3686)."""

from __future__ import annotations

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")


@pytest.fixture(scope="module")
def wx_app():
    return shared_wx_app()


def _dialog():
    from quill.ui.dictation_context_dialog import DictationContextDialog

    return DictationContextDialog(None, "my typed words", {"Client letter": "A formal letter."})


def _fire(dialog, kind) -> None:
    event = wx.CommandEvent(kind, dialog.saved.GetId())
    event.SetEventObject(dialog.saved)
    dialog.saved.GetEventHandler().ProcessEvent(event)


def test_arrowing_through_the_list_leaves_typed_text(wx_app) -> None:
    dialog = _dialog()
    try:
        dialog.saved.SetSelection(0)
        _fire(dialog, wx.wxEVT_LISTBOX)
        assert dialog.about.GetValue() == "my typed words"
    finally:
        dialog.Destroy()


def test_activating_a_row_applies_it(wx_app) -> None:
    dialog = _dialog()
    try:
        dialog.saved.SetSelection(0)
        _fire(dialog, wx.wxEVT_LISTBOX_DCLICK)
        assert dialog.about.GetValue() == "A formal letter."
    finally:
        dialog.Destroy()
