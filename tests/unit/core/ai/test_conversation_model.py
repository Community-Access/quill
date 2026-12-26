"""Model and incremental view contract: no account, network, or wx needed."""

from dataclasses import FrozenInstanceError

import pytest

from quill.core.ai.conversation_event_adapter import record_event
from quill.core.ai.conversation_model import (
    ConversationModel,
    EventKind,
    RecordKind,
    RecordState,
    SessionState,
)
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.hosted_chat import Conversation
from quill.ui.agent_views_host import AgentViewsHost, ViewPosition


def test_record_ids_survive_state_updates_and_view_changes():
    model = ConversationModel()
    classic = []
    host = AgentViewsHost(model, classic.append)
    first = model.start_turn(
        "Fix the test",
        attachments=("test.py",),
        mentions=("@src",),
        classic_text="You: Fix the test",
    )
    request = model.append(RecordKind.APPROVAL, "Run tests?", state=RecordState.PENDING)
    seen = []
    detach = host.attach(seen.append)
    model.update(request.id, state=RecordState.DECLINED)
    model.set_state(SessionState.WORKING)
    answer = model.append(
        RecordKind.ANSWER, "No change made.", speaker="AI", classic_text="AI: No change made."
    )
    assert model.turns[0].attachments == ("test.py",)
    assert model.turns[0].mentions == ("@src",)
    assert model.record(request.id).state == RecordState.DECLINED
    assert [event.kind for event in seen] == [
        EventKind.APPENDED,
        EventKind.STATE_CHANGED,
        EventKind.UPDATED,
        EventKind.STATE_CHANGED,
        EventKind.APPENDED,
    ]
    assert seen[2].record_ids == (request.id,)
    assert seen[-1].record_ids == (answer.id,)
    assert [row.id for row in classic] == [first.id, answer.id]
    assert model.messages() == [("You", "Fix the test"), ("AI", "No change made.")]
    detach()
    host.close()
    model.append(RecordKind.NOTE, "After detach", classic_text="After detach")
    assert len(classic) == 2 and len(seen) == 5
    with pytest.raises(FrozenInstanceError):
        first.full_text = "mutated"


def test_hidden_events_do_not_rebuild_or_announce_classic():
    model = ConversationModel()
    rows = []
    host = AgentViewsHost(model, rows.append)
    model.append(RecordKind.NOTE, "Welcome", classic_text="Welcome")
    first = model.start_turn("Test", classic_text="You: Test")
    assert first.turn == 1
    for i in range(200):
        record_event(
            model, AgentEvent(AgentEventKind.TOOL_CALL_REQUESTED, f"Tool {i}"), visible=True
        )
        record_event(
            model, AgentEvent(AgentEventKind.PERMISSION_REQUIRED, f"Approve {i}"), visible=False
        )
    assert len(rows) == 202
    assert rows[1].id == first.id
    assert model.record(rows[2].id).kind == RecordKind.TOOL_CALL
    assert model.session.state == SessionState.IDLE  # observations cannot grant or wait
    host.close()


def test_exact_answer_and_code_blocks():
    model = ConversationModel()
    answer = "**Done**\n```python\nprint(1)\nprint(2)\n```"
    record = model.append(RecordKind.ANSWER, answer)
    assert record.full_text == answer
    assert "**" not in record.speech_text
    assert "Code block" in record.speech_text
    (block,) = model.code_blocks()
    assert (block.language, block.line_count, block.record_id) == ("python", 2, record.id)
    assert block.text == "print(1)\nprint(2)"


def test_hosted_provider_history_is_a_projection():
    chat = Conversation()
    chat.add("user", "Question")
    chat.add("assistant", "Refused", declined=True)
    assert chat.model.messages() == [("You", "Question"), ("AI, declined", "Refused")]
    assert chat.turns[-1].declined
    assert chat.transcript() == "You: Question\n\nAI, declined: Refused"
    assert len(chat.history_for("another", 1000)) == 2


