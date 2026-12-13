"""Serialize edits to shared app settings. Missing files alone start empty."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from quill.core.file_lock import guarded_write
from quill.core.storage import StoreUnreadableError, read_json_strict


def section(record: dict[str, Any], key: str) -> dict[str, Any]:
    value = record.setdefault(key, {})
    if not isinstance(value, dict):
        raise StoreUnreadableError("The shared settings have an unexpected format.")
    return value


@contextmanager
def edit_record(path: Path, *, recover_sounds_for: str = "") -> Iterator[dict[str, Any]]:
    """Keep the lock through the caller's atomic write, including first setup."""
    with guarded_write(path, require_lock=True, timeout_s=0.2, stale_after_s=60):
        try:
            raw = read_json_strict(path, {})
        except StoreUnreadableError as exc:
            if not recover_sounds_for or not exc.damaged:
                raise
            # App Sounds historically resets malformed JSON on the next save.
            # A cached recovery copy may be older than the current damage.
            from quill.core.settings_recovery import keep_damaged

            copy = keep_damaged(path, app=recover_sounds_for, what="sound settings")
            if copy is None or copy.read_bytes() != path.read_bytes():
                raise
            raw = {}
        if not isinstance(raw, dict):
            raise StoreUnreadableError("The shared settings have an unexpected format.")
        yield raw
