"""Stable model/checkpoint evidence for a read-only Restore readiness review."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from quill.core.ai.conversation_model import (
    ConversationModel,
    Record,
    RecordKind,
    RecordState,
    Session,
    SessionState,
    Turn,
)
from quill.core.ai.restore_provenance import FileReceipt


@dataclass(frozen=True, slots=True)
class TurnAnchor:
    session_id: str
    instruction_record_id: str


class SessionIdentity(Protocol):
    @property
    def session(self) -> Session: ...


def turn_anchor(model: SessionIdentity, turn: Turn) -> TurnAnchor | None:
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
    provenance: tuple[FileReceipt, ...] | None = None


@dataclass(frozen=True, slots=True)
class DirectRestoreLaunch:
    """The exact new user record, passed only by an idle direct Send route."""

    model: ConversationModel
    record: Record
    session_id: str

    def anchor_for(self, instruction: str) -> TurnAnchor | None:
        model = self.model
        if (
            model.session.id != self.session_id
            or model.session.state
            in (SessionState.WORKING, SessionState.NEEDS_YOU, SessionState.AT_LIMIT)
            or any(record.state is RecordState.PENDING for record in model.records)
            or not model.turns
        ):
            return None
        turn = model.turns[-1]
        if (
            turn.records != (self.record,)
            or turn.instruction != instruction
            or turn.attachments
            or turn.mentions
        ):
            return None
        return turn_anchor(model, turn)
