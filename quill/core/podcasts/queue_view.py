"""Read-only filtering and folder paths for the Play Queue presentation."""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.podcasts.models import PodcastFolder
from quill.core.podcasts.subscriptions import PodcastLibrary

COPY_FOLDERS = "cast_queue_copy_podcast_folders"
FOLDER_TREE = "cast_queue_use_folder_tree"


def copying_folders(library: PodcastLibrary) -> bool:
    return bool(library.extra_settings.get(COPY_FOLDERS, False))


def tree_enabled(library: PodcastLibrary) -> bool:
    return bool(
        library.folders
        and copying_folders(library)
        and library.extra_settings.get(FOLDER_TREE, True)
    )


@dataclass(frozen=True, slots=True)
class QueueViewRow:
    """One actual queue slot, with its primary Library folder ancestry."""

    index: int
    key: tuple[str, str]
    folders: tuple[tuple[str, str], ...]


def _ancestors(
    folder_id: str | None, by_id: dict[str, PodcastFolder]
) -> tuple[tuple[str, str], ...]:
    path: list[tuple[str, str]] = []
    seen: set[str] = set()
    while folder_id is not None and folder_id in by_id and folder_id not in seen:
        folder = by_id[folder_id]
        seen.add(folder_id)
        path.append((folder.id, folder.name))
        folder_id = folder.parent_folder_id
    if folder_id in seen:
        return ()  # a damaged loop is filed at root, never traversed indefinitely
    return tuple(reversed(path))


def queue_view_rows(
    library: PodcastLibrary, query: str = "", *, folders: bool = False
) -> tuple[QueueViewRow, ...]:
    """Project matching rows without modifying queue order or duplicating an episode.

    A show copied to multiple places uses its primary folder. A missing show
    or deleted folder stays visible at root when the filter is empty.
    """
    terms = query.casefold().split()
    shows = {show.id: show for show in library.shows}
    by_id = {folder.id: folder for folder in library.folders} if folders else {}
    paths = {show.id: _ancestors(show.folder_id, by_id) for show in shows.values()}
    titles = {
        (show.id, episode.guid): episode.title
        for show in shows.values()
        for episode in show.episodes
        if terms
    }
    rows: list[QueueViewRow] = []
    for index, item in enumerate(library.queue):
        key = (item.show_id, item.episode_guid)
        show = shows.get(item.show_id)
        text = f"{titles.get(key, '')} {show.title if show is not None else ''}".casefold()
        if all(term in text for term in terms):
            rows.append(QueueViewRow(index, key, paths.get(item.show_id, ())))
    return tuple(rows)
