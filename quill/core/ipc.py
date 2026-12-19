from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from quill.core.file_lock import guarded_write
from quill.core.paths import app_data_dir

# Held open for the lifetime of the primary instance. The OS releases the
# advisory lock automatically when this process exits for ANY reason — clean
# quit, crash, or hard kill — so a leftover lock file can NEVER block a new
# instance. There is no PID to go stale and nothing to "self-heal": if a
# process is gone, its lock is gone. That is what makes the single-instance
# guard just work no matter how the previous run ended.
_lock_handle: IO[str] | None = None
#: The slot ``_lock_handle`` holds, so this process never counts itself as
#: "another instance" (a held byte-range lock reads as locked through any
#: second handle, even in the process that holds it).
_lock_slot: str | None = None


def try_claim_primary_instance(slot: str = "") -> bool:
    """Return True if this process is now the single primary instance.

    Backed by an OS advisory file lock (``flock`` on POSIX, ``msvcrt.locking``
    on Windows) held for the process lifetime — not by a PID written to disk.
    The kernel owns the lock's lifecycle, so a stale lock file is impossible.

    ``slot`` namespaces the lock so sibling apps that share one data dir (QUILL,
    Quill Radio, Quill Cast) each get their own single-instance guard: the empty
    default is QUILL's, ``"radio"`` is Quill Radio's, and so on. Two copies of
    the *same* app collide; two *different* apps do not.
    """
    global _lock_handle, _lock_slot
    if _lock_handle is not None:
        return True  # already claimed by this process; idempotent

    lock_path = _lock_file_path(slot)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # O_RDWR|O_CREAT (no truncate, no append) so writes are positioned and
        # an existing lock held by a live instance is left untouched.
        fd = os.open(str(lock_path), os.O_RDWR | os.O_CREAT, 0o644)
        handle = os.fdopen(fd, "r+", encoding="utf-8")
    except OSError:
        return False

    if not _acquire_os_lock(handle):
        handle.close()
        return False  # another live instance holds the lock

    # We hold the lock. Record our pid for diagnostics only — the lock, not
    # this content, is authoritative. A write failure must never drop the claim.
    try:
        handle.seek(0)
        handle.write(_lock_payload())
        handle.truncate()
        handle.flush()
    except OSError:
        pass
    _lock_handle = handle
    _lock_slot = slot
    return True


def release_primary_instance(slot: str = "") -> None:
    """Release the OS lock (if held) and remove the lock file."""
    global _lock_handle, _lock_slot
    handle = _lock_handle
    _lock_handle = None
    _lock_slot = None
    if handle is not None:
        try:
            _release_os_lock(handle)
        finally:
            try:
                handle.close()
            except OSError:
                pass
    _lock_file_path(slot).unlink(missing_ok=True)


def _acquire_os_lock(handle: IO[str]) -> bool:
    """Take an exclusive, non-blocking lock. False if another process holds it."""
    fileno = handle.fileno()
    if os.name == "nt":
        import msvcrt

        try:
            handle.seek(0)
            msvcrt.locking(fileno, msvcrt.LK_NBLCK, 1)
        except OSError:
            return False
        return True

    import fcntl

    try:
        fcntl.flock(fileno, fcntl.LOCK_EX | fcntl.LOCK_NB)  # type: ignore[attr-defined]
    except OSError:
        return False
    return True


