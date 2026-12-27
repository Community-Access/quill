"""Normalize existing agent events for the shared model, without speaking."""

from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
)
from quill.core.ai.events import AgentEvent, AgentEventKind

_KINDS = {
    AgentEventKind.AGENT_THINKING_SUMMARY: RecordKind.STEP,
    AgentEventKind.TOOL_CALL_REQUESTED: RecordKind.TOOL_CALL,
    AgentEventKind.TOOL_CALL_ALLOWED: RecordKind.TOOL_CALL,
    AgentEventKind.TOOL_CALL_DENIED: RecordKind.TOOL_CALL,
    AgentEventKind.TOOL_CALL_COMPLETED: RecordKind.TOOL_CALL,
    AgentEventKind.PATCH_PROPOSED: RecordKind.FILE_CHANGE,
    AgentEventKind.PATCH_APPLIED: RecordKind.FILE_CHANGE,
    AgentEventKind.PERMISSION_REQUIRED: RecordKind.STEP,
    AgentEventKind.WARNING: RecordKind.NOTE,
    AgentEventKind.ERROR: RecordKind.ERROR,
}


def record_event(model: ConversationModel, event: AgentEvent, *, visible: bool) -> None:
    """Record events as observations, not permission or lifecycle decisions.

    Harnesses do not consistently supply a stable call/request ID on events;
    some emit only a denial sentence, or a tool-completed event after approval.
    The UI/broker's actual pending-queue identity owns waiting and settlement.
    Text deltas are coalesced by the window before becoming answer records.
    """
    if event.summary and event.kind != AgentEventKind.AGENT_TEXT_DELTA:
        model.append(
            _KINDS.get(event.kind, RecordKind.NOTE),
            event.summary.strip(),
            classic_text=event.summary.strip() if visible else None,
            refusal_reason=event.refusal_reason
            if event.kind is AgentEventKind.TOOL_CALL_DENIED
            else None,
            state=RecordState.DECLINED
            if event.kind == AgentEventKind.TOOL_CALL_DENIED
            else RecordState.DONE,
        )
