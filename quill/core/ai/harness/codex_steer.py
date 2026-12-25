"""Steering a running Codex turn with ``turn/steer`` (#2549).

Split from :mod:`quill.core.ai.harness.codex` to keep that module inside its
size budget (GATE-11). The session's turn loop calls :meth:`_deliver_steers`
every quarter second and :meth:`_return_steers` when the turn ends; the engine
reads a note at its next step boundary and never interrupts a running tool
call, and a note is never an approval answer. The contract is
:mod:`quill.core.ai.task_messages`. wx-free and strict-typed.
"""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Callable
from typing import Any

from quill.core.ai.task_messages import STEER_RETURNED, STEER_TAKEN

__all__ = ["CodexSteering"]


class CodexSteering:
    """What :class:`~quill.core.ai.harness.codex.CodexToolSession` adds for Steer."""

    _lock: threading.Lock
    _cancelled: bool
    _thread_id: str

    def _init_steering(self) -> None:
        #: ``(outcome, text)``: a steered note was taken in, or came back unread.
        self.steer_listener: Callable[[str, str], None] | None = None
        self._steers: deque[str] = deque()
        self._steerable = False

    def steer(self, note: str) -> bool:
        """Add *note* to the running turn (``turn/steer``); False when none runs.

        The request goes out from the turn's own thread within a quarter of a
        second. The engine reads it at its next step boundary and never
        interrupts a running tool call; a note is not an approval answer.
        """
        text = note.strip()
        with self._lock:
            if not text or not self._steerable or self._cancelled:
                return False
            self._steers.append(text)
        return True

    def _deliver_steers(self, server: Any, turn_id: str) -> None:
        while True:
            with self._lock:
                if not self._steers:
                    return
                note = self._steers.popleft()
            taken = bool(turn_id) and server.turn_steer(self._thread_id, turn_id, note)
            self._tell_steer(STEER_TAKEN if taken else STEER_RETURNED, note)

    def _return_steers(self) -> None:
        with self._lock:
            self._steerable = False
            notes = list(self._steers)
            self._steers.clear()
        for note in notes:
            self._tell_steer(STEER_RETURNED, note)

    def _tell_steer(self, outcome: str, note: str) -> None:
        listener = self.steer_listener
        if listener is not None:
            listener(outcome, note)