def test_switching_looks_keeps_record_relative_place_without_resetting_running_task():
    model = ConversationModel()
    host = AgentViewsHost(model, lambda _row: None)
    row = model.start_turn("Fix this")
    model.set_state(SessionState.WORKING)
    draft, queued = "an unsent draft", ["later instruction"]
    position = ViewPosition(row.id, "review", 5, (2, 5))
    first, second, restored = [], [], []
    host.switch_view(
        first.append, capture=lambda: position, restore=restored.append, initial=position
    )
    model.append(RecordKind.STEP, "Working")
    host.switch_view(second.append, capture=lambda: position, restore=restored.append)
    model.append(RecordKind.ANSWER, "Done")
    assert first[-1].record_ids == (model.records[1].id,)
    assert second[-1].record_ids == (model.records[2].id,)
    assert restored == [position, position]
    assert model.session.state == SessionState.WORKING
    assert draft == "an unsent draft" and queued == ["later instruction"]
    host.close()


@pytest.mark.parametrize(
    "status,expected",
    [
        ("paused", SessionState.AT_LIMIT),
        ("completed", SessionState.DONE),
        ("cancelled", SessionState.STOPPED),
        ("error", SessionState.STOPPED),
        ("incomplete", SessionState.STOPPED),
    ],
)
def test_finish_withdraws_pending_without_confusing_cancel_with_done(status, expected):
    model = ConversationModel()
    request = model.open_request(RecordKind.APPROVAL, "Allow tests?")
    model.finish(status)
    assert model.session.state == expected
    assert model.record(request.id).state == RecordState.DECLINED
    model.resolve_request(request.id, accepted=True)  # late answer never changes Stop
    assert model.record(request.id).state == RecordState.DECLINED


def test_gateway_and_family_events_cannot_create_phantom_waiting_requests():
    model = ConversationModel()
    model.set_state(SessionState.WORKING)
    # The actual family tool emits the permission prompt, then a denial using a
    # tool name rather than the prompt; direct gateway prepends "Denied:".
    for prompt, denial in (
        ("Run tests?", "Declined: run_tests."),
        ("Allow read?", "Denied: Allow read?"),
    ):
        record_event(model, AgentEvent(AgentEventKind.PERMISSION_REQUIRED, prompt), visible=False)
        request = model.open_request(RecordKind.APPROVAL, prompt)
        model.resolve_request(request.id, accepted=False)
        record_event(model, AgentEvent(AgentEventKind.TOOL_CALL_DENIED, denial), visible=True)
        assert model.session.state == SessionState.WORKING
        assert model.record(request.id).state == RecordState.DECLINED
    first = model.open_request(RecordKind.APPROVAL, "Same prompt")
    second = model.open_request(RecordKind.APPROVAL, "Same prompt")
    model.resolve_request(first.id, accepted=True)
    assert model.session.state == SessionState.NEEDS_YOU
    model.resolve_request(second.id, accepted=True)
    record_event(model, AgentEvent(AgentEventKind.TOOL_CALL_COMPLETED, "Done"), visible=True)
    assert model.session.state == SessionState.WORKING
    assert not any(row.state == RecordState.PENDING for row in model.records)


def test_project_review_snapshot_never_applies_changes():
    from quill.core.ai.change_set import ChangeSet
    from quill.core.ai.conversation_changes import add_review, settle_review

    changes = ChangeSet()
    change = changes.propose_edit("sample.py", "old\n", "new\n", "Fix it")
    model = ConversationModel()
    request = model.open_request(RecordKind.APPROVAL, "Review proposed changes")
    (record_id,) = add_review(model, changes)
    snapshot = model.change_for(record_id)
    assert snapshot is not None and snapshot.accepted is None
    assert snapshot.hunks[0].old_text == "old"
    assert snapshot.hunks[0].new_lines == ("new",)
    settle_review(model, changes, (record_id,), approved=False)
    model.resolve_request(request.id, accepted=False)
    assert model.change_for(record_id).accepted is False
    assert model.record(record_id).state == RecordState.DECLINED
    assert model.session.state == SessionState.WORKING
    assert change.proposed == "new\n"  # snapshot never mutates or applies the change set
