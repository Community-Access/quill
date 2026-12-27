"""Actual UI dispatch protection when a future owner installs Presenting policy."""

from types import SimpleNamespace

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.approvals import ApprovalChoice, ApprovalRequest
from quill.core.ai.family_tools import FamilyTool
from quill.core.ai.hosted_chat import Conversation
from quill.ui import agent_window, ai_conversation_tools
from quill.ui.agent_presenting_output import conversation_output_pairs
from quill.ui.agent_window_plan import AgentPlanFirstMixin
from tests.unit.ui.test_agent_owner_parked_requests import Controller


def test_presenting_holds_real_executable_permission_until_exit(monkeypatch):
    actor = Controller()
    actor._presentation_policy = Presenting(True)
    actor.IsActive = lambda: True
    asked = []
    monkeypatch.setattr(
        agent_window,
        "ask_approval",
        lambda _p, text, **_kw: (asked.append(text), ApprovalChoice.ONCE)[1],
    )
    request = ApprovalRequest(
        FamilyTool("doc.test", "Test", lambda _args: None), "Run sensitive step"
    )
    actor._present(request)
    item = actor.pending.waiting()[0]
    identity = actor._pending_model_ids[item.id]
    actor.answer_pending(item)
    assert not request.answered and not asked and actor._parked
    assert actor._model.record(identity).state.value == "pending"
    actor._presentation_policy = Presenting(False)
    actor.answer_pending(item)
    assert request.answered and asked == ["Run sensitive step"]


def test_hosted_read_pairs_are_masked_and_export_refuses_before_chooser():
    conversation = Conversation()
    conversation.add("user", "password='short private secret'")
    conversation.add("assistant", "Ordinary answer")
    window = SimpleNamespace(_conversation=conversation, _presentation_policy=Presenting(True))
    pairs = conversation_output_pairs(window)
    assert "short private secret" not in repr(pairs)
    assert "Ordinary answer" in repr(pairs)
    notes, chooser = [], []
    result = ai_conversation_tools.export_conversation_to_file(
        window, pairs, notes.append, choose=lambda *_: chooser.append(True)
    )
    assert result is None and not chooser and "Exit Presenting" in notes[0]
    window._presentation_policy = Presenting(False)
    assert "short private secret" in repr(conversation_output_pairs(window))


def test_plan_review_is_held_before_accessing_executable_plan():
    notes = []
    planned = SimpleNamespace(
        _presentation_policy=Presenting(True), _hooks=SimpleNamespace(announce=notes.append)
    )
    AgentPlanFirstMixin.review_plan(planned)
    assert "Exit Presenting" in notes[0]


def test_unmasked_output_and_clipboard_are_not_opened_during_presenting(monkeypatch):
    from quill.ui import agent_answer_list_panel
    from quill.ui.agent_window_activity import AgentWindowActivityMixin
    from quill.ui.agent_window_replies import AgentRepliesMixin
    from quill.ui.project_task_window import ProjectTaskWindow

    notes = []
    controller = SimpleNamespace(
        _presentation_policy=Presenting(True),
        _hooks=SimpleNamespace(announce=notes.append),
        _announce=notes.append,
    )
    # No model, runner, clipboard, activity provider or editor is supplied:
    # every route must stop before trying to access them.
    agent_answer_list_panel.AgentAnswerListPanel.copy_message(controller)
    AgentWindowActivityMixin.show_activity(controller)
    AgentRepliesMixin.read_in_editor(controller)
    AgentRepliesMixin.ask_aside(controller)
    ProjectTaskWindow.open_output(controller)
    ProjectTaskWindow.open_transcript(controller)
    assert len(notes) == 6 and all("Exit Presenting" in note for note in notes)
