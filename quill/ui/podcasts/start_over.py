"""Start from the Beginning: forget an episode's saved place, nothing else.

A half-heard episode keeps its place (``position_ms``) until it is finished,
so the In progress filter, Continue Listening and the Status cell ("Streaming,
in progress, 23 min left") all find it. Sometimes that place is wrong -- a
stray press of Play, a lecture worth hearing again, a sync from another machine
-- and the only way out used to be Mark as Played and then Mark as Unplayed.
This is the direct verb: the place is forgotten, *played* is left as it is, and
the episode drops out of Continue Listening and the In progress filter because
it is no longer started.

Mark as Unplayed forgets the place as well (``position_sync.mark_played``), so
the two cannot disagree about what "unplayed" means. Ctrl+Z brings the place
back.

Alt+Shift+B in QUILL Cast (``APP_KEYMAPS["cast"]``), B for Beginning.
"""

from __future__ import annotations

from typing import Any

from quill.core.podcasts.models import PodcastEpisode, PodcastShow

__all__ = ["NO_PLACE", "START_OVER_KEY", "start_over", "start_over_many"]

START_OVER_KEY = "Alt+Shift+B"

#: Why the row is dimmed: there is nothing to forget.
NO_PLACE = "It has no saved place; it already plays from the beginning."


def _spoken(position_ms: int) -> str:
    from quill.core.media.timecode import format_spoken

    return str(format_spoken(position_ms))


def _remember_undo(host: Any, subject: str, places: list[tuple[PodcastEpisode, int]]) -> bool:
    from quill.ui import undo_last_ui
    from quill.ui.podcasts.hide_episode import _refill

    def _undo() -> None:
        for episode, position in places:
            episode.position_ms = position
        _refill(host)
        host._announce(
            f"{places[0][0].title} is back at {_spoken(places[0][1])}."
            if len(places) == 1
            else f"{len(places)} episodes are back where you stopped."
        )

    return undo_last_ui.remember("Start from the Beginning", subject, "the saved place", _undo)


def start_over_many(host: Any, episodes: list[PodcastEpisode]) -> int:
    """Forget the place of each of *episodes*; returns how many had one."""
    from quill.core.podcasts.position_sync import forget_place
    from quill.ui import undo_last_ui
    from quill.ui.podcasts.hide_episode import _refill

    places = [(episode, forget_place(episode)) for episode in episodes]
    places = [(episode, old) for episode, old in places if old]
    if not places:
        if len(episodes) == 1:
            host._announce(f"{episodes[0].title}: {NO_PLACE}")
        else:
            host._announce("None of those episodes has a saved place.")
        return 0
    _refill(host)
    if len(places) == 1:
        episode, old = places[0]
        subject = episode.title
        sentence = (
            f"{episode.title} will start from the beginning; "
            f"the place at {_spoken(old)} is forgotten."
        )
    else:
        subject = f"{len(places)} episodes"
        sentence = f"{len(places)} episodes will start from the beginning."
    undoable = _remember_undo(host, subject, places)
    host._announce(undo_last_ui.offer(sentence) if undoable else sentence)
    return len(places)


def start_over(host: Any, show: PodcastShow | None, episode: PodcastEpisode) -> bool:
    """The row menus' Start from the Beginning, on one episode."""
    del show
    return start_over_many(host, [episode]) == 1
