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
from quill.core.ai.saved_task_placement import SavedTaskPlacement, edit_placement, take_due_snooze

SAVED_PREFIX = "stored-chat:"


@dataclass(frozen=True, slots=True)
class SavedChat:
    """Stable navigation identity plus display metadata; not a model clone."""

    session_id: str
    title: str
    last_active: datetime
    message_count: int
    placement: SavedTaskPlacement | None = None

    @property
    def row_id(self) -> str:
        return SAVED_PREFIX + self.session_id

    def as_session(self) -> Session:
        label = self.placement.label() if self.placement else ""
        return Session(
            id=self.row_id,
            title=f"{self.title} (saved conversation)" + (f", {label}" if label else ""),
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
        rows.append(SavedChat(item.session_id, item.title, stamp, item.turn_count, item.placement))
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


def _selected_path(directory: Path, row_id: str) -> tuple[Path, str]:
    if not row_id.startswith(SAVED_PREFIX):
        raise ValueError("Select a saved conversation, not an ephemeral task.")
    identity = row_id[len(SAVED_PREFIX) :]
    safe = "".join(ch for ch in identity if ch.isalnum() or ch in "-_")
    if not safe or safe != identity:
        raise ValueError("Invalid saved conversation identity.")
    return directory / f"{identity}.json", identity


def edit_saved_placement(
    directory: Path,
    row_id: str,
    placement: SavedTaskPlacement,
    *,
    now: datetime,
    approved: bool,
    open_ids: frozenset[str],
) -> None:
    """Edit the actual closed saved row only, without a live task or engine."""
    path, identity = _selected_path(directory, row_id)
    edit_placement(path, identity, placement, now=now, approved=approved, open_ids=open_ids)


def take_due_saved_snooze(
    directory: Path,
    row_id: str,
    *,
    now: datetime,
    notifications_enabled: bool,
    open_ids: frozenset[str],
) -> bool:
    path, identity = _selected_path(directory, row_id)
    return take_due_snooze(
        path, identity, now=now, notifications_enabled=notifications_enabled, open_ids=open_ids
    )
