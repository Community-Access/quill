"""Braille-first and Guided projections; no speech or permission engine."""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.ai.agent_row_projection import RowChanges, reconcile_rows
from quill.core.ai.agent_session_projection import waiting_requests
from quill.core.ai.answer_list import answer_rows
from quill.core.ai.conversation_changes_view import change_file_row
from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
    SessionState,
)
from quill.core.ai.spoken_answer import speakable_answer
from quill.core.speech_text import first_sentence


def _sentences(text: str) -> tuple[str, ...]:
    remaining = text.strip()
    result: list[str] = []
    while remaining:
        sentence = first_sentence(remaining)
        if not sentence or not remaining.startswith(sentence):
            result.append(remaining)
            break
        result.append(sentence)
        remaining = remaining[len(sentence) :].strip()
    return tuple(result)


def whole_word_parts(text: str, max_chars: int) -> tuple[str, ...]:
    if max_chars <= 0:
        raise ValueError("row length must be positive")
    result: list[str] = []
    for sentence in _sentences(text):
        current = ""
        for word in sentence.split():
            if current and len(current) + len(word) + 1 > max_chars:
                result.append(current)
                current = ""
            current = f"{current} {word}" if current else word
        if current:
            result.append(current)
    return tuple(result)


@dataclass(frozen=True, slots=True)
class BrailleStatus:
    compact: str
    accessible: str

    @property
    def announcement(self) -> str:
        return self.accessible


def braille_status(model: ConversationModel) -> BrailleStatus:
    state = model.session.state
    if state is SessionState.WORKING:
        steps = (
            sum(row.kind is RecordKind.STEP for row in model.turns[-1].records)
            if model.turns
            else 0
        )
        return BrailleStatus(
            f"W{steps}" if steps else "W",
            f"Working, {steps} recorded step" + ("s" if steps != 1 else "") if steps else "Working",
        )
    if state is SessionState.NEEDS_YOU:
        pending = len(waiting_requests([model]))
        return BrailleStatus(
            f"?{pending}" if pending else "?",
            f"Needs you, {pending} request" + ("s" if pending != 1 else "") + " waiting"
            if pending
            else "Needs you",
        )
    return {
        SessionState.IDLE: BrailleStatus("IDLE", "Idle"),
        SessionState.DONE: BrailleStatus("OK", "Done"),
        SessionState.STOPPED: BrailleStatus("STOP", "Stopped"),
        SessionState.AT_LIMIT: BrailleStatus("LIMIT", "At a limit"),
    }[state]


@dataclass(frozen=True, slots=True)
class BrailleRow:
    id: str
    record_id: str
    turn: int
    part: int
    label: str

    @property
    def announcement(self) -> str:
        return self.label


def braille_rows(model: ConversationModel, *, max_chars: int = 80) -> tuple[BrailleRow, ...]:
    if max_chars <= 0:
        raise ValueError("row length must be positive")
    rows: list[BrailleRow] = []
    for answer in answer_rows(model):
        record = model.record(answer.id)
        change = change_file_row(model, record.id)
        prefix = record.speaker or record.kind.value
        if prefix == "AI" and model.session.engine:
            prefix = model.session.engine
        if record.kind in (RecordKind.QUESTION, RecordKind.APPROVAL):
            prefix += {
                RecordState.PENDING: " waiting",
                RecordState.DONE: " settled",
                RecordState.DECLINED: " declined",
            }[record.state]
        body = (change.label if change else speakable_answer(record.full_text)) or "(empty)"
        # Count the actual speaker/status words within the requested compact
        # width, not just the body. Indivisible tokens remain whole.
        for i, part in enumerate(whole_word_parts(f"{prefix}: {body}", max_chars)):
            rows.append(
                BrailleRow(
                    f"{record.id}:braille:{i}",
                    record.id,
                    record.turn,
                    i,
                    part,
                )
            )
    return tuple(rows)


class BrailleProjection:
    def __init__(self, model: ConversationModel, *, max_chars: int = 80) -> None:
        self.model = model
        self.max_chars = max_chars
        self.rows: tuple[BrailleRow, ...] = ()

    def refresh(self, *, focused_id: str = "") -> RowChanges[BrailleRow]:
        delta = reconcile_rows(
            self.rows,
            braille_rows(self.model, max_chars=self.max_chars),
            focused_id=focused_id,
        )
        self.rows = delta.rows
        return delta


@dataclass(frozen=True, slots=True)
class GuidedAnswer:
    record_id: str
    plain_text: str
    announcement: str

    @property
    def braille_announcement(self) -> str:
        return self.announcement


def guided_answer(model: ConversationModel, *, record_id: str = "") -> GuidedAnswer | None:
    relevant = (RecordKind.ANSWER, RecordKind.ERROR, RecordKind.LIMIT)
    record = (
        model.record(record_id)
        if record_id
        else next(
            (row for row in reversed(model.turns[-1].records) if row.kind in relevant),
            None,
        )
        if model.turns
        else None
    )
    if record is None or record.kind not in relevant:
        return None
    plain = speakable_answer(record.full_text)
    sentences = _sentences(plain)
    if not sentences:
        return None
    said = (
        " ".join(sentences)
        if len(sentences) <= 2
        else sentences[0].rstrip(".!?") + ". Full answer below."
    )
    return GuidedAnswer(record.id, plain, said)
