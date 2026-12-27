"""Actual Full/Lite/legacy reader publication paths with no real clipboard or provider."""

from __future__ import annotations

import os
import sys

import pytest
import wx

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import RecordKind
from quill.core.ai.hosted_chat import Conversation
from quill.ui import agent_answer_list_panel as answer_list
from quill.ui import hosted_ai_chat
from quill.ui.agent_native_draft import TaskDraftControl
from quill.ui.agent_views_host import unregister_live_agent_view
from quill.ui.agent_window_replies import AgentRepliesMixin
from quill.ui.hosted_ai_chat_more import ChatMoreMixin, ChatTools
from tests.unit.ui.agent_native_draft_fixtures import DraftControl
from tests.unit.ui.test_bound_read_review_scope import Box, _legacy, _native


class Composer(DraftControl):
    def __init__(self, text):
        super().__init__(text)
        self.focused = False

    def GetLastPosition(self):
        return len(self.text)

    def WriteText(self, text):
        assert self.caret == len(self.text)
        self.text += text
        self.SetInsertionPointEnd()

    def SetFocus(self):
        self.focused = True


def panel_for(parent, model, selected, composer, notices):
    panel = Box(
        GetParent=lambda: parent,
        _model=model,
        _messages=Box(selected=lambda: selected[0]),
        _composer=lambda: composer,
        _review_only_exit=None,
        _announce=notices.append,
    )
    panel._message = lambda: answer_list.AgentAnswerListPanel._message(panel)
    return panel


def transition(service):
    service.set_presentation_protection(Presenting(True))
    service.set_presentation_protection(None)


@pytest.mark.parametrize("app", ["quill", "lite"])
def test_actual_selected_copy_quote_and_task_read_respect_bound_owner(app, monkeypatch):
    window, view, _owner, service = _native(app)
    model = view.model
    model.start_turn("An instruction")
    record = model.append(RecordKind.ANSWER, "Private answer", speaker="AI")
    selected = [record.id]
    composer = Composer("Unsent draft")
    composer.SetSelection(1, 4)
    notices, copied, opened = [], [], []
    panel = panel_for(window, model, selected, composer, notices)
    window._hooks = Box(
        announce=notices.append,
        chat_tools=ChatTools(read_document=lambda *args: opened.append(args) or True),
    )
    window._pairs = lambda: AgentRepliesMixin._pairs(window)
    window.GetTitle = lambda: "Task"
    monkeypatch.setattr(
        answer_list, "write_clipboard_text", lambda _wx, text: copied.append(text) or True
    )
    try:
        service.set_presentation_protection(Presenting(True))
        answer_list.AgentAnswerListPanel.copy_message(panel)
        answer_list.AgentAnswerListPanel.quote_message(panel)
        AgentRepliesMixin.read_in_editor(window)
        assert not copied and not opened and composer.GetValue() == "Unsent draft"
        assert composer.GetSelection() == (1, 4)
        assert len(notices) == 3 and all("Exit Presenting" in note for note in notices)
        service.set_presentation_protection(None)
        answer_list.AgentAnswerListPanel.copy_message(panel)
        answer_list.AgentAnswerListPanel.quote_message(panel)
        AgentRepliesMixin.read_in_editor(window)
        assert copied == ["Private answer"]
        assert composer.GetValue() == "Unsent draft\n\n> Private answer\n\n"
        assert len(opened) == 1 and "Private answer" in opened[0][2]
    finally:
        unregister_live_agent_view(view)


@pytest.mark.parametrize("app", ["quill", "lite"])
@pytest.mark.parametrize("change", ["selection", "epoch", "draft"])
def test_selected_publication_rejects_actual_mid_preparation_change(app, change, monkeypatch):
    window, view, _owner, service = _native(app)
    model = view.model
    model.start_turn("Ask")
    first = model.append(RecordKind.ANSWER, "First private answer", speaker="AI")
    second = model.append(RecordKind.ANSWER, "Second answer", speaker="AI")
    selected = [first.id]
    composer = Composer("Unsent draft")
    composer.SetSelection(1, 4)
    notices, copied = [], []
    panel = panel_for(window, model, selected, composer, notices)
    real_message = panel._message
    real_quote = answer_list.reply_quote

    def change_copy():
        result = real_message()
        if change == "selection":
            selected[0] = second.id
        elif change == "epoch":
            transition(service)
        return result

    def change_quote(source, record_id):
        text = real_quote(source, record_id)
        if change == "selection":
            selected[0] = second.id
        elif change == "epoch":
            transition(service)
        else:
            composer.ChangeValue("Newer draft")
        return text

    panel._message = change_copy
    monkeypatch.setattr(answer_list, "write_clipboard_text", lambda _wx, text: copied.append(text))
    monkeypatch.setattr(answer_list, "reply_quote", change_quote)
    try:
        if change != "draft":
            answer_list.AgentAnswerListPanel.copy_message(panel)
            assert not copied
        selected[0] = first.id
        answer_list.AgentAnswerListPanel.quote_message(panel)
        assert composer.GetValue() == ("Newer draft" if change == "draft" else "Unsent draft")
        assert not composer.focused
        if change != "draft":
            assert composer.GetSelection() == (1, 4)
    finally:
        unregister_live_agent_view(view)


