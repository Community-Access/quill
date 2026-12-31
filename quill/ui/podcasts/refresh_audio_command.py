"""Refresh Episode Audio, on an episode's menu (Earshot parity R3).

Re-reads the podcast's feed off the UI thread, asks once with the one cost
named (the download), then forgets the old file, points the episode at the
address the feed gives now, and downloads it again. Position, played mark,
note and speed are untouched; :mod:`quill.core.podcasts.refresh_audio` decides
and this carries it out.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.podcasts import refresh_audio

__all__ = ["refresh_episode_audio"]

TITLE = "Refresh Episode Audio"


def _target_guard(host: Any, show: Any, episode: Any) -> Callable[[], bool]:
    """Validate the original subscription and audio, independent of UI selection."""
    from quill.ui.podcasts.feed_request_gate import feed_request_active

    generation = host.__dict__.get("_podcast_feed_generation", 0)
    show_id, guid = show.id, episode.guid

    def audio_identity() -> tuple[Any, ...]:
        return (
            show.feed_url,
            show.is_local,
            episode.audio_url,
            episode.downloaded_path,
            episode.content_hash,
        )

    original = audio_identity()

    def current() -> bool:
        if not feed_request_active(host, generation):
            return False
        if getattr(host, "_safe_mode", False):
            host._announce("Safe Mode prevents refreshing episode audio.")
            return False
        library = host._podcast_library
        if (
            library is None
            or library.find_show(show_id) is not show
            or show.find_episode(guid) is not episode
            or audio_identity() != original
        ):
            host._announce("The podcast or episode changed. Select it again to refresh the audio.")
            return False
        return True

    return current


def refresh_episode_audio(host: Any) -> None:
    """The verb: on the selected episode."""
    pair = host._selected_episode()
    if pair is None:
        host._announce("Choose an episode first.")
        return
    show, episode = pair
    first = refresh_audio.plan_for(show, episode, "x")
    if not first.ok and (getattr(show, "is_local", False) or not show.feed_url):
        host._announce(first.message)
        return
    from quill.core.podcasts import feed_auth, feed_reader

    current = _target_guard(host, show, episode)
    feed_url = show.feed_url
    public_only = bool(getattr(show, "public_collection_only", False))
    username, password = ("", "") if public_only else feed_auth.auth_for_url(show, feed_url)
    guid = str(episode.guid)
    host._announce(f"Checking the feed for {episode.title}.")

    def _fetch(**_kwargs: object) -> str:
        if public_only:
            from quill.core.podcasts.public_collection_feed import read_public_collection_feed

            info = read_public_collection_feed(feed_url, safe_mode=host._safe_mode)
        else:
            info = feed_reader.fetch_and_parse_feed(
                feed_url, username=username, password=password, safe_mode=host._safe_mode
            )
        match = next((item for item in info.episodes if str(item.guid) == guid), None)
        return str(getattr(match, "audio_url", "") or "") if match is not None else ""

    def _on_success(_op: str, fresh_url: str) -> None:
        finish(host, show, episode, fresh_url, current=current)

    def _on_failure(_op: str, _error: BaseException) -> None:
        if not current():
            return
        from quill.ui.podcasts.failure_report import report_failure

        report_failure(
            host,
            f"Could not read the feed for {show.title}, so {episode.title} was left as it was.",
            subject=show.title,
            kind="feed",
            target=show.feed_url,
            background=False,
            quiet=False,
        )

    host._task_manager.submit(
        "podcast-refresh-audio", _fetch, on_success=_on_success, on_failure=_on_failure
    )


def finish(
    host: Any,
    show: Any,
    episode: Any,
    fresh_url: str,
    *,
    ask: bool = True,
    current: Callable[[], bool] | None = None,
) -> bool:
    """Ask, then replace the file. Returns whether a new download was started."""
    current = current or _target_guard(host, show, episode)
    if not current():
        return False
    plan = refresh_audio.plan_for(show, episode, fresh_url)
    if not plan.ok:
        host._announce(plan.message)
        return False
    if ask:
        import wx

        from quill.ui.dialog_contract import show_message_box

        answer = show_message_box(
            refresh_audio.confirm_message(plan),
            TITLE,
            wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION,
            host.frame,
            announce=host._announce,
        )
        # A modal dialog still runs the event loop. The episode or its
        # download may have changed while the question was open.
        if not current():
            return False
        if answer != wx.YES:
            host._announce("Left as it was.")
            return False
    from quill.ui.podcasts.manager_lookups import active_download, download_id

    item_id = download_id(show, episode)
    if active_download(host._podcast_download_queue, item_id):
        host._announce(f"{episode.title} is already in the download queue. Left as it was.")
        return False
    old = refresh_audio.removable(plan)
    if old is not None:
        try:
            Path(old).unlink()
        except OSError:
            pass  # a file that will not go is replaced on disk by the new download
    refresh_audio.apply_plan(episode, plan)
    host._save_podcast_library()
    from quill.ui.podcasts.show_actions import enqueue_episode_download

    enqueue_episode_download(
        host._podcast_download_queue,
        host._podcast_download_root(),
        show,
        episode,
        item_id=item_id,
        library=host._podcast_library,
    )
    where = "from its new address" if plan.moved else "again"
    host._announce(f"Downloading {episode.title} {where}.")
    return True
