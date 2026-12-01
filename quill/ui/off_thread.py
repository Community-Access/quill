"""Run blocking work off the wx UI thread and apply the result back on it.

Network calls, git/ssh subprocesses and whole-file reads must never run in a
wx event handler: the window stops painting and the screen reader goes silent
for the whole wait (family #3855). ``run_off_thread`` is the one shape every
such call site uses:

* ``work()`` runs on a ``TaskManager`` worker (no new threading primitive);
* ``done(result)`` / ``failed(error)`` run on the UI thread through
  ``wx.CallAfter``, and only when ``alive()`` is still true (the dialog was not
  closed meanwhile) and ``current()`` still holds (a newer request did not
  supersede this one -- see ``LatestOnly``);
* the start is announced once and the outcome is the caller's to announce from
  ``done`` / ``failed`` (GATE-13: say what the user cannot already hear).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

__all__ = ["LatestOnly", "run_off_thread", "shared_task_manager"]

_manager: Any = None
_manager_lock = threading.Lock()


def shared_task_manager() -> Any:
    """The process-wide ``TaskManager`` for dialogs that have no host of their own."""
    global _manager
    with _manager_lock:
        if _manager is None:
            from quill.stability.task_manager import TaskManager

            _manager = TaskManager()
        return _manager


class LatestOnly:
    """A stale-result token: only the most recently issued request applies."""

    def __init__(self) -> None:
        self._generation = 0

    def issue(self) -> Callable[[], bool]:
        """Start a new request; return a predicate true only while it is the latest."""
        self._generation += 1
        mine = self._generation
        return lambda: mine == self._generation


def run_off_thread(
    work: Callable[[], Any],
    done: Callable[[Any], None],
    *,
    failed: Callable[[BaseException], None] | None = None,
    name: str = "ui-offload",
    announce: Callable[[str], None] | None = None,
    busy: str | None = None,
    alive: Callable[[], bool] | None = None,
    current: Callable[[], bool] | None = None,
    submit: Callable[..., Any] | None = None,
    call_after: Callable[..., Any] | None = None,
) -> None:
    """Run ``work`` on a worker thread and hand its result to ``done`` on the UI thread."""
    if call_after is None:
        import wx

        call_after = wx.CallAfter
    if submit is None:
        submit = shared_task_manager().submit
    if busy and announce is not None:
        announce(busy)

    def _still_wanted() -> bool:
        if alive is not None and not alive():
            return False
        return current is None or current()

    def _run(**_kw: Any) -> Any:
        return work()

    def _ok(_name: str, result: Any) -> None:
        def apply() -> None:
            if _still_wanted():
                done(result)

        call_after(apply)

    def _bad(_name: str, error: BaseException) -> None:
        def apply() -> None:
            if not _still_wanted():
                return
            if failed is not None:
                failed(error)
            elif announce is not None:
                announce(f"That did not work: {error}")

        call_after(apply)

    submit(name, _run, on_success=_ok, on_failure=_bad)
