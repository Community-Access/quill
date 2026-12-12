"""Coordinate full Cast snapshots and Radio's one-field Preferences edits."""

from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.persistence_outcome import guarded_write
from quill.core.storage import write_json_atomic

_INTERVAL = "check_interval_minutes"


class PodcastLibraryReadError(CodedError):
    code = "QUILL-PODCASTS-LIBRARY-READ"


@contextmanager
def _exclusive(path: Path) -> Iterator[None]:
    # Lock a stable sibling, since atomic replacement changes the file itself.
    # Close releases the lock even on a crash. Never unlink a waiter's handle.
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a+b") as handle:
        handle.seek(0)
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def _current(path: Path) -> dict[str, object]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError as error:
        raise PodcastLibraryReadError("The podcast library could not be read.") from error
    if not isinstance(raw, dict) or not isinstance(raw.get("settings", {}), dict):
        raise PodcastLibraryReadError("The podcast library could not be read.")
    return raw


def _stamp(data: dict[str, object]) -> bytes:
    # Only the schedule can be safely reconciled independently of the rest.
    other = data.copy()
    settings = other.pop("settings", None)
    if isinstance(settings, dict):
        values = settings.copy()
        values.pop(_INTERVAL, None)
        if values:
            other["settings"] = values
    encoded = json.dumps(other, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).digest()


@dataclass
class LibraryRevision:
    """Shared by the detached saves of one open library, never serialized."""

    stamp: bytes | None = None
    local_interval: int = 0
    unreadable: bool = False

    def __deepcopy__(self, memo: dict[int, object]) -> LibraryRevision:
        return self

    def remember(self, raw: dict[str, object], minutes: int) -> None:
        self.stamp = _stamp(raw)
        self.local_interval = minutes

    def save(self, path: Path, data: dict[str, object]) -> None:
        if self.unreadable:
            raise PodcastLibraryReadError(
                "The podcast library could not be read. Reopen it before saving."
            )
        with _exclusive(path):
            current = _current(path)
            if self.stamp is not None and self.stamp != _stamp(current):
                raise PodcastLibraryReadError(
                    "Another window changed the podcast library. Reopen it before saving."
                )
            settings = data.get("settings")
            disk = current.get("settings")
            updated = data
            local = self.local_interval
            if isinstance(settings, dict):
                minutes = settings.get(_INTERVAL)
                if isinstance(minutes, int):
                    local = minutes
                if (
                    self.stamp is not None
                    and local == self.local_interval
                    and isinstance(disk, dict)
                    and _INTERVAL in disk
                ):
                    updated = {**data, "settings": {**settings, _INTERVAL: disk[_INTERVAL]}}
            stamp = _stamp(updated)
            write_json_atomic(path, updated)
            self.stamp = stamp
            self.local_interval = local


def save_interval(path: Path, minutes: int) -> None:
    """Change just the schedule, preserving even records from newer versions."""

    def write() -> None:
        with _exclusive(path):
            data = _current(path)
            settings = data.setdefault("settings", {})
            if isinstance(settings, dict):
                settings[_INTERVAL] = minutes
                write_json_atomic(path, data)

    guarded_write("your podcast check interval", path, write)


class OpenLibrary:
    """Process-local state shared by copies, outside the persisted dataclass schema."""

    __slots__ = ("_revision",)
    _revision: LibraryRevision

    def __post_init__(self) -> None:
        self._revision = LibraryRevision()
