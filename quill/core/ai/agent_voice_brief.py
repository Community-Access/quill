"""Bounded spoken summaries of actual agent state for Brief Me and audio recap.

No engine query or audio export is initiated. Use the existing local voice
delivery adapter for explicit reading and the existing audio exporter only
after the person selects a destination. Accepted reviews are not applied files.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import datetime

from quill.core.ai.conversation_model import (
    ConversationModel,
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