def _release_os_lock(handle: IO[str]) -> None:
    fileno = handle.fileno()
    if os.name == "nt":
        import msvcrt

        try:
            handle.seek(0)
            msvcrt.locking(fileno, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        return

    import fcntl

    try:
        fcntl.flock(fileno, fcntl.LOCK_UN)  # type: ignore[attr-defined]
    except OSError:
        pass


def probe_primary_instance(slot: str = "", *, lock_dir: Path | None = None) -> bool | None:
    """Whether a live process holds *slot*'s single-instance lock, without claiming it.

    For a caller that only needs to *know* -- QuillVille's "Running" column --
    and must never take the lock, because an app starting at that instant
    would then believe another copy of itself was open and quit.

    ``True``: held by a live process. ``False``: nobody holds it (no lock file,
    or one left by a process that has gone, whose lock went with it). ``None``:
    this could not be told, and the caller says so rather than guessing.

    On Windows the lock is a mandatory byte-range lock on byte 0
    (:func:`_acquire_os_lock`), so simply *reading* that byte through a second
    handle fails while it is held -- the probe takes nothing. On POSIX the lock
    is advisory and cannot be observed without taking it, so the answer is
    ``None``.

    *lock_dir* overrides the folder the lock files live in (tests).
    """
    name = f"instance-{slot}.lock" if slot else "instance.lock"
    path = (lock_dir if lock_dir is not None else app_data_dir() / "ipc") / name
    if os.name != "nt":
        return False if not path.exists() else None
    try:
        fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_BINARY", 0))
    except FileNotFoundError:
        return False
    except OSError:
        return None
    try:
        first = os.read(fd, 1)
    except PermissionError:
        return True  # ERROR_LOCK_VIOLATION: another process holds byte 0
    except OSError as error:
        return True if getattr(error, "winerror", 0) == 33 else None
    finally:
        os.close(fd)
    # An empty file cannot show a lock on byte 0 (it lies past the end).
    return False if first else None


def other_running_instances(*, lock_dir: Path | None = None) -> list[str]:
    """Slots ("" is QUILL's) whose lock a live process other than this one holds.

    Every QuillVille app shares one profile and keeps its single-instance lock
    in its ``ipc`` folder, so this is "which family apps are using this
    profile right now" (review #3150). Only a lock known to be held counts;
    off Windows, where a lock cannot be observed without taking it, the
    answer is empty.
    """
    folder = lock_dir if lock_dir is not None else app_data_dir() / "ipc"
    if not folder.is_dir():
        return []
    held: list[str] = []
    for path in sorted(folder.glob("instance*.lock")):
        slot = path.stem[len("instance-") :] if path.stem.startswith("instance-") else ""
        if _lock_handle is not None and slot == _lock_slot:
            continue
        if probe_primary_instance(slot, lock_dir=folder) is True:
            held.append(slot)
    return held


def wait_until_requests_taken(timeout_s: float, slot: str = "", *, poll_s: float = 0.1) -> bool:
    """True once the primary has drained the open-request queue (review #2436).

    The primary renames the queue away when it takes the requests, so the
    queue file being gone is its acknowledgement. False after *timeout_s*.
    """
    import time

    queue = _queue_file_path(slot)
    deadline = time.monotonic() + timeout_s
    while True:
        if not queue.exists():
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(poll_s)


def _lock_payload() -> str:
    return json.dumps({"pid": os.getpid()})


@dataclass(frozen=True, slots=True)
class OpenRequest:
    path: Path
    line: int | None = None
    column: int | None = None
    action: str = "open"


def enqueue_open_request(
    path: Path | None,
    *,
    line: int | None = None,
    column: int | None = None,
    action: str = "open",
    slot: str = "",
) -> None:
    queue_path = _queue_file_path(slot)
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the append handle inside the same cross-process lock as the rename.
    # Otherwise a POSIX writer can append to a file already claimed for reading.
    with guarded_write(queue_path, require_lock=True):
        with queue_path.open("a", encoding="utf-8", newline="\n") as handle:
            payload = (
                {"action": "show"}
                if path is None
                else {
                    "action": (action or "open").strip().lower(),
                    "path": str(path),
                    "line": line,
                    "column": column,
                }
            )
            handle.write(json.dumps(payload, ensure_ascii=True) + "\n")
            handle.flush()


def drain_open_requests(slot: str = "") -> list[OpenRequest | None]:
    queue_path = _queue_file_path(slot)
    claimed = queue_path.with_name(queue_path.name + ".draining")
    if not queue_path.exists() and not claimed.exists():
        return []
    try:
        # The UI timer never waits for a writer or another drain. Finish an
        # earlier interrupted read before claiming the next batch. The separate
        # reader lock lets new launches enqueue as soon as the rename finishes.
        with guarded_write(claimed, timeout_s=0, require_lock=True):
            if not claimed.exists():
                with guarded_write(queue_path, timeout_s=0, require_lock=True):
                    os.replace(queue_path, claimed)
            text = claimed.read_text(encoding="utf-8", errors="surrogateescape")
            claimed.unlink()
    except OSError:
        # A busy writer, a temporary read error or a failed unlink leaves
        # the batch available to the next poll without dispatching it twice.
        return []
    requests: list[OpenRequest | None] = []
    for line in text.split("\n"):
        if not line.strip():
            continue
        try:
            # Reject only the damaged line. Never invent a replacement path.
            raw = json.loads(line.encode("utf-8"))
        except (ValueError, RecursionError):
            continue
        if not isinstance(raw, dict):
            continue
        action = str(raw.get("action", "open")).strip().lower()
        if action == "show":
            requests.append(None)
            continue
        if isinstance(raw.get("path"), str):
            line_number = raw.get("line")
            column_number = raw.get("column")
            requests.append(
                OpenRequest(
                    path=Path(raw["path"]),
                    line=int(line_number) if isinstance(line_number, int) else None,
                    column=int(column_number) if isinstance(column_number, int) else None,
                    action=action or "open",
                )
            )
    return requests


def _lock_file_path(slot: str = "") -> Path:
    name = f"instance-{slot}.lock" if slot else "instance.lock"
    return app_data_dir() / "ipc" / name


def _queue_file_path(slot: str = "") -> Path:
    name = f"open-requests-{slot}.jsonl" if slot else "open-requests.jsonl"
    return app_data_dir() / "ipc" / name
