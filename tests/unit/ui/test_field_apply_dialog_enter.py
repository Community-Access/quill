"""#3689: Enter on a suggestion does what the list's name says -- accepts, moves on."""

from __future__ import annotations

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai.field_apply import FieldSuggestion  # noqa: E402
from quill.ui.field_apply_dialog import FieldApplyDialog  # noqa: E402
from tests.wx_session import shared_wx_app  # noqa: E402


def test_enter_on_a_row_accepts_it_and_moves_on_without_closing() -> None:
    shared_wx_app()
    frame = wx.Frame(None)
    spoken: list[str] = []
    dlg = FieldApplyDialog(
        frame,
        title="Review",
        suggestions=[FieldSuggestion("title", "A"), FieldSuggestion("author", "B")],
        current_values={},
        announce=spoken.append,
    )
    ended: list[int] = []
    dlg.dialog.EndModal = ended.append  # type: ignore[method-assign]
    try:
        event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        event.SetKeyCode(wx.WXK_RETURN)
        dlg.rows.SetFocus()
        dlg.rows.GetEventHandler().ProcessEvent(event)
        assert dlg.accepted() == {"title": "A"}
        assert dlg.rows.GetSelection() == 1  # moved on to the next suggestion
        assert ended == []  # the review is still open
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()
