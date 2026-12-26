"""Stable model/checkpoint evidence for a read-only Restore readiness review."""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.ai.conversation_model import ConversationModel, RecordKind, Turn


@dataclass(frozen=True, slots=True)
class TurnAnchor:
    session_id: str
    instruction_record_id: str


def turn_anchor(model: ConversationModel, turn: Turn) -> TurnAnchor | None:
    """First actual user instruction record, never display turn number alone."""
    if turn.number <= 0 or not turn.records:
        return None
    first = turn.records[0]
    if first.kind is not RecordKind.NOTE or first.speaker != "You" or not turn.instruction.strip():
        return None
    if first.full_text != turn.instruction:
        return None
    return TurnAnchor(model.session.id, first.id)


@dataclass(frozen=True, slots=True)
class TurnRestoreEvidence:
    anchor: TurnAnchor
    checkpoint_id: str | None
    closed: bool
    complete: bool
    external_effects: bool = False
    frontier_id: str | None = None
