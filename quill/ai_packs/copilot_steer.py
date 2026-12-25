"""Steering a running Copilot turn with the SDK's immediate send (#2549).

Split from :mod:`quill.ai_packs.copilot_tool_session` to keep that module
inside its size budget (GATE-11). ``session.send(note, mode="immediate")`` adds
a user message to the turn that is running: the engine reads it at its next
model call and never interrupts a running tool, and a note is never a
permission answer. The contract is :mod:`quill.core.ai.task_messages`.
"""

from __future__ import annotations

import asyncio
import threading
from typing import Any

from quill.core.ai.task_messages import STEER_RETURNED, STEER_TAKEN

__all__ = ["CopilotSteering"]

#: A steer sent as the turn was ending may start a turn of its own. After a
#: steered turn goes idle, wait this long for the engine to begin one, and at
#: most ``_STEER_TURN_SECONDS`` for it to finish, so its work is never cut off.
_STEER_SETTLE_SECONDS = 3.0
_STEER_TURN_SECONDS = 900.0
#: Events that mean the engine is working on a turn.
_WORK_EVENTS = ("assistant.message", "assistant.message_delta", "user.message")


class CopilotSteering:
    """What :class:`~quill.ai_packs.copilot_tool_session.CopilotToolSession` adds for Steer."""

    _lock: threading.Lock
    _loop: asyncio.AbstractEventLoop | None
    _session: Any
    _cancelled: bool
    _turn_done: asyncio.Event | None
    _turn_error: str
    _wait_turn: Any

    def _init_steering(self) -> None:
        #: ``(outcome, text)``: a steered note was taken in, or came back unread.
        self.steer_listener: Any = None
        #: Whether a steer went to the engine during the turn running now.
        self._steered = False
        self._activity: asyncio.Event | None = None
        #: Steers accepted from the window and not yet handed to the engine.
        self._steers_in: list[str] = []

    def steer(self, note: str) -> bool:
        """Add *note* to the running turn (the SDK's immediate send); False when idle.

        The engine reads it at its next model call and never interrupts a
        running tool; a note is a user message, never a permission answer.
        """
        text = note.strip()
        loop = self._loop
        if not text or loop is None or self._session is None or self._cancelled:
            return False
        with self._lock:
            self._steers_in.append(text)
        try:
            loop.call_soon_threadsafe(lambda: loop.create_task(self._steer(text)))
        except RuntimeError:  # the loop already closed
            with self._lock:
                if text in self._steers_in:
                    self._steers_in.remove(text)
            return False
        return True

    def _return_unsent_steers(self) -> None:
        """The run is over: a note that never reached the engine goes back."""
        with self._lock:
            notes, self._steers_in = self._steers_in, []
        for note in notes:
            self._tell_steer(STEER_RETURNED, note)

    async def _steer(self, note: str) -> None:
        with self._lock:
            if note not in self._steers_in:
                return  # the run ended and already returned it
            self._steers_in.remove(note)
        session = self._session
        done = self._turn_done
        if session is None or done is None or done.is_set():
            self._tell_steer(STEER_RETURNED, note)  # the turn ended first
            return
        self._steered = True
        try:
            await session.send(note, mode="immediate")
        except Exception:  # noqa: BLE001 - a note the engine refused goes back
            self._tell_steer(STEER_RETURNED, note)
            return
        self._tell_steer(STEER_TAKEN, note)

    def _tell_steer(self, outcome: str, note: str) -> None:
        listener = self.steer_listener
        if callable(listener):
            listener(outcome, note)

    async def _settle_steers(self) -> None:
        """A steered turn went idle: if the note started a turn of its own, wait for it.

        A note that reached the engine as its turn was ending is run as a new
        turn. Closing the session then would cut that work off, so the session
        waits briefly for the engine to start working again, and then for it to
        finish.
        """
        steered, self._steered = self._steered, False
        if not steered or self._cancelled or self._turn_error:
            return
        self._activity = asyncio.Event()
        self._turn_done = asyncio.Event()
        try:
            await asyncio.wait_for(self._activity.wait(), _STEER_SETTLE_SECONDS)
        except TimeoutError:
            return  # nothing more is running: the note was read inside the turn
        finally:
            self._activity = None
        try:
            await asyncio.wait_for(self._wait_turn(), _STEER_TURN_SECONDS)
        except TimeoutError:
            pass
