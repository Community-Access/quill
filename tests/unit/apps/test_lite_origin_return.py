"""The real Lite AI menu command consumes only its exact task's return receipt."""

from __future__ import annotations

from types import SimpleNamespace

import wx

from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState
from quill.ui import agent_origin_navigation as origin_navigation
from quill.ui.agent_views_host import ViewPosition


def test_return_to_agent_menu_requires_and_consumes_exact_idle_receipt(lite_window, monkeypatch):
    win = lite_window("Original document", cursor=3)
    win.control.SetSelection(1, 4)
    win.app.active_frame = win
    win.cmd_ai_return_to_agent()
    assert "no agent waiting" in win.announcements[-1]

    focus_calls = []
    prompt = type(win.control)("Unsent task draft", 0)
    prompt.SetSelection(2, 6)

    class TaskView:
        def __init__(self):
            self.window = SimpleNamespace(
                IsIconized=lambda: False,
                Show=lambda: focus_calls.append("show"),
                Raise=lambda: focus_calls.append("raise"),
                SetFocus=lambda: focus_calls.append("focus"),
            )
            self.model = ConversationModel()
            self.look = SimpleNamespace(look="workbench")
            self.active_panel = SimpleNamespace(capture=lambda _focus: ViewPosition())
            self._composer = lambda: prompt
            self._announce = lambda _text: None

    views = TaskView()
    # The app fixture uses its actual shared command mixins and a fake editor.
    # The native capture boundary itself is exercised by the native origin test.
    origin = origin_navigation.EditorOrigin(win, win.control, win)
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: prompt)
    try:
        assert origin.go(views)
        receipt = getattr(win, origin_navigation._TOKEN)
        assert receipt.views() is views and receipt.model() is views.model
        prompt.SetSelection(0, 0)
        win.cmd_ai_return_to_agent()
        assert focus_calls == ["show", "raise", "focus"]
        assert getattr(win, origin_navigation._TOKEN) is None
        assert prompt.GetValue() == "Unsent task draft"
        assert prompt.GetSelection() == (2, 6)
        assert win.control.GetValue() == "Original document"
        assert win.control.GetSelection() == (1, 4)

        win.cmd_ai_return_to_agent()
        assert "no agent waiting" in win.announcements[-1]
        assert focus_calls == ["show", "raise", "focus"]

        assert origin.go(views)
        views.model.append(RecordKind.APPROVAL, "May I?", state=RecordState.PENDING)
        win.cmd_ai_return_to_agent()
        assert "no longer available" in win.announcements[-1]
        assert getattr(win, origin_navigation._TOKEN) is None
        assert focus_calls == ["show", "raise", "focus"]
        assert prompt.GetValue() == "Unsent task draft"
    finally:
        origin.close()


def test_origin_status_and_open_task_search_respect_actual_owner_privacy(lite_window):
    from quill.core.ai.agent_presenting import Presenting

    win = lite_window("Original document", cursor=3)
    win.control.SetSelection(1, 4)
    win.app.active_frame = win
    win.cmd_ai_originating_agent_status()
    assert "No current originating agent" in win.announcements[-1]
    win._presentation_policy = Presenting(True)
    win.cmd_ai_find_open_tasks()
    assert "Open task search is unavailable while presenting" in win.announcements[-1]
    win.cmd_ai_originating_agent_status()
    assert "Exit Presenting" in win.announcements[-1]
    assert win.control.GetValue() == "Original document"
    assert win.control.GetSelection() == (1, 4)
