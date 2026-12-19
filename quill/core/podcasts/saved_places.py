"""Cast's library-local shortcuts, episode favorites and hand-picked collections.

Only stable library references are stored. Opening one never follows a feed,
creates an audio file or copies an episode's playback or download state.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from quill.core.podcasts import arrangements, folder_membership

if TYPE_CHECKING:
    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary

SHORTCUTS = "cast_saved_places"
FAVORITES = "cast_favorite_episodes"
PREFIX = "personal-"
FILTERS = ("unplayed", "in_progress", "played", "downloaded", "not_downloaded", "all")
FILTER_SOURCES = ("new_episodes", "inbox", "downloads", "personal_audio", "continue_listening")
KINDS = ("show", "folder", "playlist", "search", "collection", "filter")


@dataclass(frozen=True, slots=True)
class Target:
    key: str
    kind: str
    ref: str
    label: str
    members: tuple[str, ...] = ()
    visible: bool = True
    mode: str = "all"

    @property
    def area(self) -> str:
        if self.kind == "filter":
            return self.ref if self.ref in ("inbox", "downloads", "personal_audio") else ""
        return {"folder": "folders", "playlist": "playlists", "search": "find"}.get(self.kind, "")


def _records(library: PodcastLibrary) -> dict[str, Any]:
    raw = getattr(library, "extra_settings", {}).get(SHORTCUTS)
    return raw if isinstance(raw, dict) else {}


def _strings(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(dict.fromkeys(row for row in raw if isinstance(row, str) and row))


def get(library: PodcastLibrary, key: str) -> Target | None:
    if not key.startswith(PREFIX):
        return None
    record = _records(library).get(key)
    if not isinstance(record, dict):
        return None
    kind, ref, label = record.get("kind"), record.get("ref"), record.get("label")
    if (
        kind not in KINDS
        or not isinstance(label, str)
        or not label.strip()
        or not isinstance(ref, str)
        or not ref
    ):
        return None
    mode = record.get("mode", "all")
    if kind == "filter" and (mode not in FILTERS or ref not in FILTER_SOURCES):
        return None
    return Target(
        key,
        kind,
        ref,
        label,
        _strings(record.get("members")),
        record.get("visible", True) is True,
        mode,
    )


def _sequence(record: object) -> int:
    if isinstance(record, dict):
        index = record.get("created")
        if isinstance(index, int) and index >= 0:
            return index
    return 0


def targets(library: PodcastLibrary) -> list[Target]:
    # Persistence sorts JSON keys. The chooser and Reset keep creation order.
    records = _records(library)
    valid = [
        target
        for key in records
        if isinstance(key, str) and (target := get(library, key)) is not None
    ]
    return sorted(valid, key=lambda item: _sequence(records[item.key]))


def _store(library: PodcastLibrary, target: Target) -> None:
    records = dict(_records(library))
    old = records.get(target.key)
    updated = dict(old) if isinstance(old, dict) else {}
    if "created" not in updated:
        updated["created"] = max((_sequence(entry) for entry in records.values()), default=0) + 1
    updated.update(
        kind=target.kind,
        ref=target.ref,
        label=target.label,
        visible=target.visible,
        mode=target.mode,
    )
    if target.kind == "collection":
        updated["members"] = list(target.members)
    records[target.key] = updated
    library.extra_settings[SHORTCUTS] = records


def new_collection(library: PodcastLibrary, label: str, member: str) -> Target:
    name = label.strip()
    if not name:
        raise ValueError("Give the collection a name.")
    if any(
        item.kind == "collection" and item.label.casefold() == name.casefold()
        for item in targets(library)
    ):
        raise ValueError("That collection already exists. Choose it from the list.")
    member_title(library, member)
    key = PREFIX + uuid4().hex
    target = Target(key, "collection", key, name, (member,), False)
    _store(library, target)
    return target


def member_title(library: PodcastLibrary, key: str) -> str:
    kind, _, ident = key.partition(":")
    show_id, _, guid = ident.partition("\x00")
    show = library.find_show(show_id)
    if show and kind == "episode":
        episode = show.find_episode(guid)
        if episode and not episode.hidden:
            return str(episode.title)
    if show and kind == "show":
        return str(show.title)
    raise ValueError("Choose an available podcast or episode.")


def update_collection(library: PodcastLibrary, key: str, member: str, *, add: bool) -> Target:
    from dataclasses import replace

    target = get(library, key)
    if not target or target.kind != "collection":
        raise ValueError("That collection is no longer available.")
    member_title(library, member)
    if add and member in target.members:
        raise ValueError(f"Already in {target.label}.")
    if not add and member not in target.members:
        raise ValueError("That row is no longer in the collection.")
    members = (*target.members, member) if add else tuple(m for m in target.members if m != member)
    target = replace(target, members=members)
    _store(library, target)
    return target


def pin(
    library: PodcastLibrary, kind: str, ref: str, name: str = "", *, mode: str = "all"
) -> Target:
    """A second pin reveals a hidden shortcut instead of duplicating it."""
    from dataclasses import replace

    from quill.core.podcasts import places

    if kind == "collection":
        item = get(library, ref)
        if not item or item.kind != "collection":
            raise ValueError("The collection is no longer available.")
        name = item.label
    elif kind == "show":
        show = library.find_show(ref)
        if show is None:
            raise ValueError("The podcast is no longer in this library.")
        name = show.title
    elif kind in ("folder", "playlist"):
        source = library.find_folder(ref) if kind == "folder" else library.find_playlist(ref)
        if source is None:
            raise ValueError("The source is no longer in this library.")
        name = source.name
    elif kind == "search":
        ref = ref.strip()
    elif kind != "filter" or ref not in FILTER_SOURCES or mode not in FILTERS:
        raise ValueError("Choose a podcast, folder, playlist or collection, or use Find.")
    if not ref or not name.strip():
        raise ValueError("Give this place a name and choose a source.")
    existing = next(
        (d for d in targets(library) if (d.kind, d.ref, d.mode) == (kind, ref, mode)), None
    )
    layout = places.layout_for(library)
    if existing and existing.visible and existing.key not in layout.hidden:
        raise ValueError(f"{places.label(library, existing.key)} is already in Places.")
    target = (
        replace(existing, visible=True)
        if existing
        else Target(PREFIX + uuid4().hex, kind, ref, name.strip(), mode=mode)
    )
    _store(library, target)
    layout = places.show(places.layout_for(library), target.key)
    library.settings.places_layout = places.encode(layout)
    return target


def favorite_episodes(library: PodcastLibrary) -> tuple[str, ...]:
    return _strings(getattr(library, "extra_settings", {}).get(FAVORITES))


def toggle_favorite(library: PodcastLibrary, key: str) -> bool:
    member_title(library, key)
    kind, _, ident = key.partition(":")
    if kind == "show":
        show = library.find_show(ident)
        if show is None:
            raise ValueError("That podcast is no longer available.")
        show.is_favorite = not show.is_favorite
        return show.is_favorite
    rows = list(favorite_episodes(library))
    adding = key not in rows
    if adding:
        rows.append(key)
    else:
        rows.remove(key)
    if rows:
        library.extra_settings[FAVORITES] = rows
    else:
        library.extra_settings.pop(FAVORITES, None)
    return adding


def favorite_count(library: PodcastLibrary) -> int:
    return (
        sum(1 for show in library.shows if show.is_favorite)
        + sum(1 for entry in targets(library) if entry.kind == "collection")
        + len(referenced_episodes(library, favorite_episodes(library)))
    )


def folder_shows(library: PodcastLibrary, folder_id: str) -> list[PodcastShow]:
    if not any(f.id == folder_id for f in library.folders):
        return []
    children: dict[str, list[str]] = {}
    for f in library.folders:
        children.setdefault(f.parent_folder_id or "", []).append(f.id)
    stack = [folder_id]
    wanted = set()
    while stack:
        current = stack.pop()
        if current not in wanted:
            wanted.add(current)
            stack.extend(children.get(current, ()))
    return [
        show
        for show in library.shows
        if wanted.intersection(folder_membership.placements(library, show))
    ]


def references(library: PodcastLibrary, place_id: str) -> tuple[str, ...]:
    """Mix shows and episodes, preserving an independent order for each collection."""
    target = get(library, place_id)
    if target and target.kind == "folder":
        rows = tuple("show:" + s.id for s in folder_shows(library, target.ref))
    elif target and target.kind == "collection":
        rows = target.members
    elif place_id == "favorites":
        rows = tuple(
            ["show:" + s.id for s in library.shows if s.is_favorite]
            + list(favorite_episodes(library))
            + ["collection:" + item.key for item in targets(library) if item.kind == "collection"]
        )
    else:
        return ()
    return arrangements.state(library, place_id).project(rows)


def referenced_episodes(
    library: PodcastLibrary, refs: Iterable[str]
) -> list[tuple[PodcastShow, PodcastEpisode]]:
    """One pass per requested podcast. Large libraries use the worker snapshot."""
    needed: dict[str, set[str]] = {}
    for key in refs:
        if not key.startswith("episode:"):
            continue
        show, _, guid = key[8:].partition("\x00")
        needed.setdefault(show, set()).add(guid)
    return [
        (show, ep)
        for show in library.shows
        if show.id in needed
        for ep in show.episodes
        if ep.guid in needed[show.id] and not ep.hidden
    ]


def source_pairs(
    library: PodcastLibrary, source: str
) -> Iterable[tuple[PodcastShow, PodcastEpisode]]:
    from quill.core.podcasts.virtual_views import iter_virtual_view_pairs

    if source == "downloads":
        return (
            (show, e)
            for show in library.shows
            for e in show.episodes
            if e.downloaded_path and not e.hidden
        )
    if source == "personal_audio":
        return (
            (show, e)
            for show in library.shows
            if show.is_local
            for e in show.episodes
            if not e.hidden
        )
    return iter_virtual_view_pairs(library, source)


def filtered_pairs(
    library: PodcastLibrary, target: Target
) -> Iterable[tuple[PodcastShow, PodcastEpisode]]:
    from quill.core.podcasts.filtering import filter_episodes
    from quill.core.podcasts.finish_window import window_for

    for show, episode in source_pairs(library, target.ref):
        if not episode.hidden and (
            target.mode == "all"
            or filter_episodes([episode], target.mode, window_seconds=window_for(library, show))
        ):
            yield show, episode


def count(library: PodcastLibrary, key: str) -> int:
    """Use live identities. A stale shortcut never starts a network search."""
    target = get(library, key)
    if target is None:
        return 0
    if target.kind == "filter":
        return sum(1 for _ in filtered_pairs(library, target))
    if target.kind == "folder":
        return len(folder_shows(library, target.ref))
    if target.kind == "collection":
        ids = {s.id for s in library.shows}
        return sum(1 for k in target.members if k.startswith("show:") and k[5:] in ids) + len(
            referenced_episodes(library, target.members)
        )
    if target.kind == "show":
        show = library.find_show(target.ref)
        return sum(1 for e in show.episodes if not e.hidden) if show else 0
    if target.kind == "playlist":
        from quill.core.podcasts.playlists import resolve_playlist

        playlist = library.find_playlist(target.ref)
        return len(resolve_playlist(library, playlist)) if playlist else 0
    # Find owns its count. Never launch a second query to label a shortcut.
    return 0
