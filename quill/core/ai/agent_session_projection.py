"""Phase 1's cross-session presentation and global needs-you queue (#5205).

The caller supplies the actual open conversation models (later the Agent Host
also supplies durable sessions). No sessions are persisted, invented,
resurrected or copied here. Sorting waits while the user reads the native
list, but fresh states are available from the model on deliberate navigation.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from quill.core.ai.agent_row_projection import RowChanges, reconcile_rows
from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
    Session,
    SessionState,
)

__all__ = ["SessionListProjection", "SessionRow", "WaitingRequest", "waiting_requests"]

_NEEDS = "Needs you"
_OTHER = "Other sessions"


@dataclass(frozen=True, slots=True)
class SessionRow:
    id: str
    group: str
    label: str


@dataclass(frozen=True, slots=True)
class WaitingRequest:
    session_id: str
    record_id: str
    created_at: datetime


def waiting_requests(models: Iterable[ConversationModel]) -> tuple[WaitingRequest, ...]:
    """Oldest real pending request across sessions, not the latest active session.

    A request's creation timestamp belongs to the model and is unchanged by
    later activity. Ties within a session preserve the model's record order;
    ties between independent sessions have a deterministic session-ID order.
    The adapter must still check the live model/broker before answering.
    """

    entries: list[tuple[datetime, str, int, WaitingRequest]] = []
    seen: set[tuple[str, str]] = set()
    for model in models:
        for index, record in enumerate(model.records):
            if (
                record.kind in (RecordKind.QUESTION, RecordKind.APPROVAL)
                and record.state is RecordState.PENDING
            ):
                identity = model.session.id, record.id
                if identity in seen:
                    continue
                seen.add(identity)
                request = WaitingRequest(model.session.id, record.id, record.created_at)
                entries.append((record.created_at, model.session.id, index, request))
    entries.sort(key=lambda item: item[:3])
    return tuple(item[3] for item in entries)


def _sorted_sessions(sessions: Iterable[Session]) -> list[Session]:
    return sorted(
        sessions,
        key=lambda item: (
            item.state is not SessionState.NEEDS_YOU,
            -item.last_active.timestamp(),
            item.id,
        ),
    )


def _group(session: Session) -> str:
    return _NEEDS if session.state is SessionState.NEEDS_YOU else _OTHER


def _row(session: Session, index: int, total: int, group: str) -> SessionRow:
    title = session.title or "Untitled session"
    parts = [f"{index + 1} of {total}: {title}"]
    if session.folder_or_document:
        parts.append(session.folder_or_document)
    if session.engine:
        parts.append(session.engine)
    parts.append(str(session.state))
    if session.unread_count:
        parts.append(f"{session.unread_count} unread")
    parts.append(f"Last active {session.last_active.strftime('%Y-%m-%d %H:%M %Z').strip()}")
    return SessionRow(session.id, group, ", ".join(parts))


class SessionListProjection:
    """Needs-you first when entering, row order/group placement frozen while reading."""

    def __init__(self) -> None:
        self.rows: tuple[SessionRow, ...] = ()

    def review_selected(
        self,
        identity: str,
        models: Iterable[ConversationModel],
        saved: Iterable[Session] = (),
    ) -> SessionRow | None:
        """Resolve a visible row against fresh owner-supplied sessions, without sorting."""
        index = next((i for i, row in enumerate(self.rows) if row.id == identity), None)
        if index is None:
            return None
        matches = [
            session
            for session in [*(model.session for model in models), *saved]
            if session.id == identity
        ]
        if len(matches) != 1:
            return None
        session = matches[0]
        return _row(session, index, len(self.rows), _group(session))

    def refresh(
        self,
        models: Iterable[ConversationModel],
        *,
        reading: bool = False,
        focused_id: str = "",
        saved: Iterable[Session] = (),
    ) -> RowChanges[SessionRow]:
        """Refresh labels by stable ID, and sort only when the list is not being read.

        A new waiting session appends at the end while the user reads; its
        actual state is in its row label, and the global needs-you queue is
        always current. Existing rows even keep their group placement until
        the user leaves. A disappearing session is removed by ID, not by
        selecting whatever happens to occupy its old numeric row.
        """

        sessions = _sorted_sessions([*(model.session for model in models), *saved])
        by_id = {session.id: session for session in sessions}
        if len(by_id) != len(sessions):
            raise ValueError("The same conversation cannot appear twice in a session list.")
        old_groups = {row.id: row.group for row in self.rows}
        if reading:
            survivors = [by_id[row.id] for row in self.rows if row.id in by_id]
            old_ids = {row.id for row in self.rows}
            sessions = survivors + [session for session in sessions if session.id not in old_ids]
        rows: list[SessionRow] = []
        for index, session in enumerate(sessions):
            group = _group(session)
            if reading:
                group = old_groups.get(session.id, group)
                if session.id not in old_groups and rows and rows[-1].group == _OTHER:
                    group = _OTHER  # do not insert an item into an earlier group under the reader
            rows.append(_row(session, index, len(sessions), group))
        changes = reconcile_rows(self.rows, rows, focused_id=focused_id if reading else "")
        self.rows = changes.rows
        return changes
