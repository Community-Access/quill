"""Play in This Order: one podcast, from the top of its list to the bottom.

The listener has already said what order they want: the podcast's own sort, its
filters, and any rows they moved by hand. This takes that list as it stands when
the command is chosen and plays it through, which is how a serial or a course is
meant to be heard. Earshot has the same command.

* **The list is captured once.** A new episode, or one that drops out of an
  Unplayed filter because it has just been played, never moves the run.
* **The Play Queue is not changed**, and is not consulted: an episode that
  finishes in a run is followed by the next one in the run.
* **Playing anything else ends the run**, because the episode that finishes is
  then not the one the run is on.
* **It is not saved.** Closing Cast ends it; each episode keeps its own place.

wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary

__all__ = ["ShowRun", "listed_order"]


def listed_order(
    library: PodcastLibrary, show: PodcastShow, episode_filter: str = "all"
) -> list[PodcastEpisode]:
    """*show*'s episodes exactly as its episode list shows them."""
    from quill.core.podcasts import arrangements
    from quill.core.podcasts.episode_filter_maintenance import visible
    from quill.core.podcasts.filtering import filter_episodes
    from quill.core.podcasts.finish_window import window_for
    from quill.core.podcasts.models_filters import SCOPE_LIBRARY
    from quill.core.podcasts.show_policy import visible_episodes
    from quill.core.podcasts.sorting import sort_episodes

    episodes = visible_episodes(library, show, list(show.episodes))
    episodes = filter_episodes(
        visible(library, show, episodes, SCOPE_LIBRARY),
        episode_filter,
        window_seconds=window_for(library, show),
    )
    ordered = sort_episodes(episodes, str(library.effective_settings(show).episode_sort_mode))
    return arrangements.project(
        library,
        arrangements.show_scope(show.id),
        ordered,
        lambda episode: arrangements.episode_key(show.id, episode.guid),
    )


@dataclass(slots=True)
class ShowRun:
    """The captured list, and which row of it is playing."""

    show_id: str
    guids: tuple[str, ...]
    index: int = 0

    def is_on(self, show_id: str, guid: str) -> bool:
        """Whether this is the episode the run is playing."""
        return (
            show_id == self.show_id
            and self.index < len(self.guids)
            and self.guids[self.index] == guid
        )

    def advance(self, show: PodcastShow) -> PodcastEpisode | None:
        """Move to the next captured episode still in *show*; None at the end."""
        for index in range(self.index + 1, len(self.guids)):
            episode = show.find_episode(self.guids[index])
            if episode is not None:
                self.index = index
                return episode
        self.index = len(self.guids)
        return None
