"""Normal Cast episode records for explicit Browse actions, not subscriptions."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from typing import TYPE_CHECKING

from quill.core.podcasts.cast_discovery import feed_identity
from quill.core.podcasts.models import PodcastEpisode, PodcastShow

if TYPE_CHECKING:
    from quill.core.podcasts.subscriptions import PodcastLibrary

BROWSE_RECORDS_KEY = "browse_episode_records"
_PREFIX = "browse-"


def read_browse_shows(raw: object) -> dict[str, PodcastShow]:
    """Restore direct-play episodes without adding them to the followed list."""
    result: dict[str, PodcastShow] = {}
    if isinstance(raw, list):
        for entry in raw:
            if isinstance(entry, dict):
                show = PodcastShow.from_dict(entry)
                if (
                    show is not None
                    and show.id.startswith(_PREFIX)
                    and feed_identity(show.feed_url)
                ):
                    result[show.id] = show
    return result


def remember_episode(
    library: PodcastLibrary, feed_url: str, title: str, episode: PodcastEpisode
) -> tuple[PodcastShow, PodcastEpisode] | None:
    """Resolve one exact publisher episode to the identity used by the full player."""
    identity = feed_identity(feed_url)
    if not identity or not episode.guid.strip() or not feed_identity(episode.audio_url):
        return None
    followed = [show for show in library.shows if feed_identity(show.feed_url) == identity]
    if len(followed) == 1:
        matches = [row for row in followed[0].episodes if row.guid == episode.guid]
        if len(matches) == 1:
            return followed[0], matches[0]
        if getattr(followed[0], "public_collection_only", False):
            return None  # do not invent an unrestricted duplicate browse record
    show_id = _PREFIX + sha256(identity.encode()).hexdigest()
    show = library.browse_shows.get(show_id)
    if show is None:
        show = PodcastShow(id=show_id, title=title or "Podcast", feed_url=feed_url)
        library.browse_shows[show_id] = show
    current = show.find_episode(episode.guid)
    if current is None:
        current = deepcopy(episode)
        show.episodes.append(current)
    else:
        from quill.core.podcasts.subscriptions import merge_episode_metadata

        merge_episode_metadata(current, episode)
    return show, current
