"""Legacy Ask retains its own native or embedded composer during review."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.ui.assistant_conversation_tools import AssistantConversationToolsMixin


@pytest.mark.parametrize("webview", [None, object()])
def test_legacy_review_routes_exact_model_without_touching_composer(monkeypatch, webview):
    from quill.ui import agent_legacy_review

    model = ConversationModel()
    dialog = object()

    def announce(_message):
        pass

    host = SimpleNamespace(
        _model=model,
        dialog=dialog,
        _announce=announce,
        _webview=webview,
        input=object(),
    )
    captured = []
    monkeypatch.setattr(
        agent_legacy_review, "show_legacy_answer_review", lambda *args: captured.append(args)
    )
    AssistantConversationToolsMixin._on_answer_list_review(host)
    assert captured == [(dialog, model, announce)]
    assert host._webview is webview


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx needs display"
)
def test_actual_review_panel_is_read_only_and_preserves_original_draft(wx_session_app, monkeypatch):
    from quill.ui import agent_legacy_review

    parent = wx.Frame(None)
    original = wx.TextCtrl(parent, value="Unsent draft")
    model = ConversationModel()
    first = model.start_turn("Question")
    model.append(RecordKind.ANSWER, "Answer")
    parent.Show()
    original.SetFocus()
    wx.Yield()
    original.SetSelection(2, 5)
    assert original.GetSelection() == (2, 5)

    def inspect(dialog, _title):
        panel = next(
            item
            for item in dialog.GetChildren()
            if isinstance(item, agent_legacy_review.AgentAnswerListPanel)
        )
        assert not panel.sessions.IsShown()
        assert not panel.review.IsEditable()
        assert panel.select_message(first.id)
        assert panel.review.GetValue() == "Question"
        model.append(RecordKind.ANSWER, "Late answer")
        assert panel.review.GetValue() == "Question"
        panel.quote_message()
        # Exercise MSW focus restoration even when the native edit control
        # selects all as focus returns.
        original.SelectAll()
        return wx.ID_CANCEL

    monkeypatch.setattr(agent_legacy_review, "show_modal_dialog", inspect)
    try:
        agent_legacy_review.show_legacy_answer_review(parent, model, lambda _message: None)
        assert original.GetValue() == "Unsent draft"
        assert original.GetSelection() == (2, 5)
    finally:
        parent.Destroy()
