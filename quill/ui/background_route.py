"""Run one slow step of a command off the UI thread, and come back on it.

A frozen window is silent to a screen reader, which reads as a crash. The
commands that use this keep every dialog, sentence and focus move they had;
only the slow middle -- Pandoc, liblouis, git, a folder of snapshots -- moves to
the frame's :class:`~quill.stability.task_manager.TaskManager`, whose results
come back through ``wx.CallAfter`` and are dropped once the window has closed.

*still_wanted* is the caller's own staleness test (the document that asked is
gone, the dialog was closed): a result that fails it is dropped without a word,
because an answer about something the user has left is noise at best.

A host with no task manager (a frame built by hand in a test, a surface opened
before the frame finished starting) runs the work inline, so the command still
does what it says.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["run_off_ui_thread"]


def run_off_ui_thread(
    host: Any,
    name: str,
    work: Callable[[], Any],
    done: Callable[[Any], None],
    failed: Callable[[BaseException], None],
    *,
    still_wanted: Callable[[], bool] | None = None,
) -> None:
    """Run *work* on a worker; call *done* or *failed* on the UI thread."""

    def wanted() -> bool:
        return still_wanted is None or bool(still_wanted())

    def on_success(_operation: str, result: Any) -> None:
        if wanted():
            done(result)

    def on_failure(_operation: str, error: BaseException) -> None:
        if wanted():
            failed(error)

    manager = getattr(host, "_task_manager", None)
    if manager is None:
        try:
            result = work()
        except Exception as error:  # noqa: BLE001 - reported by the caller's own handler
            on_failure("", error)
            return
        on_success("", result)
        return
    manager.submit(
        name=name,
        func=lambda **_kwargs: work(),
        on_success=on_success,
        on_failure=on_failure,
    )
