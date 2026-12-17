"""Bounded cross-process locks for shared read-modify-write operations.

A permanent, empty sibling of the historical lock marker carries an OS lock.
The kernel drops that lock at close or process exit. Never unlink the sibling:
a waiter might already have it open, and a new file would split the writers
between two independent locks. Only the OS owner may check, replace or clean
up the short-lived marker used by older builds.
"""

from __future__ import annotations

import errno
import logging
import os
import secrets
import sys
import time
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager, suppress
from pathlib import Path
from threading import Event, Lock
from typing import BinaryIO

__all__ = ["DEFAULT_LOCK_TIMEOUT_S", "guarded_write", "local_write_turn", "serialized_write"]

logger = logging.getLogger(__name__)

DEFAULT_LOCK_TIMEOUT_S = 2.0
_POLL_S = 0.02
_LEGACY_STALE_S = 30.0
_PREFIX = b"quill-guard-v1:"

# The OS still arbitrates between applications. Inside one process, do not
# let the releasing thread reclaim a file while an older writer is polling.
_turn_lock = Lock()
_turns: dict[Path, deque[Event]] = {}


@contextmanager
def local_write_turn(path: Path, *, timeout_s: float) -> Iterator[float]:
    """Queue one local edit and yield the time still available for the file lock.

    An event per waiter hands off directly to the next in line. Neither file
    I/O nor the wait holds the registry lock. The queue lives only as long as
    someone is using it, including when a waiter times out during handoff.
    """
    deadline = time.monotonic() + timeout_s
    key = Path(os.path.abspath(path))
    ticket = Event()
    with _turn_lock:
        queue = _turns.setdefault(key, deque())
        if not queue:
            ticket.set()
        queue.append(ticket)
    try:
        if not ticket.wait(max(0.0, deadline - time.monotonic())):
            raise TimeoutError(f"timed out waiting for a local writer at {path}")
        yield max(0.0, deadline - time.monotonic())
    finally:
        with _turn_lock:
            first = queue[0] is ticket
            queue.remove(ticket)
            if not queue:
                del _turns[key]
            elif first:
                queue[0].set()


@contextmanager
def serialized_write(
    path: Path,
    *,
    timeout_s: float = DEFAULT_LOCK_TIMEOUT_S,
    stale_after_s: float | None = None,
) -> Iterator[None]:
    """Keep a local writer's turn through the entire cross-process edit."""
    with (
        local_write_turn(path, timeout_s=timeout_s) as remaining,
        guarded_write(path, timeout_s=remaining, stale_after_s=stale_after_s, require_lock=True),
    ):
        yield


def _try_lock(handle: BinaryIO) -> bool:
    """Nonblocking, on a distinct open file description for each writer."""
    try:
        if sys.platform == "win32":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        if error.errno in (errno.EAGAIN, errno.EACCES, errno.EDEADLK):
            return False
        raise
    return True


def _claim_marker(path: Path, stale_s: float, clock: Callable[[], float]) -> bytes | None:
    """Under the OS lock, recover a previous owner or respect a legacy writer."""
    token = _PREFIX + secrets.token_hex(16).encode("ascii")
    try:
        with path.open("rb") as existing:
            previous = existing.read(len(token) + 1)
            # A marked owner cannot still hold the OS lock we just acquired.
            # Only an older build's marker needs the historical age heuristic.
            if not previous.startswith(_PREFIX):
                if clock() - os.fstat(existing.fileno()).st_mtime <= stale_s:
                    return None
        path.unlink()
    except FileNotFoundError:
        pass
    try:
        with path.open("xb") as marker:
            marker.write(token)
    except FileExistsError:
        # An older build won the race to create the compatibility marker.
        return None
    return token


def _release_marker(path: Path, token: bytes) -> None:
    # Runs before closing the OS lock. A replaced marker belongs to someone else.
    with suppress(OSError):
        with path.open("rb") as marker:
            if marker.read(len(token) + 1) != token:
                return
        path.unlink()


@contextmanager
def guarded_write(
    path: Path,
    *,
    timeout_s: float = DEFAULT_LOCK_TIMEOUT_S,
    lock_path: Path | None = None,
    stale_after_s: float | None = None,
    clock: Callable[[], float] = time.time,
    require_lock: bool = False,
) -> Iterator[None]:
    """Hold the same lock across both the read and the subsequent write.

    Durable callers set require_lock=True to fail on timeout or lock error.
    Best-effort callers retain their bounded wait and unlocked fallback.
    stale_after_s only ages out markers from older builds (default 30 s).
    It never revokes a live OS lock, even if the system clock jumps forward.
    """
    marker = lock_path or path.with_name(path.name + ".lock")
    guard = marker.with_name(marker.name + ".guard")
    stale_s = _LEGACY_STALE_S if stale_after_s is None else stale_after_s
    deadline = time.monotonic() + timeout_s
    with ExitStack() as held:
        while True:
            try:
                marker.parent.mkdir(parents=True, exist_ok=True)
                handle = held.enter_context(guard.open("a+b"))
                if _try_lock(handle):
                    token = _claim_marker(marker, stale_s, clock)
                    if token is not None:
                        held.callback(_release_marker, marker, token)
                        break
            except OSError:
                if require_lock:
                    raise
                held.close()
                break
            # Drop the handle before sleeping, including on legacy contention.
            held.close()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                if require_lock:
                    raise TimeoutError(f"timed out waiting for the lock at {marker}")
                logger.warning("Lock %s is busy; writing anyway", marker)
                break
            time.sleep(min(_POLL_S, remaining))
        yield
