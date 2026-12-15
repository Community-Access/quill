"""Read-only filter and hierarchy for the Inbox."""

from __future__ import annotations

from typing import TYPE_CHECKING

from quill.core.podcasts.inbox import effective_inbox_folder_id

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary

type EpisodePair = tuple[PodcastShow, PodcastEpisode]


def filter_pairs(pairs: Iterable[EpisodePair], term: str) -> Iterator[EpisodePair]:
    needle = term.strip().casefold()
    for show, episode in pairs:
        if not needle or needle in episode.title.casefold() or needle in show.title.casefold():
            yield show, episode


def plan(
    library: PodcastLibrary, pairs: Iterable[EpisodePair], *, matching_only: bool
) -> tuple[dict[str | None, list[EpisodePair]], dict[str | None, list[tuple[str, str]]]]:
    """Group episodes by actual Inbox folder and include matching ancestors."""
    folders = {folder.id: folder for folder in library.inbox_folders}
    parents: dict[str, str | None] = {}
    for folder_id, folder in folders.items():
        parent = folder.parent_folder_id
        seen = {folder_id}
        while parent in folders and parent not in seen:
            seen.add(parent)
            parent = folders[parent].parent_folder_id
        valid = parent not in seen and folder.parent_folder_id in folders
        parents[folder_id] = folder.parent_folder_id if valid else None

    episodes: dict[str | None, list[EpisodePair]] = {}
    shown: set[str] = set()
    for show, episode in pairs:
        current = effective_inbox_folder_id(library, show, episode)
        episodes.setdefault(current, []).append((show, episode))
        while current is not None and current not in shown:
            shown.add(current)
            current = parents.get(current)
    children: dict[str | None, list[tuple[str, str]]] = {}
    for folder in sorted(folders.values(), key=lambda row: (row.name.casefold(), row.id)):
        if not matching_only or folder.id in shown:
            children.setdefault(parents[folder.id], []).append((folder.id, folder.name))
    return episodes, children
