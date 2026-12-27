"""In-process task list metadata, separate from the conversation and runner.

Snoozing and settling are presentation actions, never an engine action.
Needs-you/limit states cannot be hidden by them. This overlay is ephemeral
until the saved-session index owns its persistence; no second history store.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from quill.core.ai.conversation_model import Session, SessionState
from quill.core.arrange import ListState, Row, arrange


class TaskGroup(StrEnum):
    NEEDS_YOU = "Needs you"
    PINNED = "Pinned"
    WORKING = "Working"
    ACTIVE = "Active"
    SETTLED = "Settled"
    SNOOZED = "Snoozed"


@dataclass(frozen=True, slots=True)
class TaskPlacement:
    settled: bool = False
    snoozed_until: datetime | None = None


class TaskLifecycle:
    """An owner-thread overlay keyed by the real model's session identity."""

    def __init__(self) -> None:
        self._placement: dict[str, TaskPlacement] = {}
        self._arrange = ListState()
        self._undo: list[ListState] = []

    def register(self, session: Session) -> None:
        if session.id in self._placement:
            raise ValueError("This task is already registered.")
        self._placement[session.id] = TaskPlacement()

    def remove(self, session_id: str) -> None:
        """Forget an explicitly released live task and its ephemeral arrangement."""
        self._placement.pop(session_id)

        def without(state: ListState) -> ListState:
            return ListState(
                tuple(key for key in state.order if key != session_id),
                tuple(key for key in state.pinned if key != session_id),
            )

        self._arrange = without(self._arrange)
        self._undo = [without(state) for state in self._undo]

    def placement(self, session_id: str) -> TaskPlacement:
        return self._placement[session_id]

    def group(self, session: Session) -> TaskGroup:
        placement = self.placement(session.id)
        if session.state in (SessionState.NEEDS_YOU, SessionState.AT_LIMIT):
            return TaskGroup.NEEDS_YOU
        if session.state == SessionState.WORKING:
            return TaskGroup.WORKING
        if placement.snoozed_until is not None:
            return TaskGroup.SNOOZED
        if placement.settled:
            return TaskGroup.SETTLED
        if session.id in self._arrange.pinned:
            return TaskGroup.PINNED
        return TaskGroup.ACTIVE

    def _require_idle(self, session: Session, *, running: bool) -> None:
        self.placement(session.id)
        if running or session.state in (
            SessionState.WORKING,
            SessionState.NEEDS_YOU,
            SessionState.AT_LIMIT,
        ):
            raise ValueError("Finish the running task or answer its question first.")

    def settle(self, session: Session, *, running: bool, close_idle: Callable[[], None]) -> None:
        """Only settle an idle task, after its owner's terminal cleanup succeeds."""
        self._require_idle(session, running=running)
        if self.placement(session.id).settled:
            return
        close_idle()
        self._placement[session.id] = TaskPlacement(settled=True)

    def snooze(self, session: Session, until: datetime, *, now: datetime, running: bool) -> None:
        self._require_idle(session, running=running)
        if until.utcoffset() is None or now.utcoffset() is None or until <= now:
            raise ValueError("Choose a future date and time, with its time zone.")
        self._placement[session.id] = TaskPlacement(snoozed_until=until)

    def activate(self, session_id: str) -> None:
        self.placement(session_id)
        self._placement[session_id] = TaskPlacement()

    def due(self, now: datetime) -> tuple[str, ...]:
        """Return due IDs exactly once. Caller may announce, not resume a task."""
        if now.utcoffset() is None:
            raise ValueError("The reminder time must have a time zone.")
        ready = sorted(
            (
                (placement.snoozed_until, key)
                for key, placement in self._placement.items()
                if placement.snoozed_until is not None and placement.snoozed_until <= now
            )
        )
        for _, key in ready:
            self.activate(key)
        return tuple(key for _, key in ready)

    def toggle_pin(self, session: Session) -> str:
        self.placement(session.id)
        self._undo.append(self._arrange)
        self._arrange = self._arrange.toggle_pin(session.id)
        return self._arrange.pin_result(
            Row("agent-tasks", session.id, session.title or "Untitled task"), self._placement
        )

    def ordered_group(self, sessions: Iterable[Session], group: TaskGroup) -> tuple[str, ...]:
        ids = tuple(session.id for session in sessions if self.group(session) == group)
        return self._arrange.project(ids)

    def move_pin(self, session: Session, position: int, *, visible: Iterable[Session]) -> str:
        ids = self.ordered_group(visible, TaskGroup.PINNED)
        move = arrange(ids, session.id, position)
        if move.changed:
            self._undo.append(self._arrange)
            self._arrange = self._arrange.save_band(move)
        return move.sentence(session.title or "Untitled task")

    def undo_arrange(self) -> bool:
        if not self._undo:
            return False
        self._arrange = self._undo.pop()
        return True
