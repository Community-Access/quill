"""Run a Quillin handler command off the UI thread, one run per command at a time.

A handler command spawns a worker interpreter, handshakes, may wait on a
consent dialog and waits up to 5 s for the worker to close; on the UI thread
that froze the window (#3274). :class:`CommandRuns` is the one implementation
both hosts share -- the companion apps' :class:`~quill.core.quillins.app_host.QuillinAppHost`
and the editor's ``QuillinsMenuMixin`` -- so the rule cannot drift between them:

* ``background(name, work)`` runs the handler (normally the app's task
  manager); ``None`` runs it inline;
* a command already running is refused, not queued, and the refusal is said
  **once** per run ("<title> is still running."), never on every press;
* a pool that refuses the work is reported once through ``announce``.

``announce`` must itself be safe to call from any thread (each host passes one
that reaches the UI thread). The module imports nothing from wx.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

#: ``background(name, work)``: run ``work`` somewhere other than the caller.
Background = Callable[[str, Callable[[], None]], None]


class CommandRuns:
    """Tracks which handler commands are running and starts new runs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running: dict[str, bool] = {}  # command id -> "still running" said

    def is_running(self, command_id: str) -> bool:
        with self._lock:
            return command_id in self._running

    def run(
        self,
        command_id: str,
        title: str,
        work: Callable[[], None],
        *,
        background: Background | None,
        announce: Callable[[str], None],
    ) -> None:
        """Start ``work`` for ``command_id`` unless a run of it is in flight."""

        with self._lock:
            said = self._running.get(command_id)
            self._running[command_id] = said is not None
        if said is not None:
            if not said:
                announce(f"{title} is still running.")
            return

        def _work() -> None:
            try:
                work()
            finally:
                with self._lock:
                    self._running.pop(command_id, None)

        if background is None:
            _work()
            return
        try:
            background(f"quillin-command:{command_id}", _work)
        except Exception as error:  # noqa: BLE001 - the pool refused the work
            with self._lock:
                self._running.pop(command_id, None)
            announce(f"Quillin error: {error}")
