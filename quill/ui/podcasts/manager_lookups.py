"""Where a download lands, and who is under which folder -- no wx involved.

Extracted from ``manager_dialog.py`` under GATE-11 rather than growing that
module again. The seam is the right one for a second reason: ``show_actions.py``
and ``main_frame_podcast_transfers.py`` both reached into the *dialog* module for
``episode_destination``, and ``manager_reveal.py`` for ``_item_key`` -- importing
a window in order to compute a filename, which is the shape that makes a UI
module impossible to test without wx.

Nothing here touches a widget except :func:`_item_key`, which only asks a
``wx.TreeItemId`` for its pointer value.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.core.safe_filename import audio_suffix, safe_file_stem, short_discriminator

__all__ = [
    "active_download",
    "download_id",
    "episode_destination",
    "item_key",
    "shows_episodes",
    "shows_in_folder_subtree",
]


def _slug(text: str) -> str:
    return safe_file_stem(text, max_chars=80, fallback="show")


def active_download(queue: Any, item_id: str) -> bool:
    """Starting again must not replace an active or deliberately paused transfer."""
    lookup = getattr(queue, "get", None)
    item = lookup(item_id) if callable(lookup) else None
    return getattr(item, "status", None) in ("queued", "downloading", "paused")


def download_id(show: PodcastShow | None, episode: PodcastEpisode) -> str:
    """Feed refresh and manual commands must address the same transfer.

    An episode GUID is unique only within its own subscription. A row with
    no owning show cannot start or control a subscription's download.
    """
    return f"{show.id}:{episode.guid}" if show is not None else ""


def episode_destination(download_root: Path, show: PodcastShow, episode: PodcastEpisode) -> Path:
    """Where a downloaded episode's file lands:
    ``<root>/<show>-<tag>/<episode>-<tag><ext>``.

    Names keep any script (not only ASCII), and each carries a short tag taken
    from the show's id or the episode's guid, so two episodes titled "Bonus" --
    or two titles with no Latin letters at all -- never share a file. The
    extension is the enclosure's own only when it is an audio or video one.
    """
    show_part = f"{_slug(show.title)}-{short_discriminator(show.id)}"
    episode_part = (
        f"{_slug(episode.title)}-{short_discriminator(episode.guid or episode.audio_url)}"
    )
    return download_root / show_part / f"{episode_part}{audio_suffix(episode.audio_url)}"


def shows_in_folder_subtree(library: PodcastLibrary, folder_id: str) -> list[PodcastShow]:
    """Every show in *folder_id* or any folder nested under it, tree order.

    Powers the per-folder bulk actions (set the whole folder's shows to
    stream/download) where "the folder" always means the whole subtree a
    user sees under that node, never just its direct children.
    """
    from quill.core.podcasts.folder_actions import shows_in_folder

    return shows_in_folder(library, folder_id)


def item_key(item: object) -> int:
    """Stable, hashable identity for a wx.TreeItemId.

    ``GetID()`` returns a fresh ``sip.voidptr`` wrapper on every call; two
    wrappers for the SAME tree item never compare equal, so keying the
    item->show / item->folder dicts by the wrapper silently missed every lookup
    -- ``_selected_show_id`` always returned None, so selecting a podcast showed
    no episodes (#1189). ``int()`` of the voidptr is the raw pointer value:
    stable, equal, hashable.
    """
    get_id = getattr(item, "GetID", None)
    if callable(get_id):
        try:
            return int(get_id())
        except (TypeError, ValueError):
            pass
    return id(item)


def shows_episodes(library: PodcastLibrary, folder_id: str) -> list[PodcastEpisode]:
    """Every episode belonging to a show directly in *folder_id* (not
    subfolders -- the caller recurses those separately)."""
    episodes: list[PodcastEpisode] = []
    from quill.core.podcasts.folder_membership import placements

    for show in library.shows:
        if folder_id in placements(library, show):
            episodes.extend(show.episodes)
    return episodes
