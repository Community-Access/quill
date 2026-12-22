"""Cast-only archive and hidden state. Projection never edits library contents."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from copy import copy
from typing import Any

ARCHIVED = "cast_archived_shows"
HIDDEN = "cast_hidden_in_places"
SHOW_HIDDEN = "cast_show_hidden_places"


def _keys(raw: object) -> set[str]:
    return {key for key in raw if isinstance(key, str) and key} if isinstance(raw, list) else set()


def _write(extra: dict[str, Any], key: str, values: set[str]) -> None:
    if values:
        extra[key] = sorted(values)
    else:
        extra.pop(key, None)


def archived(library: Any) -> set[str]:
    return _keys(library.extra_settings.get(ARCHIVED))


def set_archived(library: Any, show_id: str, value: bool) -> None:
    if not any(show.id == show_id for show in library.shows):
        raise ValueError("That podcast is no longer followed.")
    values = archived(library)
    (values.add if value else values.discard)(show_id)
    _write(library.extra_settings, ARCHIVED, values)


def hidden(library: Any, scope: str) -> set[str]:
    values = library.extra_settings.get(HIDDEN)
    return _keys(values.get(scope)) if isinstance(values, dict) else set()


def set_hidden(library: Any, scope: str, key: str, value: bool) -> None:
    if not scope or not key:
        raise ValueError("Choose a row in a place first.")
    raw = library.extra_settings.get(HIDDEN)
    values = dict(raw) if isinstance(raw, dict) else {}
    keys = hidden(library, scope)
    (keys.add if value else keys.discard)(key)
    _write(values, scope, keys)
    if values:
        library.extra_settings[HIDDEN] = values
    else:
        library.extra_settings.pop(HIDDEN, None)


def showing_hidden(library: Any, scope: str) -> bool:
    return scope in _keys(library.extra_settings.get(SHOW_HIDDEN))


def toggle_show_hidden(library: Any, scope: str) -> bool:
    if not scope:
        raise ValueError("Choose a place first.")
    values = _keys(library.extra_settings.get(SHOW_HIDDEN))
    state = scope not in values
    (values.add if state else values.discard)(scope)
    _write(library.extra_settings, SHOW_HIDDEN, values)
    return state


def _blocked(library: Any, scope: str) -> tuple[set[str], set[str]]:
    rows = set() if showing_hidden(library, scope) else hidden(library, scope)
    return archived(library) | {v[5:] for v in rows if v.startswith("show:")}, rows


def pairs(library: Any, scope: str, rows: Iterable[tuple[Any, Any]]) -> Iterator[tuple[Any, Any]]:
    from quill.core.podcasts.arrangements import episode_key
    from quill.core.podcasts.inbox import effective_inbox_folder_id

    blocked, hidden_rows = _blocked(library, scope)
    folders = {f.id: f for f in library.inbox_folders} if scope == "inbox" else {}
    library_folders = {f.id: f for f in library.folders} if scope == "inbox" else {}

    def in_folder(folder_id: str | None, known: dict[str, Any], prefix: str) -> bool:
        seen = set()
        while folder_id and folder_id not in seen:
            if prefix + folder_id in hidden_rows:
                return True
            seen.add(folder_id)
            folder = known.get(folder_id)
            folder_id = folder.parent_folder_id if folder else None
        return False

    for show, episode in rows:
        if show.id in blocked or episode_key(show.id, episode.guid) in hidden_rows:
            continue
        if (
            scope == "inbox"
            and hidden_rows
            and (
                in_folder(
                    effective_inbox_folder_id(library, show, episode),
                    folders,
                    "inbox_browse_folder:",
                )
                or in_folder(show.folder_id, library_folders, "inbox_folder:")
            )
        ):
            continue
        yield show, episode


def projection(library: Any, scope: str = "") -> Any:
    """A detached view filter, not a library that may be written back."""
    blocked, _rows = _blocked(library, scope)
    if not blocked:
        return library
    view = copy(library)
    view.shows = [show for show in library.shows if show.id not in blocked]
    view.browse_shows = {k: show for k, show in library.browse_shows.items() if k not in blocked}
    view.queue = [item for item in library.queue if item.show_id not in blocked]
    return view
