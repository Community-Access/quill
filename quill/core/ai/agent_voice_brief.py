"""Bounded spoken summaries of actual agent state for Brief Me and audio recap.

No engine query or audio export is initiated. Use the existing local voice
delivery adapter for explicit reading and the existing audio exporter only
after the person selects a destination. Accepted reviews are not applied files.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from weakref import ReferenceType, ref

from quill.core.ai.conversation_model import (
    ConversationModel,
    Record,
    RecordKind,
    RecordState,
    SessionState,
)
from quill.core.ai.spoken_answer import first_sentence_and_length

Redact = Callable[[str], str]


def _short(text: str, redact: Redact) -> str:
    safe = first_sentence_and_length(redact(text))
    return safe[:317].rstrip() + "..." if len(safe) > 320 else safe


def _status(model: ConversationModel, redact: Redact) -> str:
    request = next(
        (
            record
            for record in model.records
            if record.state is RecordState.PENDING
            and record.kind in (RecordKind.QUESTION, RecordKind.APPROVAL)
        ),
        None,
    )
    title = _short(model.session.title or "Untitled conversation", redact)
    status = f"{title}. {model.session.state.value}."
    if request is not None:
        return f"{status} Waiting for you: {_short(request.full_text, redact)}"
    accepted = {
        change.path
        for change in model.changes
        if change.accepted is True or any(change.accepted_hunks)
    }
    if accepted:
        status += f" {len(accepted)} file change decisions accepted for application."
    latest = next(
        (record for record in reversed(model.records) if record.kind is RecordKind.ANSWER), None
    )
    if latest is not None:
        status += f" {_short(latest.full_text, redact)}"
    return status


def brief_models(
    models: Iterable[ConversationModel], *, redact: Redact, since: datetime | None = None
) -> str:
    """Summarize live needs-you/working plus recently settled models."""
    rows = [
        model
        for model in models
        if model.session.state
        in (SessionState.WORKING, SessionState.NEEDS_YOU, SessionState.AT_LIMIT)
        or since is None
        or model.session.last_active >= since
    ]
    rows.sort(
        key=lambda model: (
            model.session.state is not SessionState.NEEDS_YOU,
            -model.session.last_active.timestamp(),
            model.session.id,
        )
    )
    if not rows:
        return "No new agent conversations to brief."
    return (
        f"{len(rows)} conversations. "
        + " ".join(_status(model, redact) for model in rows[:20])
        + (" And more conversations in the Sessions list." if len(rows) > 20 else "")
    )


def recap_model(model: ConversationModel, *, redact: Redact) -> str:
    """Prepare safe, short text for an explicit local audio export."""
    latest_turn = next((turn for turn in reversed(model.turns) if turn.instruction), None)
    requested = (
        _short(latest_turn.instruction, redact) if latest_turn else "No instruction recorded."
    )
    recap = f"What you asked: {requested} {_status(model, redact)}"
    if latest_turn is None:
        return recap + " No recorded instruction to assess."
    changes = [model.change_for(row.id) for row in latest_turn.records]
    undecided = sum(1 for change in changes if change is not None and change.accepted is None)
    waiting = [
        row
        for row in latest_turn.records
        if row.kind in (RecordKind.QUESTION, RecordKind.APPROVAL)
        and row.state is RecordState.PENDING
    ]
    parts = []
    if undecided:
        parts.append(f"{undecided} recorded file change decisions remain undecided.")
    if waiting:
        parts.append(f"{len(waiting)} recorded requests still need a decision.")
    if not parts:
        parts.append("No undecided file change or waiting request recorded in the latest turn.")
    return recap + " What remains in the records: " + " ".join(parts)


# An on-demand cursor belongs to one application's live windows, not a clock,
# settings file, provider or global session list. Keep only opaque identities
# and state; never retain answers, prompt text or change paths in the cursor.
_RecordMark = tuple[RecordState, bool | None, tuple[bool, ...]]
_ACTIVE = (SessionState.WORKING, SessionState.NEEDS_YOU, SessionState.AT_LIMIT)
_BRIEF_LIMIT = 20


@dataclass(frozen=True)
class _BriefMark:
    model: ReferenceType[ConversationModel]
    state: SessionState
    records: dict[str, _RecordMark]


@dataclass(frozen=True)
class BriefReport:
    text: str
    seen: tuple[tuple[str, _BriefMark], ...]
    cursor: object
    revision: int


def _mark(model: ConversationModel, row: Record) -> _RecordMark:
    change = model.change_for(row.id)
    return (
        row.state,
        change.accepted if change is not None else None,
        change.accepted_hunks if change is not None else (),
    )


def _new_status(model: ConversationModel, changed: list[Record], redact: Redact) -> str:
    title = _short(model.session.title or "Untitled conversation", redact)
    status = f"{title}. {model.session.state.value}."
    if changed:
        status += f" {len(changed)} new or changed " + (
            "record." if len(changed) == 1 else "records."
        )
    pending = [
        row
        for row in model.records
        if row.kind in (RecordKind.QUESTION, RecordKind.APPROVAL)
        and row.state is RecordState.PENDING
    ]
    if pending:
        status += (
            f" {len(pending)} "
            + ("request" if len(pending) == 1 else "requests")
            + " waiting for you."
        )
        latest = next((row for row in pending if row in changed), None)
        if latest is not None:
            status += " " + _short(latest.full_text, redact)
    answer = next((row for row in reversed(changed) if row.kind is RecordKind.ANSWER), None)
    if answer is not None:
        status += " " + _short(answer.full_text, redact)
    problems = [row for row in changed if row.kind in (RecordKind.ERROR, RecordKind.LIMIT)]
    if problems:
        status += f" {len(problems)} new or changed problem " + (
            "record." if len(problems) == 1 else "records."
        )
    decisions = sum(
        1
        for row in changed
        if (change := model.change_for(row.id)) is not None
        and (change.accepted is True or any(change.accepted_hunks))
    )
    if decisions:
        status += (
            f" {decisions} file change "
            + ("decision" if decisions == 1 else "decisions")
            + " accepted for application."
        )
    return status


class BriefCursor:
    """Prepare an incremental summary; acknowledge only rows actually delivered."""

    def __init__(self) -> None:
        self._seen: dict[str, _BriefMark] = {}
        self._identity = object()
        self._revision = 0

    def prepare(self, models: Iterable[ConversationModel], *, redact: Redact) -> BriefReport:
        # The host must already have excluded other owners and Presenting.
        rows: list[tuple[ConversationModel, _BriefMark, list[Record]]] = []
        unchanged_active = 0
        identities = set()
        for model in models:
            identity = model.session.id
            if identity in identities:
                continue
            identities.add(identity)
            previous = self._seen.get(identity)
            if previous is not None and previous.model() is not model:
                previous = None
            marks = {row.id: _mark(model, row) for row in model.records}
            changed = [
                row
                for row in model.records
                if previous is None or previous.records.get(row.id) != marks[row.id]
            ]
            state = model.session.state
            if previous is None and not changed and state is SessionState.IDLE:
                continue
            if previous is not None and not changed and previous.state is state:
                if state in _ACTIVE:
                    unchanged_active += 1
                continue
            rows.append((model, _BriefMark(ref(model), state, marks), changed))
        rows.sort(
            key=lambda row: (
                row[0].session.state is not SessionState.NEEDS_YOU,
                -row[0].session.last_active.timestamp(),
                row[0].session.id,
            )
        )
        shown = rows[:_BRIEF_LIMIT]
        unseen = len(rows) - len(shown)
        parts = [
            f"{len(rows)} open agent "
            + ("conversation" if len(rows) == 1 else "conversations")
            + " with new recorded activity."
            if rows
            else "No new recorded activity in open agent conversations."
        ]
        parts.extend(_new_status(model, changed, redact) for model, _, changed in shown)
        if unchanged_active:
            parts.append(
                f"{unchanged_active} active "
                + ("conversation has" if unchanged_active == 1 else "conversations have")
                + " no new recorded update."
            )
        if unseen:
            parts.append(
                f"{unseen} more "
                + ("conversation remains" if unseen == 1 else "conversations remain")
                + " for the next brief."
            )
        parts.append("Closed or archived conversations are not included.")
        return BriefReport(
            " ".join(parts),
            tuple((model.session.id, mark) for model, mark, _ in shown),
            self._identity,
            self._revision,
        )

    def acknowledge(self, report: BriefReport) -> None:
        # Reentrant or foreign delivery must never move the cursor backward.
        if report.cursor is not self._identity or report.revision != self._revision:
            return
        self._revision += 1
        # A report's exact snapshots, not a fresh model read, are acknowledged.
        # Dead models cannot be replayed or keep a cursor growing indefinitely.
        self._seen = {
            identity: mark for identity, mark in self._seen.items() if mark.model() is not None
        }
        self._seen.update(report.seen)
