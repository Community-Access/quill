"""Hand work from a Quillin worker thread to the wx UI thread, and wait for it.

Quillin event, timer and file-type handlers run on daemon threads (so a slow
worker never stalls the editor), but the host services they reach -- reading
the editor, inserting text, the clipboard, prompts and the consent dialog --
touch wx widgets, and the UI thread owns every widget (CLAUDE.md, threading
invariant). On wxMSW an off-thread widget call gives intermittent crashes,
hangs and silently wrong text (#2654, #2648).

:func:`call_on_ui_thread` runs a callable on the UI thread through
``wx.CallAfter`` and blocks the *calling* thread for the result, with a
timeout. Called from the UI thread already (a menu-invoked command handler runs
the host synchronously) it simply calls through: queueing and then waiting for
the very thread that is waiting would deadlock.

The module takes the ``wx`` module as an argument and imports nothing from wx,
so it is testable with a fake and never loads wx itself.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from quill.core.quillins.model import QuillinError

#: How long a non-interactive service may wait for the UI thread to run it.
UI_CALL_TIMEOUT = 30.0

#: How long an interactive one (a dialog the user must answer) may wait.
UI_DIALOG_TIMEOUT = 300.0

_RAISE: Any = object()


def is_ui_thread(wx: Any) -> bool:
    """True when the caller is already on the wx UI thread."""

    probe = getattr(wx, "IsMainThread", None)
    if callable(probe):
        return bool(probe())
    return threading.current_thread() is threading.main_thread()


def call_on_ui_thread(
    wx: Any,
    func: Callable[..., Any],
    *args: Any,
    timeout: float = UI_CALL_TIMEOUT,
    default: Any = _RAISE,
) -> Any:
    """Run ``func(*args)`` on the UI thread and return its result.

    Runs inline when wx is unavailable (headless, tests) or when already on the
    UI thread. Otherwise queues it with ``wx.CallAfter`` and waits up to
    ``timeout`` seconds. On timeout the call is abandoned (it will not run if
    the UI thread reaches it later) and ``default`` is returned; with no
    ``default`` a :class:`QuillinError` is raised. An exception raised by
    ``func`` is re-raised on the calling thread.
    """

    call_after = getattr(wx, "CallAfter", None)
    if not callable(call_after) or is_ui_thread(wx):
        return func(*args)

    done = threading.Event()
    abandoned = threading.Event()
    box: dict[str, Any] = {}

    def _run() -> None:
        if abandoned.is_set():
            return
        try:
            box["value"] = func(*args)
        except BaseException as error:  # handed to the waiting thread
            box["error"] = error
        finally:
            done.set()

    call_after(_run)
    if not done.wait(timeout):
        abandoned.set()
        if default is _RAISE:
            raise QuillinError("the editor did not respond in time")
        return default
    if "error" in box:
        raise box["error"]
    return box.get("value")


def run_in_background(owner: Any, name: str, work: Callable[[], None]) -> None:
    """Run a Quillin handler command on ``owner._task_manager`` (#3274).

    The ``background`` both hosts hand to
    :class:`~quill.core.quillins.command_runs.CommandRuns`: the editor and the
    companion apps. With no task manager (a headless test double) it runs inline.
    """

    manager = getattr(owner, "_task_manager", None)
    if manager is None:
        work()
        return
    manager.submit(name, lambda **_kw: work())
