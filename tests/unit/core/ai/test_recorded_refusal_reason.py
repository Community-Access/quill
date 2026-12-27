"""Actual permission decisions survive events as bounded exact-record evidence."""

from typing import Any, cast

import pytest

from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.agent_record_explanation import explain_record
from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.conversation_event_adapter import record_event
from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState
from quill.core.ai.events import AgentEvent, AgentEventKind, RefusalReason
from quill.core.ai.family_tools import FamilyToolRegistry
from quill.core.ai.permission_rules import ACTION_TOOL, Effect, Rule
from quill.core.ai.permissions import PermissionBroker, PermissionCategory, RiskLevel, SafetyProfile
from quill.core.ai.tool_gateway import AgentIdentity, PermissionDeniedError
from tests.unit.core.ai.test_copilot_tool_session import ScriptedApprover
from tests.unit.core.ai.test_family_tools_approvals import _tool
from tests.unit.core.ai.test_tool_gateway import FakeHost, _gateway


def _denied_record(model, events, expected):
    model.start_turn("A private request")
    for event in events:
        record_event(model, event, visible=False)
    refused = [record for record in model.records if record.refusal_reason is not None]
    assert len(refused) == 1
    row = refused[0]
    assert row.kind is RecordKind.TOOL_CALL
    assert row.state is RecordState.DECLINED
    assert row.refusal_reason is expected
    assert row.classic_text is None
    matching = [event for event in events if event.kind is AgentEventKind.TOOL_CALL_DENIED]
    assert len(matching) == 1
    assert row.full_text == matching[0].summary
    assert row.speech_text and row.braille_text
    return row


@pytest.mark.parametrize(
    "case,expected,phrase",
    [
        ("rule", RefusalReason.PERMISSION_RULE, "An applicable permission rule refused"),
        ("broker", RefusalReason.BROKER_POLICY, "permission broker's safety policy refused"),
        ("approval", RefusalReason.NO_APPROVAL, "required approval was not obtained"),
    ],
)
def test_real_family_registry_refusals_record_only_actual_decision(
    tmp_path, case, expected, phrase
):
    events = []
    model = ConversationModel()
    broker = PermissionBroker(
        SafetyProfile.LOCKED_DOWN if case == "broker" else SafetyProfile.BALANCED
    )
    registry = FamilyToolRegistry(
        broker,
        ActivityLog(tmp_path / "activity.json"),
        AgentIdentity("agent", RiskLevel.LOW),
        emit=events.append,
        app_scope="studio",
    )
    ran = []
    tool = _tool(
        "studio.record",
        PermissionCategory.RECORD_AUDIO,
        handler=lambda args: ran.append(args) or "Ran",
    )
    registry.register(tool)
    if case == "rule":
        registry.gate.rules = lambda: [Rule(ACTION_TOOL, tool.name, Effect.DENY)]
    approver = ScriptedApprover(ApprovalChoice.DENY)
    registry.gate.begin_task(approver)
    assert not registry.call(tool.name, {"secret": "private command arguments"}).ok
    assert not ran
    assert bool(approver.asked) is (case == "approval")
    row = _denied_record(model, events, expected)
    text = explain_record(model, row.id)
    assert text and phrase in text
    assert f"turn {row.turn}, status declined" in text
    assert "private command arguments" not in text
    assert "private request" not in text
    assert "studio.record" not in text
    # Actual denial belongs to its record, not another event or later turn.
    model.start_turn("Another request")
    other = model.append(RecordKind.STEP, "Reason: private fake reason.")
    assert phrase in explain_record(model, row.id)
    assert "No separate permission-decision reason was recorded." in explain_record(model, other.id)
    assert "private fake reason" not in explain_record(model, other.id)


@pytest.mark.parametrize(
    "case,expected",
    [
        ("policy", RefusalReason.BROKER_POLICY),
        ("confirmation", RefusalReason.NO_APPROVAL),
        ("preview", RefusalReason.PREVIEW_NOT_ACCEPTED),
    ],
)
def test_actual_gateway_refusals_never_apply_and_record_their_known_boundary(
    tmp_path, case, expected
):
    host = FakeHost(confirm_returns=case != "confirmation", preview_returns=case != "preview")
    gateway, events, _log = _gateway(
        tmp_path, host, risk=RiskLevel.CRITICAL if case == "policy" else RiskLevel.LOW
    )
    if case == "preview":
        assert not gateway.replace_selection("private proposed text")
    else:
        with pytest.raises(PermissionDeniedError):
            gateway.read_current_document()
    assert not host.replacements and not host.checkpoints
    model = ConversationModel()
    row = _denied_record(model, events, expected)
    assert "Recorded permission-decision reason:" in explain_record(model, row.id)
    assert "private proposed text" not in explain_record(model, row.id)


def test_untrusted_raw_reason_and_non_denial_cannot_become_decision_provenance():
    model = ConversationModel()
    model.start_turn("test")
    events = (
        AgentEvent(AgentEventKind.TOOL_CALL_DENIED, "Reason: invented", {"reason": "secret"}),
        AgentEvent(
            AgentEventKind.TOOL_CALL_DENIED,
            "fake typed reason",
            refusal_reason=cast(Any, "permission_rule"),
        ),
        AgentEvent(
            AgentEventKind.TOOL_CALL_COMPLETED, "done", refusal_reason=RefusalReason.NO_APPROVAL
        ),
    )
    for event in events:
        record_event(model, event, visible=True)
    for row in model.records[1:]:
        assert row.refusal_reason is None
        text = explain_record(model, row.id)
        assert "No separate permission-decision reason was recorded." in text
        assert not any(value in text for value in ("invented", "fake typed reason", "secret"))
