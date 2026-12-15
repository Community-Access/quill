"""Hide Episode and Show Hidden Episodes (podcastfix.md item 6).

An episode the publisher took down (a 404 or 410), or one the listener simply
never wants to see, leaves the podcast's list without being deleted or marked
played: the flag is ``PodcastEpisode.hidden``, kept across refreshes like
``played``, and ``show_policy.visible_episodes`` is the one place that honours
it. Show Hidden Episodes, on the podcast's own menu, brings every one back --
it lives there because a podcast whose episodes are all hidden has no episode
row left to open a menu on.
"""

from __future__ import annotations

from typing import Any

from quill.core.podcasts.models import PodcastEpisode, PodcastShow

__all__ = ["HIDE_KEY", "hide", "hide_selected", "show_hidden"]

#: Answered by the episode list itself (places_host), as F2 is for Rename.
HIDE_KEY = "Ctrl+Delete"


def _refill(host: Any) -> None:
    host._on_library_changed()
    host._fill_episodes(getattr(host, "_current_show", None))


def hide(host: Any, show: PodcastShow, episode: PodcastEpisode) -> None:
    """Take *episode* out of *show*'s list and say how to bring it back."""
    if episode.hidden:
        return
    episode.hidden = True
    _refill(host)
    host._announce(
        f"{episode.title} is hidden. Show Hidden Episodes, on {show.title}'s menu, brings it back."
    )


def hide_selected(host: Any) -> None:
    """The list's Ctrl+Delete: hide the episode on the selected row."""
    pair = host._selected_episode()
    if pair is not None:
        hide(host, *pair)


def show_hidden(host: Any, show: PodcastShow) -> int:
    """Put every hidden episode of *show* back in its list; returns how many."""
    hidden = [episode for episode in show.episodes if episode.hidden]
    if not hidden:
        host._announce(f"No episode of {show.title} is hidden.")
        return 0
    for episode in hidden:
        episode.hidden = False
    _refill(host)
    count = len(hidden)
    noun = "episode is" if count == 1 else "episodes are"
    host._announce(f"{count} hidden {noun} back in {show.title}'s list.")
    return count
