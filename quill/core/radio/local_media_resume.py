"""Small, optional playback checkpoints. Only explicit edits save the media library."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quill.core.radio.local_media import LocalMediaLibrary, Playlist

logger = logging.getLogger(__name__)

_Mark = tuple[int, bool, int]
# A backup or a second view can arrive before the background writer starts.
# Share only pending scalar values for that exact profile and file revision.
_lock = threading.Lock()
_outstanding: dict[tuple[Path, str, str], _Mark] = {}


def revision(path: Path) -> str:
    """The JSON store is replaced atomically on each explicit playlist edit."""
    try:
        info = path.stat()
    except OSError:
        return ""
    return f"{info.st_dev}:{info.st_ino}:{info.st_size}:{info.st_mtime_ns}"


class ResumeStore:
    """Bound to one saved library. A pending worker never owns live UI objects."""

    def __init__(self, path: Path, source_revision: str) -> None:
        self._library = path
        self._revision = source_revision
        self._db = path.with_name("radio-local-media-resume.sqlite3")
        self._pending: dict[str, _Mark] = {}
        self._initial: dict[str, _Mark] = {}
        self._active = False

    def bind(self, library: LocalMediaLibrary) -> None:
        self._initial = {p.id: (p.last_item_id, p.shuffle, 0) for p in library.playlists}
        library.resume = self

    def _marks(self) -> dict[str, _Mark]:
        with _lock:
            marks = {
                key: mark
                for (path, stamp, key), mark in _outstanding.items()
                if path == self._library and stamp == self._revision
            }
        try:
            if self._revision and self._db.is_file():
                uri = self._db.absolute().as_uri() + "?mode=ro"
                with closing(sqlite3.connect(uri, uri=True, timeout=0)) as db:
                    for key, item, shuffle, started in db.execute(
                        "SELECT playlist, item, shuffle, started FROM resume WHERE revision = ?",
                        (self._revision,),
                    ):
                        if not isinstance(item, int) or not isinstance(started, int):
                            continue
                        if key not in marks or started > marks[key][2]:
                            marks[key] = (item, bool(shuffle), started)
        except (OSError, sqlite3.Error):
            pass  # An unavailable cache leaves the JSON defaults.
        return marks

    def restore(self, library: LocalMediaLibrary) -> None:
        """Keep newer positions in another view without undoing explicit changes."""
        marks = self._marks()
        for playlist in library.playlists:
            mark = marks.get(playlist.id)
            if mark is None or playlist.find(mark[0]) is None:
                continue
            original = self._initial.get(playlist.id)
            if original is not None and original[2] >= mark[2]:
                continue  # this view already saw that playback and may have edited shuffle
            if original is None or playlist.last_item_id == original[0]:
                playlist.last_item_id = mark[0]
            if original is None or playlist.shuffle == original[1]:
                playlist.shuffle = mark[1]

    def _forget(self, batch: dict[str, _Mark]) -> None:
        for key, value in batch.items():
            identity = (self._library, self._revision, key)
            if _outstanding.get(identity) == value:
                del _outstanding[identity]

    def remember(self, tasks: Any, playlist: Playlist) -> None:
        if tasks is None or not self._revision:
            return
        with _lock:
            mark = (playlist.last_item_id, playlist.shuffle, time.time_ns())
            self._initial[playlist.id] = mark
            self._pending[playlist.id] = mark
            _outstanding[self._library, self._revision, playlist.id] = mark
            if self._active:
                return
            self._active = True
        try:
            task = tasks.submit("radio-local-media-resume", self._drain, safe_to_cancel=False)
        except RuntimeError:  # shutdown: never fall back to a synchronous write
            self._discard()
            return
        # TaskManager can still cancel a queued job before the worker starts.
        if task is not None:
            task.future.add_done_callback(
                lambda future: self._discard() if future.cancelled() else None
            )

    def _discard(self) -> None:
        with _lock:
            self._active = False
            self._forget(self._pending)
            self._pending.clear()

    def _drain(self, **_kwargs: object) -> None:
        while True:
            with _lock:
                if not self._pending:
                    self._active = False
                    return
                batch, self._pending = self._pending, {}
            try:
                self._write(batch)
            except (OSError, sqlite3.Error, ValueError, OverflowError) as error:
                logger.debug("Local Media resume unavailable (%s)", type(error).__name__)
            finally:
                with _lock:
                    self._forget(batch)

    def _write(self, batch: dict[str, _Mark]) -> None:
        if revision(self._library) != self._revision:
            return
        with closing(sqlite3.connect(self._db, timeout=0.5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            # Check after taking the write lock. An old player cannot displace
            # checkpoints from a later playlist edit, even if its worker ran last.
            if revision(self._library) != self._revision:
                return
            db.execute(
                "CREATE TABLE IF NOT EXISTS resume (playlist TEXT PRIMARY KEY, revision TEXT, "
                "item INTEGER, shuffle INTEGER, started INTEGER)"
            )
            db.execute("DELETE FROM resume WHERE revision <> ?", (self._revision,))
            db.executemany(
                "INSERT INTO resume VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT(playlist) DO UPDATE SET item=excluded.item, shuffle=excluded.shuffle, "
                "started=excluded.started WHERE excluded.started > resume.started",
                ((key, self._revision, *value) for key, value in batch.items()),
            )


def portable_bytes(path: Path) -> bytes:
    """Carry the latest position in the normal JSON, leaving the source untouched."""
    from quill.core.radio.local_media import SCHEMA_VERSION

    stamp = revision(path)
    payload = path.read_bytes()
    if not stamp or stamp != revision(path):
        return payload
    marks = ResumeStore(path, stamp)._marks()
    if not marks:
        return payload
    try:
        raw = json.loads(payload)
    except ValueError:
        return payload
    if not isinstance(raw, dict) or raw.get("schema_version") != SCHEMA_VERSION:
        return payload
    playlists = raw.get("playlists")
    if not isinstance(playlists, list):
        return payload
    changed = False
    for playlist in playlists:
        if not isinstance(playlist, dict):
            continue
        mark = marks.get(str(playlist.get("id")))
        items = playlist.get("items")
        if mark is None or not isinstance(items, list):
            continue
        if any(isinstance(item, dict) and item.get("id") == mark[0] for item in items):
            playlist["last_item_id"] = mark[0]
            if mark[1]:
                playlist["shuffle"] = True
            else:
                playlist.pop("shuffle", None)
            changed = True
    if not changed:
        return payload
    return json.dumps(raw, indent=2).encode("utf-8")
