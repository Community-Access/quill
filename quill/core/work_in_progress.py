"""Work an update must not restart under (#2560) -- wx-free.

An update that restarts the app while an AI task or a command is running, or
while an instruction is typed and not yet sent, loses work a blind user cannot
easily see was lost or put back together. Any window holding such work
registers a *reason*: a callable answering, at the moment it is asked, a clause
such as "Do a Document Task is still running a task", or "" when nothing is
unfinished. The shared update bridge (:mod:`quill.ui.update_apply`) asks
:func:`why_not_now` before it restarts; every app uses that one bridge, so one
check covers them all, QUILL Lite included.

A reason is asked on the UI thread, so it may read its own controls; one that
raises counts as nothing unfinished, because a broken window must not stop
every update for good.
"""

from __future__ import annotations

import itertools
import threading
from collections.abc import Callable

__all__ = ["Reason", "hold", "reset_for_tests", "why_not_now"]

#: Returns a clause saying what is unfinished, or "" when nothing is.
Reason = Callable[[], str]

_lock = threading.Lock()
_next = itertools.count(1)
_reasons: dict[int, Reason] = {}


def hold(reason: Reason) -> Callable[[], None]:
    """Register *reason*; returns the call that removes it again (safe to repeat)."""
    with _lock:
        key = next(_next)
        _reasons[key] = reason

    def release() -> None:
        with _lock:
            _reasons.pop(key, None)

    return release


def why_not_now() -> str:
    """The first unfinished work's clause, or "" when a restart loses nothing."""
    with _lock:
        reasons = list(_reasons.values())
    for reason in reasons:
        try:
            said = str(reason() or "").strip()
        except Exception:  # noqa: BLE001 - a broken reason must not block updates forever
            continue
        if said:
            return said
    return ""


def reset_for_tests() -> None:
    with _lock:
        _reasons.clear()
