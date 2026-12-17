"""Open the Chapter List for an episode, from the main window or the Manager.

The two hosts differ only in how they reach the player, so the source is built
here once from three small callables and the window is made, or raised, as a
peer (``host._chapter_list_window``). Podcast PR 5.
"""

from __future__ import annotations

from typing import Any

from quill.ui.podcasts.chapter_list_window import ChapterListSource, ChapterListWindow
from quill.ui.podcasts.peer_window import open_peer

__all__ = ["open_chapter_list"]


def open_chapter_list(
    host: Any,
    *,
    parent: Any,
    controller: Any,
    show: Any,
    episode: Any,
    chapters: list[Any],
    source_label: str = "",
    skip_state: Any = None,
    play_other: Any = None,
) -> Any:
    """Make or raise the Chapter List for *episode*.

    *controller* is the Cast player controller. When *episode* is not the one
    playing, *play_other(ms)* starts it at ``ms`` (or ``None``: seeking is simply
    not offered for an episode that is not playing).
    """
    state = controller.state
    is_playing = state.show_id == show.id and state.episode_guid == episode.guid

    def play_from(ms: int) -> None:
        if is_playing_now():
            controller.seek(ms)
        elif play_other is not None:
            play_other(ms)
        else:
            host._announce("Play this episode first; chapters seek while it is playing.")

    def is_playing_now() -> bool:
        current = controller.state
        return current.show_id == show.id and current.episode_guid == episode.guid

    def pause() -> None:
        if is_playing_now() and controller.is_playing():
            controller.toggle_play_pause()

    from quill.ui.podcasts.recording import make_transcript

    source = ChapterListSource(
        transcribe=(lambda row: make_transcript(host, show, episode, row))
        if callable(getattr(host, "cmd_transcribe_audio_file", None))
        else None,
        episode_title=str(episode.title),
        chapters=lambda: list(chapters),
        position_ms=controller.position_ms,
        duration_ms=controller.length_ms,
        play_from=play_from,
        announce=host._announce,
        pause=pause,
        is_playing=is_playing_now,
        episode_url=str(getattr(episode, "link", "") or ""),
        source_label=source_label,
        skip_state=skip_state if is_playing else None,
        show_modal=getattr(host, "_show_modal_dialog", None),
        audio_path=lambda: str(getattr(episode, "downloaded_path", "") or ""),
        podcast_title=str(getattr(show, "title", "") or ""),
        show_id=str(show.id),
        episode_guid=str(episode.guid),
        cues=lambda: _episode_cues(show.id, episode.guid),
        submit=_submitter(host),
        ai_on=lambda: bool(
            getattr(getattr(host, "_podcast_history", None), "ai_help_enabled", False)
        ),
        ai_ask=getattr(host, "_cast_ask", None),
        show_answer=getattr(host, "_answer", None),
    )
    existing = getattr(host, "_chapter_list_window", None)
    if existing is not None and existing.frame:
        existing.retarget(source)
    return open_peer(
        host, "_chapter_list_window", lambda _owner: ChapterListWindow(parent, source=source)
    )


def open_playing_chapter_list(host: Any) -> None:
    """The Episode menu's Chapter List: the chapters of what is playing now."""
    controller = host._podcast_controller
    state = controller.state
    show = host._podcast_library.find_show(state.show_id or "")
    episode = show.find_episode(state.episode_guid or "") if show is not None else None
    chapters = list(getattr(host, "_podcast_current_chapters", []) or [])
    if show is None or episode is None:
        host._announce("Nothing is playing.")
        return
    if not chapters:
        host._announce("This episode has no chapters.")
        return
    open_chapter_list(
        host,
        parent=host.frame,
        controller=controller,
        show=show,
        episode=episode,
        chapters=chapters,
        skip_state=host.podcast_chapter_skip_state(),
    )


def _episode_cues(show_id: str, guid: str) -> list[Any]:
    """The episode's own timed transcript, from the cache, or none."""
    from quill.core.podcasts.transcripts import load_cached_transcript_vtt, parse_transcript_cues

    vtt = load_cached_transcript_vtt(show_id, guid)
    return parse_transcript_cues(vtt.encode("utf-8"), "text/vtt") if vtt.strip() else []


def _submitter(host: Any) -> Any:
    """``submit(name, fn)`` on the app's task manager, or None (a thread is used)."""
    manager = getattr(host, "_task_manager", None)
    if manager is None:
        return None
    return lambda name, fn: manager.submit(name, fn)
