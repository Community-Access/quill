"""Cooperative pause at worker checkpoints, shared by the two durable queues.

A request is observable before it is acknowledged. Only the worker can call
a job paused. No locks are held while waiting, and Stop always wins.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

REQUESTED = "pausing"
PAUSED = "paused"
KEY = "pause"


def pause_state(data: dict[str, Any]) -> str:
    value = data.get(KEY)
    return value if value in (REQUESTED, PAUSED) and isinstance(value, str) else ""


def change_pause(data: dict[str, Any], pause: bool, *, acknowledge: bool) -> bool:
    """Change one record under its store's lock. Never revive a withdrawn request."""
    previous = pause_state(data)
    if acknowledge:
        if previous != REQUESTED:
            return False
        data[KEY] = PAUSED
    elif pause and not previous:
        data[KEY] = REQUESTED
    elif not pause and previous:
        data.pop(KEY, None)
    else:
        return False
    return True


def checkpoint(
    read: Callable[[], tuple[bool, str]],
    acknowledge: Callable[[], bool],
    cancelled: Callable[[], bool],
    *,
    heartbeat: Callable[[], object] | None = None,
    wait: Callable[[float], Any] = time.sleep,
) -> bool:
    """Worker only. Return true for cancellation, and re-read after every wake."""
    last_beat = time.monotonic()
    while not cancelled():
        stop, state = read()
        if stop:
            return True
        if not state:
            return False
        if state == REQUESTED and not acknowledge():
            wait(0.02)  # Resume or Stop raced the acknowledgment.
            continue
        if heartbeat is not None and time.monotonic() - last_beat >= 10:
            heartbeat()
            last_beat = time.monotonic()
        wait(0.2)
    return True
