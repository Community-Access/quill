"""Explicit selected Play: a visible, guarded download followed by local playback.

Only the row's deliberate Play uses this path. Queue advance, history, launch,
refresh and ordinary playback keep the existing local-only collection guard.
All pending intent changes occur on the UI thread; the transfer owner marshals
worker callbacks before passing the exact current item here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from quill.core.podcasts import feed_auth
from quill.core.podcasts.public_collection_feed import require_public_url, restricted
from quill.ui.podcasts.manager_lookups import active_download, download_id


@dataclass(slots=True)
class PendingPlay:
    queue: Any
    item: Any
    owner: Any
    source: str
    collection: str
    feed: str
    title: str
    owned: bool


def _refresh(host: Any) -> None:
    refresh = getattr(getattr(host, "_transport_host", None) or host, "_refresh_statusbar", None)
    if callable(refresh):
        refresh()


def cancel(controller: Any, *, owner: Any = None) -> None:
    pending = getattr(controller, "_public_collection_pending_play", None)
    if pending is None or (owner is not None and pending.owner is not owner):
        return
    controller._public_collection_pending_play = None
    if pending.owned and pending.queue.get(pending.item.item_id) is pending.item:
        if pending.item.status in ("queued", "downloading", "paused"):
            pending.queue.cancel_item(pending.item.item_id)
    if owner is not None:
        _refresh(owner)


def request(host: Any, show: Any, episode: Any) -> bool:
    """Return True when the explicit action was handled, including refusal."""
    if not restricted(show) or feed_auth.playback_source(show, episode):
        return False
    say = host._announce
    controller = getattr(host, "_podcast_controller", None) or getattr(host, "_controller", None)
    queue = getattr(host, "_podcast_download_queue", None) or getattr(host, "_download_queue", None)
    root = getattr(host, "_podcast_download_root", None)
    root = root() if callable(root) else getattr(host, "_download_root", None)
    if getattr(host, "_safe_mode", False) or controller is None or queue is None or root is None:
        say("Public collection download and play is not available here in this session.")
        return True
    try:
        require_public_url(show.public_collection_source_url)
        require_public_url(episode.audio_url)
    except (OSError, ValueError):
        say("This collection episode does not have an eligible public address.")
        return True
    from quill.ui.podcasts.show_actions import enqueue_episode_download

    key = download_id(show, episode)
    prior = getattr(controller, "_public_collection_pending_play", None)
    if prior is not None and prior.item is queue.get(key) and prior.owner is host:
        say("Already preparing this episode for playback. Cancel it in Downloads or press Stop.")
        return True
    # Stop sibling playback's checkpoint/auto-next before acquiring a new intent.
    try:
        controller.stop()
    except (OSError, RuntimeError):
        say("Could not stop the previous playback; no download was started.")
        return True
    item = queue.get(key)
    previous = item
    existing = active_download(queue, key)
    if existing and (
        not getattr(item, "public_collection_only", False) or item.url != episode.audio_url
    ):
        say("An incompatible transfer is already active. Cancel it in Downloads first.")
        return True
    try:
        if not existing:
            enqueue_episode_download(queue, root, show, episode, item_id=key)
        item = queue.get(key)
    except (OSError, ValueError, RuntimeError):
        item = None
    if (
        item is None
        or not getattr(item, "public_collection_only", False)
        or item.status not in ("queued", "downloading", "paused", "completed")
        or (not existing and item is previous)
    ):
        say("Could not prepare this collection episode for playback.")
        return True
    controller._public_collection_pending_play = PendingPlay(
        queue,
        item,
        host,
        episode.audio_url,
        show.public_collection_source_url,
        show.feed_url,
        episode.title,
        not existing,
    )
    _refresh(host)
    if item.status == "completed":
        say(f"Download finished for {episode.title}; checking the saved file before playback.")
        # The worker normally delivers completion after this UI action returns.
        # If the transfer owner already recorded this exact path, consume it now.
        if episode.downloaded_path == str(item.destination) and feed_auth.playback_source(
            show, episode
        ):
            complete(getattr(host, "_transport_host", None) or host, item)
        return True
    say(
        f"Downloading {episode.title} to your Downloads library before playing. "
        "Check progress or cancel in Downloads; Stop cancels pending playback."
    )
    if item.status == "paused":
        say("This transfer is paused. Resume it in Downloads to continue.")
    return True


def pending_status(controller: Any) -> str:
    pending = getattr(controller, "_public_collection_pending_play", None)
    if pending is None:
        return ""
    state = pending.item.status
    if state == "paused":
        return f"Podcasts: download paused before playing {pending.title}"
    if state == "queued":
        return f"Podcasts: waiting to download {pending.title} before playing"
    return f"Podcasts: preparing {pending.title} before playing"


def status(host: Any, item: Any) -> None:
    controller = getattr(host, "_podcast_controller", None)
    pending = getattr(controller, "_public_collection_pending_play", None)
    if pending is None or pending.item is not item or item.status not in ("failed", "cancelled"):
        return
    controller._public_collection_pending_play = None
    host._announce(
        "Download and play was cancelled."
        if item.status == "cancelled"
        else "Could not download this collection episode for playback. Check Downloads for details."
    )


def complete(host: Any, item: Any) -> None:
    controller = getattr(host, "_podcast_controller", None)
    pending = getattr(controller, "_public_collection_pending_play", None)
    if pending is None or pending.item is not item:
        return
    controller._public_collection_pending_play = None  # consume exactly once
    _refresh(host)
    if (
        pending.queue.get(item.item_id) is not item
        or item.status != "completed"
        or item._cancel_event.is_set()
        or not item.public_collection_only
        or getattr(controller, "_closed", False)
        or getattr(getattr(getattr(controller, "state", None), "state", None), "name", "")
        != "STOPPED"
        or getattr(host, "_safe_mode", False)
        or getattr(pending.owner, "_podcast_manager_closed", False)
    ):
        return
    library = host._podcast_library
    show = library.find_show(item.show_id)
    episode = show.find_episode(item.episode_guid) if show is not None else None
    if (
        show is None
        or not restricted(show)
        or episode is None
        or show.public_collection_source_url != pending.collection
        or show.feed_url != pending.feed
        or episode.audio_url != pending.source
        or item.url != pending.source
        or episode.downloaded_path != str(item.destination)
        or not feed_auth.playback_source(show, episode)
    ):
        host._announce(
            "The collection episode changed or its download was not retained. Nothing played."
        )
        return
    from quill.ui.podcasts.show_actions import start_episode_playback

    if start_episode_playback(controller, library, show, episode, announce=host._announce):
        host._announce(f"Download complete. Playing {episode.title}.")


def label(show: Any, episode: Any) -> str:
    if restricted(show) and not getattr(episode, "downloaded_path", ""):
        return "Download and &Play"
    return "&Play"


def row_play(host: Any, show: Any, episode: Any) -> None:
    if not request(host, show, episode):
        host._winamp_play_pair(show, episode)
