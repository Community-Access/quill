"""Worker-side Save Episode Audio As with a separate overwrite decision."""

from __future__ import annotations

import os
import stat
import tempfile
from collections.abc import Callable
from pathlib import Path

from quill.core.podcasts.chapter_audio import publish_audio


def _unchanged(before: os.stat_result, after: os.stat_result) -> bool:
    return (
        os.path.samestat(before, after)
        and before.st_size == after.st_size
        and before.st_mtime_ns == after.st_mtime_ns
        and before.st_ctime_ns == after.st_ctime_ns
    )


def _existing(path: Path) -> os.stat_result | None:
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def save_copy(
    source: Path,
    target: Path,
    *,
    approved: os.stat_result | None,
    check_cancelled: Callable[[], None],
) -> Path | os.stat_result:
    """Return the saved path, or an existing file's identity for UI confirmation.

    The source remains managed by Cast. Copy in bounded chunks into a private
    sibling directory, then publish a complete file on the target volume.
    """
    check_cancelled()
    original = source.stat()
    if not stat.S_ISREG(original.st_mode) or not original.st_size:
        raise OSError("The downloaded audio is missing or empty.")
    existing = _existing(target)
    if existing is not None:
        if not stat.S_ISREG(existing.st_mode) or os.path.samestat(original, existing):
            raise OSError("Choose a different name to keep the original episode.")
        if approved is None and existing.st_ino:
            return existing

    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".quill-audio-") as scratch:
        staged = Path(scratch) / "episode"
        with source.open("rb") as incoming, staged.open("xb") as outgoing:
            opened = os.fstat(incoming.fileno())
            while True:
                check_cancelled()
                block = incoming.read(1024 * 1024)
                if not block:
                    break
                outgoing.write(block)
            outgoing.flush()
            os.fsync(outgoing.fileno())
            if (
                outgoing.tell() != original.st_size
                or not _unchanged(opened, os.fstat(incoming.fileno()))
                or not _unchanged(original, source.stat())
            ):
                raise OSError("The downloaded episode changed. Try saving it again.")

        check_cancelled()
        current = _existing(target)
        # A new or changed destination was never approved. Use the same
        # collision-safe numbered name as Cast chapter and clip exports.
        replace = (
            approved is not None
            and current is not None
            and bool(approved.st_ino)
            and stat.S_ISREG(current.st_mode)
            and _unchanged(approved, current)
            and not os.path.samestat(original, current)
        )
        return publish_audio(staged, target, replace=replace)
