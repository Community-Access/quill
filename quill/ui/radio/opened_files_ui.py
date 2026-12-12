"""Playing what File Explorer hands Quill Radio, in the running window.

The decisions -- what a command line names, which files belong together, what
the Opened files list holds -- are in :mod:`quill.core.radio.opened_files`.
This module only acts on them: it looks at the disk off the UI thread (an
external drive can take a moment to answer), puts the files in Local Media's
Opened files list, starts the first, and says what is playing **once**.

Two ways in, one path:

* :func:`open_launch_files` -- the files this copy of Quill Radio was started
  with, after its window is up.
* :func:`drain_requests` -- the radio IPC queue, polled by the running window:
  a second launch's files (Open with, a double-click, Play with Quill Radio),
  or a bare second launch asking the window to come forward.

Files opened while Quill Radio is already running do not pull its window in
front of File Explorer: somebody picking songs from a drive wants to keep
picking, and the speech tells them it worked.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.radio import opened_files
from quill.core.radio.local_media import Playlist, path_key
from quill.core.radio.local_media_files import PlaylistEntry
from quill.core.radio.opened_files import Expanded
from quill.ui.radio import local_media_ui as ui

__all__ = ["drain_requests", "open_launch_files", "open_paths"]

#: Where the batch clock lives on the app frame.
_BATCH_ATTR = "_opened_files_batch"


def _batch(app: Any) -> opened_files.OpenBatch:
    batch = getattr(app, _BATCH_ATTR, None)
    if not isinstance(batch, opened_files.OpenBatch):
        batch = opened_files.OpenBatch()
        try:
            setattr(app, _BATCH_ATTR, batch)
        except AttributeError:
            pass
    return batch


def drain_requests(app: Any, slot: str, *, drain: Any = None) -> None:
    """Act on everything a second launch queued since the last look."""
    if drain is None:
        from quill.core.ipc import drain_open_requests

        drain = drain_open_requests
    requests = drain(slot=slot)
    if not requests:
        return
    # Quill Cast asking Radio to play Lineup rows it cannot (stations, video):
    # taken out first, so the request file is never mistaken for media to play.
    from quill.core.lineups.handoff import ACTION as LINEUP_PLAY

    lineup_requests = [
        r for r in requests if r is not None and getattr(r, "action", "") == LINEUP_PLAY
    ]
    if lineup_requests:
        from quill.ui.radio.lineups_commands import play_handoff

        for request in lineup_requests:
            play_handoff(app, request.path)
        requests = [r for r in requests if r not in lineup_requests]
        if not requests:
            return
    show, play, add = opened_files.split_requests(requests)
    if play:
        open_paths(app, play)
    if add:
        open_paths(app, add, enqueue=True)
    if show and not (play or add):
        app._foreground_window()


def open_launch_files(app: Any, request: opened_files.LaunchRequest) -> None:
    """The files Quill Radio was started with, once its window is up."""
    if request.paths:
        open_paths(app, list(request.paths), enqueue=request.enqueue)


@dataclass
class _Prepared:
    expanded: Expanded
    imports: list[tuple[str, list[PlaylistEntry]]]
    available: frozenset[str]


def _prepare(paths: list[str]) -> _Prepared:
    """Read playlist metadata and probe local paths before handing off to wx."""
    from quill.core.radio.local_media_files import read_playlist_file

    expanded = opened_files.expand(paths)
    imports = []
    candidates = set(expanded.media)
    for path in expanded.playlists:
        source = Path(path)
        try:
            entries, _skipped = read_playlist_file(source)
        except (OSError, ValueError):
            continue
        if entries:
            imports.append((source.stem, entries))
            # Keep missing entries in the library for Locate, but skip them
            # when choosing what to start, even in a shuffled playlist.
            candidates.update(entry.path for entry in entries)
    available = set()
    for candidate in candidates:
        try:
            if Path(candidate).is_file():
                available.add(path_key(candidate))
        except (OSError, ValueError):
            continue
    return _Prepared(expanded, imports, frozenset(available))


def open_paths(app: Any, paths: list[str], *, enqueue: bool = False) -> None:
    """Look at *paths* off the UI thread, then play or add what is there."""
    from quill.ui.surface_lifetime import window_is_going

    arrived = time.monotonic()
    frame = getattr(app, "frame", None)
    requested = list(paths)

    def _work(**_kwargs: Any) -> _Prepared:
        return _prepare(requested)

    def _ok(result: object) -> None:
        if frame is not None and (
            window_is_going(frame) or getattr(app, "frame", None) is not frame
        ):
            return
        if isinstance(result, _Prepared):
            place(app, result, enqueue=enqueue, now=arrived)

    ui._submit(app, "radio-opened-files", _work, _ok)


def _import(app: Any, name: str, entries: list[PlaylistEntry]) -> Playlist:
    """Apply parsed entries to the current library, reusing previous imports."""
    lib = ui.library(app)
    existing = opened_files.find_imported(lib, name, [entry.path for entry in entries])
    if existing is not None:
        return existing
    playlist = lib.add_playlist(name)
    for entry in entries:
        playlist.items.append(
            playlist.make_item(
                entry.path, title=entry.title, duration_seconds=entry.duration_seconds
            )
        )
    return playlist


def place(app: Any, prepared: _Prepared, *, enqueue: bool = False, now: float = 0.0) -> None:
    """Put what was found where it belongs, start it, and say so once."""
    from quill.ui.radio import local_media_playback as playback

    lib = ui.library(app)
    expanded = prepared.expanded
    problems = opened_files.problem_sentence(expanded)
    imported = [_import(app, name, entries) for name, entries in prepared.imports]
    if len(imported) < len(expanded.playlists):
        problems = _join(problems, "A playlist file named no music or video on this computer.")
    if not expanded.media:
        if not imported:
            ui.announce(app, problems or "There was nothing there Quill Radio can play.")
            return
        ui.commit(app, browse_select=f"localplaylist:{imported[0].id}")
        if playback.play_playlist(app, imported[0].id, available=prepared.available) and problems:
            ui.announce(app, problems)
        return
    for playlist in imported:
        problems = _join(problems, f"{playlist.name} is in Local Media too.")
    if enqueue:
        playlist, ids = opened_files.append_opened(lib, expanded.media)
        _save(app, playlist)
        if not ids:
            ui.announce(app, f"Those files are already in {playlist.name}.")
            return
        if _something_playing(app):
            where = (
                "to the end of the list playing now"
                if _opened_is_playing(app)
                else f"to {playlist.name} in Local Media. They play when you play that list"
            )
            # announce-punctuation: exempt -- each part is a whole sentence
            ui.announce(app, f"Added {_count(len(ids))} {where}.{_tail(problems)}")
            ui.read_tags_later(app, playlist.id, ids)
            return
    else:
        batch = _batch(app)
        joins = batch.joins(now)
        batch.touch(now)
        if joins:
            playlist, ids = opened_files.append_opened(lib, expanded.media)
            _save(app, playlist)
            if _something_playing(app):
                # The rest of one selection: already said, so only trouble is news.
                if problems:
                    ui.announce(app, problems)
                ui.read_tags_later(app, playlist.id, ids)
                return
        else:
            playlist, ids = opened_files.replace_opened(lib, expanded.media)
            _save(app, playlist)
    _start(app, playlist, ids, problems, prepared.available)


def _save(app: Any, playlist: Any) -> None:
    from quill.ui.radio import local_media_playback as playback

    ui.commit(app, browse_select=f"localplaylist:{playlist.id}")
    playback.sync(app, playlist.id)


def _join(first: str, second: str) -> str:
    return f"{first} {second}" if first else second


def _tail(problems: str) -> str:
    return f" {problems}" if problems else ""


def _start(
    app: Any, playlist: Any, ids: list[int], problems: str, available: frozenset[str]
) -> None:
    """Play the first of *ids* that is there, and say what is playing, once."""
    from quill.ui.radio import local_media_playback as playback

    wanted = set(ids)
    first = next(
        (item for item in playlist.items if item.id in wanted and path_key(item.path) in available),
        None,
    )
    if first is None or not playback.play_item(
        app, playlist.id, first.id, quiet=True, available=available
    ):
        ui.announce(app, problems or "None of those files could be played.")
        return
    lead = f"Playing {first.spoken()}"
    if len(ids) > 1:
        lead += f", the first of {len(ids)} in {playlist.name}"
    # announce-punctuation: exempt -- each part is a whole sentence
    ui.announce(app, f"{lead}.{_tail(problems)}")
    ui.read_tags_later(app, playlist.id, ids)


def _count(number: int) -> str:
    return f"{number} file{'' if number == 1 else 's'}"


def _something_playing(app: Any) -> bool:
    from quill.ui.radio import local_media_playback as playback

    controller = playback.controller_of(app)
    return controller is not None and playback.is_live(controller)


def _opened_is_playing(app: Any) -> bool:
    """Whether what plays now is an item of the Opened files list."""
    from quill.ui.radio import local_media_playback as playback

    playlist, _item = playback.current(app)
    return playlist is not None and playlist.temporary
