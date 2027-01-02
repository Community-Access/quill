"""Send a verified Browse episode through Cast's normal playback or queue."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.podcasts.browse_playback import remember_episode
from quill.core.podcasts.models import PodcastEpisode
from quill.core.podcasts.queue import add_to_queue
from quill.ui.podcasts.show_actions import start_episode_playback


def act_on_browse_episode(
    host: Any,
    feed: str,
    title: str,
    episode: PodcastEpisode,
    *,
    enqueue: bool,
    say: Callable[[str], None],
) -> bool:
    if getattr(host, "_safe_mode", False) or getattr(host, "_podcast_library_loading", False):
        say("Cast cannot open this episode right now.")
        return False
    library = host._podcast_library
    selected = remember_episode(library, feed, title, episode)
    if selected is None:
        say("This episode does not have a playable publisher audio address.")
        return False
    show, saved = selected
    if enqueue:
        from quill.ui.podcasts.queue_from_inbox import listener_adds

        with listener_adds(host, library):
            added = add_to_queue(library, show.id, saved.guid)
        host._save_podcast_library()
        say(
            f"Added {saved.title} to the Play Queue."
            if added
            else f"{saved.title} is already in the Play Queue."
        )
        return True
    if not start_episode_playback(host._podcast_controller, library, show, saved, announce=say):
        say("There is no audio to play for this episode.")
        return False
    host._save_podcast_library()
    say(f"Playing {saved.title} from {show.title}.")
    return True


def preview_action(
    host: Any, feed: str, title: str, say: Callable[[str], None]
) -> Callable[[PodcastEpisode, bool], bool]:
    return lambda episode, enqueue: act_on_browse_episode(
        host, feed, title, episode, enqueue=enqueue, say=say
    )
