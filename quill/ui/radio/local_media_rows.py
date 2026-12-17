"""What a Local Media row says, column by column.

The fill site for the ``radio.local_media`` surface in Radio's column catalogue
(View > Choose Columns...). Every cell is produced by column id rather than by
position, so a listener who hides Album or moves Length first still hears the
right words in each place -- the same seam ``recordings_row_view`` follows.

The title cell carries the row's state, after the title: **playing**,
**paused** or **missing**. A screen reader reads a report row cell by cell, so
the word is heard the moment the cursor reaches the row, and changing it never
moves the cursor -- which is the whole reason the state rides in the text
rather than in a selection or a focus change.
"""

from __future__ import annotations

import weakref
from datetime import datetime
from threading import Event
from typing import Any

from quill.core.radio.local_media import MediaItem, Playlist, clock_length, summary

__all__ = ["FilePresence", "update_titles", "PAUSED", "PLAYING", "SURFACE", "cells", "title_cell"]

#: This list's id in Radio's column catalogue.
SURFACE = "radio.local_media"

PLAYING = "playing"
PAUSED = "paused"


def title_cell(item: MediaItem, state: str = "", *, exists: bool | None = None) -> str:
    """Use only known state. A pending file check must not label an item missing."""
    words = [item.display_title]
    if state:
        words.append(state)
    if exists is False:
        words.append("missing")
    return ", ".join(words)


def cells(item: MediaItem, state: str = "", *, exists: bool | None = None) -> dict[str, str]:
    """Every cell *item* could show, keyed by column id."""
    added = ""
    if item.added_at > 0:
        try:
            added = datetime.fromtimestamp(item.added_at).strftime("%Y-%m-%d %H:%M")
        except (OverflowError, OSError, ValueError):
            added = ""  # a corrupt timestamp must not stop the whole window refreshing
    return {
        "title": title_cell(item, state, exists=exists),
        "artist": item.artist,
        "album": item.album,
        "length": clock_length(item.duration_seconds),
        "file": item.file_name,
        "folder": item.folder,
        "added": added,
    }


class FilePresence:
    """One selected playlist per window, with at most one current file check."""

    def __init__(self) -> None:
        self.missing: set[str] = set()
        self._playlist: Playlist | None = None
        self._pending: tuple[str, ...] = ()
        self._stop: Event | None = None

    def cancel(self) -> None:
        if self._stop is not None:
            self._stop.set()
        self._stop = None
        self._pending = ()

    def select(self, playlist: Playlist | None) -> None:
        if self._playlist is not playlist:
            self.cancel()
            self.missing.clear()
            self._playlist = playlist

    def label(self, playlist: Playlist) -> str:
        count = self.count(playlist) if playlist is self._playlist else 0
        return f"{playlist.name}, {summary(playlist, missing_count=count)}"

    def count(self, playlist: Playlist) -> int:
        return sum(item.path in self.missing for item in playlist.items) if self.missing else 0

    def check(self, window: Any, playlist: Playlist | None) -> None:
        """Probe immutable paths off the UI thread, coalescing identical requests."""
        manager = getattr(window._host, "_task_manager", None)
        if playlist is None or not playlist.items or manager is None:
            self.cancel()
            return
        paths = tuple(item.path for item in playlist.items)
        if paths == self._pending:
            return
        self.cancel()
        self._pending = paths
        self._stop = stop = Event()
        owner = weakref.ref(window)

        def work(**_kwargs: Any) -> set[str]:
            missing: set[str] = set()
            for path in dict.fromkeys(paths):
                if stop.is_set():
                    break
                if not MediaItem(id=0, path=path).exists():
                    missing.add(path)
            return missing

        def done(_op: str, result: object) -> None:
            if self._stop is not stop:
                return
            self.cancel()
            target = owner()
            if (
                target is None
                or not isinstance(result, set)
                or not target._win
                or target._playlist() is not playlist
                or paths != tuple(item.path for item in playlist.items)
            ):
                return
            changed = self.missing ^ result
            self.missing = result
            if changed:
                update_titles(target, playlist, changed)
                target._playlists.SetString(target._playlists.GetSelection(), self.label(playlist))
                target._update_status(playlist)

        try:
            manager.submit("radio-local-media-presence", work, on_success=done, on_failure=done)
        except RuntimeError:  # the application task manager is shutting down
            self.cancel()


def update_titles(window: Any, playlist: Playlist, changed: set[str] | None = None) -> None:
    """Only repaint newly missing/restored files or an old/new playback marker."""
    from quill.ui.media.list_columns_view import set_row

    marker = window._current_marker()
    affected = {item_id for key, item_id, _ in (marker, window._marker) if key == playlist.id}
    for row, item in enumerate(playlist.items):
        if item.id not in affected and (not changed or item.path not in changed):
            continue
        if row >= len(window._item_ids) or window._item_ids[row] != item.id:
            continue
        state = marker[2] if marker[:2] == (playlist.id, item.id) else ""
        title = title_cell(item, state, exists=item.path not in window._presence.missing)
        text = window._row_text[row]
        if text["title"] != title:
            text["title"] = title
            set_row(window._items, row, window._columns, text)
    window._marker = marker
