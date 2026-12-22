"""Private local checkpoints of an unsaved QUILL Scan session (#4061).

A checkpoint is an ordinary scan session file, written atomically into a
per-user folder while work is unsaved and removed when the work is saved,
discarded or the app closes normally. One that is still there at the next
launch, with no running instance holding its lock, belongs to a session that
was interrupted, and is offered back. Reading one applies every check an
explicitly opened session gets, so a damaged or hostile file is refused and
nothing from it is used. Page contents are never logged.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
import re
import struct
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile

from quill.core.error_codes import CodedError
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import read_session, write_session

__all__ = [
    "MAX_AGE_SECONDS",
    "MAX_CHECKPOINT",
    "MAX_KEPT",
    "Checkpoint",
    "CheckpointError",
    "CheckpointTooLargeError",
    "Orphan",
    "checkpoint_root",
    "clean",
    "discard",
    "orphans",
    "restore",
]

#: Largest total of page images one checkpoint may hold. A bigger session is
#: not checkpointed (the person is told to save it), so a write stays short.
MAX_CHECKPOINT = 512 * 1024 * 1024
#: Interrupted sessions kept for the person to decide about, newest first.
MAX_KEPT = 3
#: An interrupted session nobody restored is removed after two weeks.
MAX_AGE_SECONDS = 14 * 24 * 60 * 60

_ID = re.compile(r"[0-9a-f]{32}")
_PART = re.compile(r"\.([0-9a-f]{32})\.[0-9a-f]{12}\.part\.qscan")


class CheckpointError(CodedError):
    """A recovery checkpoint could not be written, or is not a valid session."""

    code = "QUILL-IO-SCAN-CHECKPOINT-INVALID"


class CheckpointTooLargeError(CheckpointError):
    """The session holds more page images than one checkpoint may."""

    code = "QUILL-IO-SCAN-CHECKPOINT-TOO-LARGE"


def checkpoint_root() -> Path:
    """The signed-in person's own recovery folder (or a portable copy's); never shared."""
    from quill.io.scanning.scan_paths import recovery_root

    return recovery_root()


def _try_lock(handle: int) -> bool:
    """Take a non-blocking exclusive lock on an open file. False when it is held."""
    try:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _is_live(lock: Path) -> bool:
    """True while a running instance holds *lock*."""
    try:
        handle = os.open(lock, os.O_RDWR)
    except OSError:
        return False
    try:
        return not _try_lock(handle)
    finally:
        os.close(handle)


@dataclass(frozen=True)
class Orphan:
    """A checkpoint left by a session that did not close normally."""

    path: Path
    modified: float
    size: int


class Checkpoint:
    """The one checkpoint a running instance owns, and the lock that says so."""

    def __init__(self, root: Path) -> None:
        root.mkdir(parents=True, exist_ok=True)
        self.id = uuid4().hex
        self.path = root / f"{self.id}.qscan"
        self._lock_path = root / f"{self.id}.lock"
        self._guard = threading.Lock()
        self._closed = False
        self._handle = os.open(self._lock_path, os.O_CREAT | os.O_RDWR)
        os.write(self._handle, b"\0")
        os.lseek(self._handle, 0, os.SEEK_SET)
        if not _try_lock(self._handle):
            os.close(self._handle)
            raise CheckpointError("The recovery folder could not be locked.")

    def write(self, pages: list[ScanPage], current: int) -> None:
        """Replace the checkpoint in one step. On any failure the old one stays."""
        with self._guard:
            if self._closed:
                return
        try:
            total = sum(
                image.stat().st_size
                for page in pages
                for image in (
                    page.image,
                    page.replacement,
                    page.image_undo.replacement if page.image_undo else None,
                )
                if image is not None
            )
            if total > MAX_CHECKPOINT:
                raise CheckpointTooLargeError("The session is too large for a checkpoint.")
            write_session(self.path, pages, current)
        except CheckpointError:
            raise
        except (OSError, ValueError) as error:
            raise CheckpointError("The recovery checkpoint could not be saved.") from error
        with self._guard:
            if self._closed:
                self.path.unlink(missing_ok=True)

    def discard(self) -> None:
        """Remove the checkpoint; the instance keeps its lock and may write again."""
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass

    def close(self, *, keep: bool = False) -> None:
        """A normal end leaves nothing for the next launch to offer.

        *keep* is for an end nobody could refuse, such as Windows signing the
        person out with unsaved work: the lock is released and the checkpoint
        stays, so the next launch offers it.
        """
        with self._guard:
            if self._closed:
                return
            self._closed = not keep
        if not keep:
            self.discard()
        try:
            os.close(self._handle)
            if not keep:
                self._lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def orphans(root: Path) -> list[Orphan]:
    """Checkpoints in *root* that no running instance owns, newest first."""
    found = []
    try:
        entries = list(root.iterdir())
    except OSError:
        return []
    for entry in entries:
        if entry.suffix != ".qscan" or not _ID.fullmatch(entry.stem):
            continue
        try:
            if entry.is_symlink() or not entry.is_file() or _is_live(entry.with_suffix(".lock")):
                continue
            facts = entry.stat()
        except OSError:
            continue
        found.append(Orphan(entry, facts.st_mtime, facts.st_size))
    return sorted(found, key=lambda orphan: orphan.modified, reverse=True)


def discard(path: Path) -> None:
    """Delete an interrupted session's checkpoint and its stale lock."""
    for target in (path, path.with_suffix(".lock")):
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass


def clean(root: Path, *, now: float | None = None) -> None:
    """Apply retention: drop old and surplus orphans, stale locks and partial writes."""
    moment = time.time() if now is None else now
    for index, orphan in enumerate(orphans(root)):
        if index >= MAX_KEPT or moment - orphan.modified > MAX_AGE_SECONDS:
            discard(orphan.path)
    try:
        entries = list(root.iterdir())
    except OSError:
        return
    for entry in entries:
        partial = _PART.fullmatch(entry.name)
        owner = partial.group(1) if partial else entry.stem
        stale_lock = entry.suffix == ".lock" and _ID.fullmatch(entry.stem)
        if not partial and not (stale_lock and not entry.with_suffix(".qscan").exists()):
            continue
        if not _is_live(root / f"{owner}.lock"):
            try:
                entry.unlink(missing_ok=True)
            except OSError:
                pass


def restore(path: Path, destination: Path) -> tuple[list[ScanPage], int]:
    """Read an interrupted session into *destination* with every session check."""
    try:
        return read_session(path, destination)
    except (OSError, ValueError, KeyError, BadZipFile, struct.error) as error:
        raise CheckpointError("The recovery copy is damaged and was not restored.") from error
