"""Explain only recorded application-side decisions, never a model's motive."""

from __future__ import annotations

from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState
from quill.core.ai.events import RefusalReason

_ACTIONS = frozenset({
    RecordKind.PLAN,
    RecordKind.STEP,
    RecordKind.TOOL_CALL,
    RecordKind.COMMAND,
    RecordKind.FILE_CHANGE,
    RecordKind.ERROR,
})

_REFUSALS = {
    RefusalReason.PERMISSION_RULE: "An applicable permission rule refused the request.",
    RefusalReason.BROKER_POLICY: "The permission broker's safety policy refused the request.",
    RefusalReason.NO_APPROVAL: "The required approval was not obtained.",
    RefusalReason.PREVIEW_NOT_ACCEPTED: "The required change preview was not accepted.",
}


def explain_record(model: ConversationModel, record_id: str) -> str | None:
    try:
        record = model.record(record_id)
    except KeyError:
        return None
    if record.kind not in _ACTIONS:
        return None
    heading = f"Recorded {record.kind.value}, turn {record.turn}, status {record.state.value}."
    reason = (
        _REFUSALS.get(record.refusal_reason)
        if record.kind is RecordKind.TOOL_CALL
        and record.state is RecordState.DECLINED
        and record.refusal_reason is not None
        else None
    )
    if reason is None:
        explanation = "No separate permission-decision reason was recorded."
    else:
        explanation = f"Recorded permission-decision reason: {reason}"
    return (
        f"{heading}\n\n{explanation}\n\n"
        "A request's stated explanation is not proof of why the AI chose it. "
        "Read the original selected record in the ordinary reader."
    )
