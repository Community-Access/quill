"""Read-only session index over the application's existing saved conversation store.

No provider session, credentials, permission decisions or drafts are restored.
The live model always takes precedence over its existing saved chat identity.
Task history Markdown has no durable resumable engine identity and is excluded.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from quill.core.ai import sessions
from quill.core.ai.conversation_model import Session, SessionState

SAVED_PREFIX = "stored-chat:"


@dataclass(frozen=True, slots=True)
class SavedChat:
    """Stable navigation identity plus display metadata; not a model clone."""

    session_id: str
    title: str
    last_active: datetime
    message_count: int

    @property
    def row_id(self) -> str:
        return SAVED_PREFIX + self.session_id

    def as_session(self) -> Session:
        return Session(
            id=self.row_id,
            title=f"{self.title} (saved conversation)",
            state=SessionState.IDLE,
            last_active=self.last_active,
        )


def saved_chats(directory: Path, *, open_ids: Iterable[str] = ()) -> tuple[SavedChat, ...]:
    """List the actual store; do on a worker for a large history."""
    hidden = frozenset(open_ids)
    rows: list[SavedChat] = []
    for item in sessions.list_sessions(directory=directory):
        if item.session_id in hidden:
            continue
        try:
            stamp = datetime.fromisoformat(item.updated_at)
        except ValueError:
            stamp = datetime(1970, 1, 1, tzinfo=UTC)
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=UTC)
        rows.append(SavedChat(item.session_id, item.title, stamp, item.turn_count))
    return tuple(rows)


def load_selected_chat(directory: Path, row_id: str) -> sessions.WritingSession | None:
    """Revalidate the exact selected saved chat via the original loader."""
    if not row_id.startswith(SAVED_PREFIX):
        return None
    identity = row_id[len(SAVED_PREFIX) :]
    try:
        return sessions.load_session(identity, directory=directory)
    except (OSError, ValueError):
        return None
