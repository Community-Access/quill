"""Answer List presentation of the shared conversation model (#5205 5.4).

No second message store: rows cache only display labels and stable record IDs.
Read/copy/review always look up the current, original model text. Normal
messages, actual waiting questions/approvals, and structured changes are
visible; raw background progress/tool events belong to Outline/Activity.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.ai.agent_row_projection import RowChanges, reconcile_rows
from quill.core.ai.chat_navigation import (
    ChatMessage,
    message_view_html,
    recent_message_sentence,
    row_label,
)
from quill.core.ai.conversation_model import (
    EventKind,
    ModelEvent,
    Record,
    RecordKind,
    RecordState,
)
from quill.core.ai.presented_conversation import ConversationReader

__all__ = [
    "AnswerListProjection",
    "AnswerRow",
    "ReviewContent",
    "answer_rows",
    "chat_message_for",
    "next_waiting",
    "review_message",
    "spoken_recent",
    "visible_records",
    "reply_quote",
]


@dataclass(frozen=True, slots=True)
class AnswerRow:
    id: str
    turn: int
    kind: RecordKind
    label: str


def _visible(model: ConversationReader, record: Record) -> bool:
    return (
        bool(record.speaker)
        or record.kind
        in (
            RecordKind.ANSWER,
            RecordKind.QUESTION,
            RecordKind.APPROVAL,
            RecordKind.ERROR,
            RecordKind.LIMIT,
        )
        or (record.kind is RecordKind.FILE_CHANGE and model.change_for(record.id) is not None)
    )


def _speaker(model: ConversationReader, record: Record) -> str:
    if record.kind is RecordKind.QUESTION:
        return {
            RecordState.PENDING: "Question waiting",
            RecordState.DONE: "Question answered",
            RecordState.DECLINED: "Question dismissed",
        }[record.state]
    if record.kind is RecordKind.APPROVAL:
        return {
            RecordState.PENDING: "Approval waiting",
            RecordState.DONE: "Approval allowed",
            RecordState.DECLINED: "Approval declined",
        }[record.state]
    if record.kind is RecordKind.FILE_CHANGE:
        change = model.change_for(record.id)
        if change is not None:
            if change.accepted is True or any(change.accepted_hunks):
                return "Accepted file change"
            return "Change declined" if change.accepted is False else "Proposed change"
    if record.kind is RecordKind.ERROR:
        return record.speaker or "Error"
    if record.kind is RecordKind.LIMIT:
        return record.speaker or "Limit"
    if record.speaker == "AI" and model.session.engine:
        return model.session.engine
    if record.speaker == "AI, declined" and model.session.engine:
        return f"{model.session.engine}, declined"
    return record.speaker or model.session.engine or "AI"


def visible_records(model: ConversationReader) -> tuple[Record, ...]:
    """Records relevant to conversation reading, shared with other looks."""
    return tuple(record for record in model.records if _visible(model, record))


def _messages(model: ConversationReader) -> tuple[tuple[Record, ChatMessage], ...]:
    visible = visible_records(model)
    return tuple(
        (
            record,
            ChatMessage(index + 1, len(visible), _speaker(model, record), record.full_text),
        )
        for index, record in enumerate(visible)
    )


def _accepted_by_turn(model: ConversationReader) -> dict[int, set[str]]:
    """Count reviewed/accepted file decisions, not claims of completed writes.

    Phase 0 snapshots the choices before the worker applies them. They are
    evidence of approval, not yet evidence that every write succeeded.
    """

    changed: dict[int, set[str]] = {}
    for record in model.records:
        change = model.change_for(record.id)
        if change is not None and (change.accepted is True or any(change.accepted_hunks)):
            changed.setdefault(record.turn, set()).add(change.path)
    return changed


def answer_rows(model: ConversationReader) -> tuple[AnswerRow, ...]:
    """Numbered, speech-safe message labels; code stays intact in the review field."""

    changed = _accepted_by_turn(model)
    rows: list[AnswerRow] = []
    for record, message in _messages(model):
        label = row_label(message)
        count = len(changed.get(record.turn, ()))
        if record.kind is RecordKind.ANSWER and count:
            label += f" Accepted {count} file change{'s' if count != 1 else ''}."
        rows.append(AnswerRow(record.id, record.turn, record.kind, label))
    return tuple(rows)


@dataclass(frozen=True, slots=True)
class ReviewContent:
    record_id: str
    plain_text: str
    formatted_html: str | None = None


def chat_message_for(model: ConversationReader, record_id: str) -> ChatMessage:
    """The existing native review-dialog contract, with the current model text."""
    record = model.record(record_id)
    found = next((msg for row, msg in _messages(model) if row.id == record_id), None)
    return found or ChatMessage(1, 1, _speaker(model, record), record.full_text)


def review_message(
    model: ConversationReader, record_id: str, *, formatted: bool = False
) -> ReviewContent:
    """One original message for review/copy, optionally as safe Markdown HTML.

    A host lacking a formatted browser can simply request the plain field.
    Existing message_view_html escapes raw model HTML and disallows network
    images in this viewer; the original Markdown remains copyable as text.
    """

    record = model.record(record_id)
    rendered: str | None = None
    if formatted:
        try:
            rendered = message_view_html(chat_message_for(model, record_id))
        except ImportError:
            pass  # a renderer missing on this machine leaves the plain field
    return ReviewContent(record.id, record.full_text, rendered)


def spoken_recent(model: ConversationReader, n: int) -> str:
    """The existing recent-ten habit, projected onto the visible answer rows."""

    return recent_message_sentence([message for _record, message in _messages(model)], n)


def reply_quote(model: ConversationReader, record_id: str) -> str:
    """Quote the selected original text in the composer without sending it."""

    text = model.record(record_id).full_text
    return "\n".join(f"> {line}" if line else ">" for line in text.split("\n")) + "\n\n"


def next_waiting(model: ConversationReader, after_id: str = "") -> str | None:
    """Next actual pending question or approval by record order, wrapping once."""

    records = model.records
    start = next((i + 1 for i, row in enumerate(records) if row.id == after_id), 0)
    for row in (*records[start:], *records[:start]):
        if row.kind in (RecordKind.QUESTION, RecordKind.APPROVAL) and (
            row.state is RecordState.PENDING
        ):
            return row.id
    return None


class AnswerListProjection:
    """Display-only cache for incremental appends and selected-row freeze.

    Supply the selected record ID while either the list row or its review
    field is being read. Existing display text stays still and new rows
    append. The host keeps its own ViewPosition (caret/selection); an update
    never asks it to replace unchanged review text or make an announcement.
    """

    def __init__(self, model: ConversationReader) -> None:
        self.model = model
        self.rows: tuple[AnswerRow, ...] = ()

    def refresh(self, *, focused_id: str = "") -> RowChanges[AnswerRow]:
        changes = reconcile_rows(self.rows, answer_rows(self.model), focused_id=focused_id)
        self.rows = changes.rows
        return changes

    def refresh_event(self, event: ModelEvent, *, focused_id: str = "") -> RowChanges[AnswerRow]:
        """Host callback: invisible activity does not even rebuild row labels."""

        if event.kind in (EventKind.APPENDED, EventKind.UPDATED) and event.record_ids:
            displayed = {row.id for row in self.rows}
            if not any(
                record_id in displayed or _visible(self.model, self.model.record(record_id))
                for record_id in event.record_ids
            ):
                return RowChanges(self.rows)
        return self.refresh(focused_id=focused_id)
