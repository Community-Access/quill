"""Copy primary podcast paths into the independent Inbox without moving them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from quill.core.podcasts import inbox

if TYPE_CHECKING:
    from collections.abc import Iterable

    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary


def file_arrivals(
    library: PodcastLibrary, show: PodcastShow, episodes: Iterable[PodcastEpisode]
) -> None:
    """File new routes separately from manual marks (which affect retention)."""
    if not show.folder_id or not inbox.in_inbox(library, show):
        return
    remembered = show.inbox_default_folder_id
    if remembered and inbox.find_inbox_folder(library, remembered) is not None:
        return
    arrivals = [
        episode
        for episode in episodes
        if episode.unheard
        and not episode.inbox_copied_folder_id
        and inbox.inbox_key(show.id, episode.guid) not in library.inbox_assignments
    ]
    if not arrivals:
        return
    current = show.folder_id
    names = []
    visited = set()
    while current:
        folder = library.find_folder(current)
        if folder is None or current in visited:
            return
        visited.add(current)
        names.append(folder.name)
        current = folder.parent_folder_id
    parent = None
    for name in reversed(names):
        matching = next(
            (
                folder
                for folder in library.inbox_folders
                if folder.parent_folder_id == parent and folder.name.casefold() == name.casefold()
            ),
            None,
        )
        if matching is None:
            matching = inbox.add_inbox_folder(library, name, parent_folder_id=parent)
        parent = matching.id
    for episode in arrivals:
        episode.inbox_copied_folder_id = parent or ""
