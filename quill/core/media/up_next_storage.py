"""Read an Up Next file safely and preserve damaged bytes before a new save."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core import storage
from quill.core.error_codes import CodedError
from quill.core.media.up_next_entry import UpNextEntry


class QueueNotSaved(CodedError, OSError):
    """A failed read must never turn into permission to replace a queue."""

    code = "QUILL-MEDIA-QUEUE-UNAVAILABLE"


def queue_rows(path: Path) -> list[Any] | None:
    """None is a missing file. A malformed, locked or future file is different."""
    missing = object()
    try:
        raw = storage.read_json_strict(path, missing)
    except RecursionError as error:
        raise storage.StoreUnreadableError("Up Next is too deeply nested.", damaged=True) from error
    if raw is missing:
        return None
    if isinstance(raw, dict) and raw.get("version", 1) != 1:
        raise storage.StoreUnreadableError("Up Next uses an unknown version.")
    rows = raw.get("entries") if isinstance(raw, dict) else None
    if not isinstance(rows, list):
        raise storage.StoreUnreadableError("Up Next has no list of entries.", damaged=True)
    return rows


def preserve_before_save(path: Path, *, failed_at_launch: bool) -> Path | None:
    """Recheck inside guarded_write so every Activity retry gets the same protection."""
    try:
        rows = queue_rows(path)
    except storage.StoreUnreadableError as error:
        if not error.damaged:
            raise QueueNotSaved(
                "Up Next could not read its saved list. The file is untouched. "
                "Use Save Up Next as Playlist to keep this session."
            ) from error
    else:
        if rows is None:
            return None
        if not any(UpNextEntry.from_dict(entry) is None for entry in rows):
            if failed_at_launch:
                # A temporary lock may have lifted after Player started with an
                # empty list. This valid original never made it into the model.
                raise QueueNotSaved(
                    "The saved queue is readable again. Save Up Next as Playlist, "
                    "then restart Player to reopen the original queue."
                )
            return None

    # Invalid JSON, wrong shape or only partially readable. Preserve exactly
    # the original bytes, including rows the current reader had to skip.
    backup = storage.quarantine_damaged(path)
    if backup is None:
        raise QueueNotSaved(
            "Up Next could not keep a recovery copy. The original is untouched. "
            "Use Save Up Next as Playlist or retry in Activity."
        )
    return backup
