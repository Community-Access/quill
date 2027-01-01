"""Play in This Order, for whatever hosts Cast's player.

:mod:`quill.core.podcasts.show_run` holds the order; this starts it and carries
it on when an episode ends.
"""

from __future__ import annotations

from typing import Any

from quill.core.podcasts.show_run import ShowRun, listed_order

__all__ = ["continue_show_run", "play_in_this_order"]


def play_in_this_order(dialog: Any, show: Any) -> None:
    """Play *show* from the top of its list down. *dialog* is the window asked."""
    from quill.ui.podcasts.show_actions import start_episode_playback

    host = getattr(dialog, "_transport_host", None) or dialog
    library = host._podcast_library
    history = getattr(host, "_podcast_history", None)
    episode_filter = str(getattr(history, "episode_filter", "all") or "all")
    episodes = listed_order(library, show, episode_filter)
    if not episodes:
        host._announce(
            f"{show.title} has no episodes yet."
            if episode_filter == "all"
            else f"{show.title} has no episodes in the list with the filter you chose."
        )
        return
    first = episodes[0]
    if not start_episode_playback(
        host._podcast_controller,
        library,
        show,
        first,
        resume_ms=first.position_ms,
        automatic_resume=True,
        announce=host._announce,
    ):
        return
    host._podcast_show_run = ShowRun(show.id, tuple(e.guid for e in episodes))
    noun = "episode" if len(episodes) == 1 else "episodes"
    host._announce(f"Playing {len(episodes)} {noun} of {show.title} in order: {first.title}")


def continue_show_run(host: Any, show: Any, guid: str) -> bool:
    """After *guid* finished: play the next in the run. False when there is no run."""
    from quill.ui.podcasts.queue_advance import start_next

    run = getattr(host, "_podcast_show_run", None)
    if run is None or show is None:
        return False
    if not run.is_on(show.id, guid):
        host._podcast_show_run = None  # the listener played something else
        return False
    following = run.advance(show)
    if following is None:
        host._podcast_show_run = None
        host._announce(f"That was the last episode in this order of {show.title}.")
        return True
    if not start_next(host, show, following, f"Up next in order: {following.title}"):
        host._podcast_show_run = None
    return True