@pytest.mark.parametrize("app", ["quill", "lite"])
def test_actual_hosted_copy_insert_read_bound_owner_and_epoch(app, monkeypatch):
    from quill.core.ai import reading_copy

    window, view, _owner, service = _native(app)
    conversation = Conversation()
    conversation.model = view.model
    conversation.add("user", "Question")
    conversation.add("assistant", "Private reply")
    window._conversation = conversation
    window._session = None
    window._pairs = lambda: hosted_ai_chat.AiChatFrame._pairs(window)
    window._reading_title = lambda: ChatMoreMixin._reading_title(window)
    copied, inserted, opened, notices = [], [], [], []
    window._announce = notices.append
    window._on_insert = inserted.append
    window._tools = ChatTools(read_document=lambda *args: opened.append(args) or True)
    monkeypatch.setattr(
        hosted_ai_chat, "write_clipboard_text", lambda _wx, text: copied.append(text) or True
    )
    operations = (
        hosted_ai_chat.AiChatFrame._copy_last,
        hosted_ai_chat.AiChatFrame._insert_last,
        ChatMoreMixin._read_in_editor,
    )
    try:
        service.set_presentation_protection(Presenting(True))
        for operation in operations:
            operation(window)
        assert not copied and not inserted and not opened
        service.set_presentation_protection(None)
        for operation in operations:
            operation(window)
        assert copied == inserted == ["Private reply"] and len(opened) == 1
        before = conversation.last_answer

        def changed_answer():
            text = before()
            transition(service)
            return text

        conversation.last_answer = changed_answer
        hosted_ai_chat.AiChatFrame._copy_last(window)
        hosted_ai_chat.AiChatFrame._insert_last(window)
        assert len(copied) == len(inserted) == 1
        real_markdown = reading_copy.conversation_markdown

        def changed_markdown(*args, **kw):
            result = real_markdown(*args, **kw)
            transition(service)
            return result

        monkeypatch.setattr(reading_copy, "conversation_markdown", changed_markdown)
        ChatMoreMixin._read_in_editor(window)
        assert len(opened) == 1
    finally:
        unregister_live_agent_view(view)


def test_actual_legacy_review_copy_uses_registered_owning_controller(monkeypatch):
    chat, owner, service = _legacy()
    model = chat._model
    model.start_turn("Ask")
    record = model.append(RecordKind.ANSWER, "Private legacy reply", speaker="AI")
    panel = panel_for(chat.dialog, model, [record.id], None, [])
    copied = []
    monkeypatch.setattr(
        answer_list, "write_clipboard_text", lambda _wx, text: copied.append(text) or True
    )
    service.set_presentation_protection(Presenting(True))
    answer_list.AgentAnswerListPanel.copy_message(panel)
    assert copied == []
    service.set_presentation_protection(None)
    answer_list.AgentAnswerListPanel.copy_message(panel)
    assert copied == ["Private legacy reply"]
    owner._ask_quill_dialog = object()
    answer_list.AgentAnswerListPanel.copy_message(panel)
    assert len(copied) == 1


@pytest.mark.parametrize("app", ["quill", "lite"])
@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx display"
)
def test_real_native_answer_list_and_task_composer_publication(app, wx_session_app, monkeypatch):
    frame = wx.Frame(None)
    window, view, _owner, service = _native(app, window=frame)
    model = view.model
    model.start_turn("Ask")
    answer = model.append(RecordKind.ANSWER, "Private message", speaker="AI")
    composer = TaskDraftControl(frame, value="Unsent draft", style=wx.TE_MULTILINE)
    panel = answer_list.AgentAnswerListPanel(
        frame,
        model,
        composer=lambda: composer,
        announce=lambda _: None,
        sessions=lambda: (model,),
        open_session=lambda _: None,
    )
    copied = []
    monkeypatch.setattr(
        answer_list, "write_clipboard_text", lambda _wx, text: copied.append(text) or True
    )
    try:
        from quill.core.ai.conversation_model import EventKind, ModelEvent

        panel.on_model_event(ModelEvent(EventKind.APPENDED, tuple(row.id for row in model.records)))
        assert panel._messages.select(answer.id)
        composer.SetSelection(1, 4)
        service.set_presentation_protection(Presenting(True))
        panel.copy_message()
        panel.quote_message()
        assert not copied and composer.GetSelection() == (1, 4)
        assert composer.GetValue() == "Unsent draft"
        service.set_presentation_protection(None)
        panel.copy_message()
        panel.quote_message()
        assert copied == ["Private message"]
        assert composer.GetValue().replace("\r\n", "\n") == "Unsent draft\n\n> Private message\n\n"
    finally:
        unregister_live_agent_view(view)
        frame.Destroy()
