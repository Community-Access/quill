"""Bounded, reviewable conversation context for Fork from This Turn (#5206).

No inherited connection, permission, tool, attachment, checkpoint, or session
state. The host must explicitly review these exact excerpts and then start a
fresh supervised task. Nothing in this module sends, writes, or launches.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
    SessionState,
    Turn,
)
from quill.core.ai.project import scrub

_MAX_TURNS = 20
_MAX_CHARS = 24_000
_MAX_BYTES = 96 * 1024
_SETTLED = frozenset({SessionState.DONE, SessionState.IDLE})


def stable_turn(model: ConversationModel, number: int) -> Turn:
    """Resolve an actual completed instruction turn, not a row or ordinal."""
    turn = next((row for row in model.turns if row.number == number), None)
    if turn is None or number <= 0 or not turn.instruction.strip():
        raise ValueError("Choose a completed instruction turn.")
    if any(row.state == RecordState.PENDING for row in turn.records):
        raise ValueError("This turn still needs a response.")
    if turn == model.turns[-1] and model.session.state not in _SETTLED:
        raise ValueError("Wait for the selected turn to finish.")
    if not any(
        row.kind == RecordKind.ANSWER and row.state == RecordState.DONE and row.full_text.strip()
        for row in turn.records
    ):
        raise ValueError("There is no completed answer in the selected turn.")
    return turn


@dataclass(frozen=True, slots=True)
class ForkContext:
    session_id: str
    turn: int
    record_ids: tuple[str, ...]
    text: str
    omitted_turns: int
    redacted: bool


def prepare_fork(model: ConversationModel, number: int) -> ForkContext:
    """Explicit preview: only settled instructions and AI answer excerpts.

    Approval and question records, notes, file changes, tools, raw output,
    attachments, and mentions never travel. Older turns outside the bound are
    omitted explicitly. No truncation of a selected excerpt is hidden.
    """
    stable_turn(model, number)
    earlier = [turn for turn in model.turns if 0 < turn.number <= number]
    chosen = earlier[-_MAX_TURNS:]
    sections = []
    identities = []
    redacted = False
    included = 0
    source_chars = 0
    for turn in chosen:
        try:
            stable_turn(model, turn.number)
        except ValueError:
            if turn.number == number:
                raise
            continue
        included += 1
        source_chars += len(turn.instruction)
        if source_chars > _MAX_CHARS:
            raise ValueError("The earlier context is too long; choose a smaller fork.")
        instruction = scrub(turn.instruction)
        redacted |= instruction != turn.instruction
        sections.append(f"Turn {turn.number}, earlier user instruction:\n{instruction}")
        for row in turn.records:
            if row.kind != RecordKind.ANSWER or row.state != RecordState.DONE:
                continue
            source_chars += len(row.full_text)
            if source_chars > _MAX_CHARS:
                raise ValueError("The earlier context is too long; choose a smaller fork.")
            answer = scrub(row.full_text)
            redacted |= answer != row.full_text
            identities.append(row.id)
            sections.append(f"Turn {turn.number}, earlier AI answer:\n{answer}")
    text = "\n\n".join(sections)
    if len(text) > _MAX_CHARS or len(text.encode("utf-8")) > _MAX_BYTES:
        raise ValueError("The earlier context is too long; choose a smaller fork.")
    return ForkContext(
        model.session.id,
        number,
        tuple(identities),
        text,
        len(earlier) - included,
        redacted,
    )


def fork_is_current(model: ConversationModel, preview: ForkContext) -> bool:
    """Recheck after consent; refuse stale/foreign or modified preview text."""
    try:
        return (
            model.session.id == preview.session_id and prepare_fork(model, preview.turn) == preview
        )
    except (ValueError, UnicodeError):
        return False
