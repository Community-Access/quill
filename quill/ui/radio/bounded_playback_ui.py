"""Seeking, speed, and chapter navigation for a finished video (Quill Radio).

Everything here is refused, out loud, for a live broadcast. That refusal is the
feature as much as the seeking is: a slider that cannot move and a "next
chapter" that silently does nothing are worse than not offering them, because
the listener cannot tell a broken control from a stream that has no timeline.
So every command below says *why* when it declines.

Announcements are spelled out in words ("5 minutes 31 seconds", not "5:31"):
read aloud, a colon-separated time is ambiguous unless you already know it is a
time. Same rule as the playlist picker.

The controller owns the behaviour (:mod:`quill.ui.radio.player_controller`);
this module is the wording and the wx wiring.
"""

from __future__ import annotations

from typing import Any

from quill.ui.radio import chapter_discovery
from quill.ui.radio.chapter_discovery import find as _found_chapters

#: Said whenever a transport command lands on a live stream.
LIVE_REFUSAL = "This is a live stream, so there is no timeline to move along."

#: Said when what plays has no chapters anywhere: none published, none in the
#: file, none Cast worked out. Not "this video": episodes, recordings and local
#: files land here too (FUX-14 audit, 2026-11-23).
NO_CHAPTERS = "This has no chapters."

#: Said by Next Chapter in the last chapter. It used to seek back to the start
#: of the chapter you were in and announce it, as if it had moved.
LAST_CHAPTER = "This is the last chapter."

#: Said by Previous Chapter in the first seconds of the first chapter.
FIRST_CHAPTER = "This is the first chapter."

CHAPTERS_TITLE = "Chapters"
GO_TO_POSITION_TITLE = "Go to Position"

#: The forward/back step is no longer one number: see quill.core.radio.tiered_seek
#: (12 seconds a tap, a minute for two, five for three or more, 5 a repeat held).


def spoken_duration(ms: int) -> str:
    """A duration as words: "5 minutes 31 seconds".

    Never "5:31" -- a screen reader reads that as an ambiguous pair of numbers
    unless the listener already knows it is a time.
    """
    total = max(0, int(ms)) // 1000
    hours, remainder = divmod(total, 3600)
    minutes, seconds = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(f"{hours} hour{'' if hours == 1 else 's'}")
    if minutes:
        parts.append(f"{minutes} minute{'' if minutes == 1 else 's'}")
    if seconds or not parts:
        parts.append(f"{seconds} second{'' if seconds == 1 else 's'}")
    return " ".join(parts)


def describe_chapter(
    index: int,
    chapter: Any,
    *,
    current: bool = False,
    chapters: Any = None,
    length_ms: int = 0,
) -> str:
    """One chapter as a whole line, the way the list speaks it.

    Title first, then its time, its length and where it sits -- "Listener
    mail, 12:34, 6 minutes 30, 3 of 12, playing" -- in one line, so there are
    no columns to arrow across (Jeff, 2026-11-27: the title comes first).
    *chapters* is the whole list, for the length and the count; without it the
    row is the title and the time.
    """
    from quill.core.podcasts.chapter_words import chapter_heading, chapter_row

    if chapters:
        return chapter_row(list(chapters), index, length_ms=length_ms, playing=current)
    row = chapter_heading(chapter)
    return f"{row}, playing" if current else row


def describe_position(controller: Any, *, percent: bool = False) -> str:
    """ "3 minutes 10 seconds of 18 minutes 40 seconds, in Intro, 16 percent".

    With *percent* (Where Am I?), the percentage is last, and only there when
    the length is known (:mod:`quill.core.media.progress_words`, shared with
    QUILL Cast). A seek's landing leaves it out: it is said on every tap.
    """
    from quill.core.media.progress_words import percent_phrase

    position_ms = int(controller._engine.position_ms())
    length_ms = max(0, int(controller.duration_ms() or 0))
    words = f"{spoken_duration(position_ms)} of {spoken_duration(length_ms)}"
    index = controller.current_chapter_index()
    chapters = controller.chapters()
    if 0 <= index < len(chapters):
        title = str(getattr(chapters[index], "title", "") or "").strip()
        if title:
            words += f", in {title}"
    phrase = percent_phrase(position_ms, length_ms) if percent else ""
    return f"{words}, {phrase}" if phrase else words


def _controller(host: Any) -> Any:
    """The player, whichever kind of host is asking. ``None`` when there is none.

    ``host._radio_controller`` was the only shape this accepted, and the app
    frame is the only object that has it -- so every verb in this module was
    dead on the modeless surfaces, which are exactly the windows
    :mod:`quill.ui.radio.transport_keys` exists to serve. The failure was the
    worst kind: an ``AttributeError`` inside an accelerator handler, which wx
    swallows, so Chapters in the Browse window did *nothing at all* rather than
    refusing out loud (reported 2026-08-23: "ctrl+shift+c doesn't work in the
    browse window"). Same cascade as ``transport_keys._controller_of`` and
    ``book_playback``; keeping the three in step is the point.
    """
    return (
        getattr(host, "_radio_controller", None)
        or getattr(host, "_controller", None)
        or getattr(host, "_podcast_controller", None)
    )


def _parent(host: Any) -> Any:
    """The window a dialog raised from here should belong to.

    The app frame answers ``frame``; a modeless radio surface answers ``_win``.
    ``None`` is a valid answer -- a parentless dialog still shows.
    """
    return getattr(host, "frame", None) or getattr(host, "_win", None)


def _show_modal(host: Any, dialog: Any, title: str) -> int:
    """Show *dialog* through the host's modal helper, or plainly if it has none.

    Every app frame carries ``_show_modal_dialog`` (the keyboard contract); the
    modeless surfaces do not, and a verb reached from one of them must still be
    able to open its dialog rather than raising into an accelerator handler.
    """
    helper = getattr(host, "_show_modal_dialog", None)
    if callable(helper):
        return int(helper(dialog, title))
    return int(dialog.ShowModal())  # dialog_button_contract: exempt


def _refuse(host: Any) -> bool:
    """Say why a transport command does not apply, and report that it did."""
    controller = _controller(host)
    if controller is None:
        host._announce("Nothing is playing.")
        return True
    if controller.is_seekable():
        return False
    host._announce(LIVE_REFUSAL if controller.state.station is not None else "Nothing is playing.")
    return True


# -- seeking -----------------------------------------------------------------


def skip_forward(host: Any) -> None:
    """Jump forward through a finished video: further for each quick tap."""
    if _refuse(host):
        return
    from quill.ui.radio import tiered_seek_ui

    tiered_seek_ui.press(host, 1, tiered_seek_ui.apply_timeline)


def skip_back(host: Any) -> None:
    """Jump back through a finished video: further for each quick tap."""
    if _refuse(host):
        return
    from quill.ui.radio import tiered_seek_ui

    tiered_seek_ui.press(host, -1, tiered_seek_ui.apply_timeline)


def announce_position(host: Any) -> None:
    """Say where we are, without moving."""
    if _refuse(host):
        return
    spoken = describe_position(_controller(host), percent=True)
    from quill.ui.radio import local_media_playback

    try:
        where = local_media_playback.where_suffix(host)
    except Exception:  # noqa: BLE001 - the position alone is still the answer
        where = ""
    sentence = f"{spoken.rstrip('.')}, {where}." if where else spoken
    # Pressed twice quickly, copy it -- the same as QUILL Cast's Where Am I? on
    # the same chord (family rule 2).
    import time

    from quill.ui.hosted_ai_choose_commands import DOUBLE_PRESS_WINDOW

    now = time.monotonic()
    last = getattr(host, "_radio_where_pressed_at", None)
    host._radio_where_pressed_at = now
    if last is not None and now - last <= DOUBLE_PRESS_WINDOW:
        host._radio_where_pressed_at = None
        from quill.ui.say_commands import set_clipboard_text

        copied = set_clipboard_text(sentence)
        host._announce(
            "Copied where you are." if copied else "Could not copy; the clipboard is in use."
        )
        return
    host._announce(sentence)


def go_to_position(host: Any) -> None:
    """Jump to an absolute position in a finished video.

    Reuses the Media Player's Go to Position dialog rather than growing a
    second prompt: it is already built to the desktop accessibility checklist
    (labelled Hours/Minutes/Seconds spin controls as the primary input, an
    optional timecode field for power users, OK as the default button) and
    already clamps with the tested :func:`quill.core.media.clamp_position`.

    Relative skipping gets you somewhere near; this is how you get somewhere
    exact, which is the other half of what a timeline is for.
    """
    if _refuse(host):
        return
    from quill.ui.media.go_to_position_dialog import GoToPositionDialog

    controller = _controller(host)
    dialog = GoToPositionDialog(
        _parent(host),
        duration_ms=controller.duration_ms(),
        current_ms=controller.position_ms(),
        announce=host._announce,
    )
    try:
        import wx

        if _show_modal(host, dialog, GO_TO_POSITION_TITLE) != wx.ID_OK:
            return
        target = dialog.get_target_ms()
        clamped = dialog.clamped_message()
    finally:
        dialog.Destroy()
    controller.seek_to(target)
    host._announce(clamped or describe_position(controller))


# -- chapters ----------------------------------------------------------------


def _announce_chapter(host: Any, index: int, chapters: list[Any] | None = None) -> None:
    from quill.core.podcasts.chapter_scoring import is_estimated
    from quill.core.structure_landing import describe_landing

    if chapters is None:
        chapters = _controller(host).chapters()
    if 0 <= index < len(chapters):
        chapter = chapters[index]
        title = str(getattr(chapter, "title", "") or "")
        host._announce(
            describe_landing(
                "chapter", title, index, len(chapters), estimated=is_estimated(chapter)
            )
        )


def _discover(host: Any, direction: int) -> None:
    """A held key has one pending move. Zero requests the chapter list instead."""
    from quill.ui.surface_lifetime import window_is_going

    controller = _controller(host)
    media = chapter_discovery.snapshot(controller)
    request = getattr(host, "_radio_chapter_request", None)
    if (
        request is not None
        and request.media == media
        and not (request.task and request.task.future.cancelled())
    ):
        request.direction = direction
        if request.result is not None:
            _use_found(host, request)
        return

    request = chapter_discovery.Request(media, direction)
    host._radio_chapter_request = request
    window = _parent(host)

    def current() -> bool:
        if host._radio_chapter_request is not request:
            return False
        if (
            (window is not None and window_is_going(window))
            or _controller(host) is not controller
            or not controller.is_seekable()
            or controller.chapters()
            or chapter_discovery.snapshot(controller) != media
        ):
            host._radio_chapter_request = None
            return False
        return True

    def ready(_operation: str, result: tuple[list[Any], str]) -> None:
        if current():
            request.task = None
            request.result = result
            _use_found(host, request)

    def failed(_operation: str, _error: BaseException) -> None:
        if current():
            host._radio_chapter_request = None
            host._announce("Chapters could not be read. Try again.")

    if not media.searchable:
        ready("", _found_chapters(media))
        return
    request.task = chapter_discovery.submit(
        host, lambda **_kw: _found_chapters(media), ready, failed
    )


def _use_found(host: Any, request: chapter_discovery.Request) -> None:
    chapters, where = request.result or ([], "")
    if not chapters:
        if not request.direction or not _playlist_step(host, request.direction):
            host._announce(NO_CHAPTERS)
    elif request.direction:
        _step_found_chapters(host, request.direction, chapters)
    else:
        _show_chapters(host, chapters, request.media, where)


def _position_ms(controller: Any) -> int:
    probe = getattr(controller, "position_ms", None)
    if callable(probe):
        return int(probe())
    engine = getattr(controller, "_engine", None)
    return int(engine.position_ms()) if engine is not None else 0


def _step_found_chapters(host: Any, direction: int, chapters: list[Any]) -> None:
    from quill.core.podcasts.chapter_words import chapter_index_at

    controller = _controller(host)
    position = _position_ms(controller)
    current = chapter_index_at(chapters, position)
    if direction > 0:
        target = current + 1
        if target >= len(chapters):
            host._announce(LAST_CHAPTER)
            return
    else:
        target = max(0, current)
        start = int(getattr(chapters[target], "start_ms", 0))
        # The same rule as published chapters: well inside one, Previous restarts it.
        if position - start <= _CHAPTER_RESTART_MS:
            if target == 0:
                host._announce(FIRST_CHAPTER)
                return
            target -= 1
    if not controller.seek_to(int(getattr(chapters[target], "start_ms", 0))):
        host._announce(LIVE_REFUSAL)
        return
    _announce_chapter(host, target, chapters)


#: Matches ``player_controller._CHAPTER_RESTART_MS``.
_CHAPTER_RESTART_MS = 3000


def _within_restart(controller: Any) -> bool:
    """Whether the playhead is in the first seconds of its published chapter."""
    chapters = controller.chapters()
    index = controller.current_chapter_index()
    if not 0 <= index < len(chapters):
        return False
    start = int(getattr(chapters[index], "start_ms", 0))
    return _position_ms(controller) - start <= _CHAPTER_RESTART_MS


def _playlist_step(host: Any, direction: int) -> bool:
    """A Local Media playlist's next or previous item, where chapters run out.

    The chapter keys are the player's "next" and "previous" in every window, and
    a song has no chapters -- so in a playlist they move by item, the way every
    media player's next-track key does. True when a playlist answered.
    """
    from quill.ui.radio import local_media_playback

    if _lineup_step(host, direction, unbounded_only=False):
        return True  # a Lineup playing through: its next or previous item
    try:
        return local_media_playback.step(host, direction)
    except Exception:  # noqa: BLE001 - a playlist that cannot answer leaves the chapter reply
        return False


def _lineup_step(host: Any, direction: int, *, unbounded_only: bool = True) -> bool:
    """A Lineup playing through answers Next and Previous first -- even on a live
    stream, which has no chapters and which ``_refuse`` would otherwise turn
    away, leaving a play-through stalled on an item that never ends."""
    from quill.ui.radio import lineups_playback

    controller = _controller(host)
    session = lineups_playback.session_of(controller) if controller is not None else None
    if session is None or not lineups_playback._playing_matches(controller, session):
        return False  # tuned to something else since: the Lineup is not what plays (R3)
    if unbounded_only and controller.is_seekable():
        return False  # an episode or a file: its chapters first, then the Lineup
    host._announce(lineups_playback.step(host, direction))
    return True


def next_chapter(host: Any) -> None:
    """Jump to the next published chapter, or the next item in a playlist."""
    if _lineup_step(host, 1):
        return
    if _refuse(host):
        return
    controller = _controller(host)
    if not controller.chapters():
        _discover(host, 1)
        return
    if controller.current_chapter_index() >= len(controller.chapters()) - 1:
        if not _playlist_step(host, 1):
            host._announce(LAST_CHAPTER)
        return
    index = controller.go_to_adjacent_chapter(1)
    if index < 0:
        if not _playlist_step(host, 1):
            host._announce(NO_CHAPTERS)
        return
    _announce_chapter(host, index)


def previous_chapter(host: Any) -> None:
    """Jump to the previous chapter, or restart this one, or the previous item."""
    if _lineup_step(host, -1):
        return
    if _refuse(host):
        return
    controller = _controller(host)
    if not controller.chapters():
        _discover(host, -1)
        return
    if controller.current_chapter_index() == 0 and _within_restart(controller):
        host._announce(FIRST_CHAPTER)
        return
    index = controller.go_to_adjacent_chapter(-1)
    if index < 0:
        host._announce(NO_CHAPTERS)
        return
    _announce_chapter(host, index)


def _is_video(controller: Any) -> bool:
    """Whether what plays is a video (YouTube) rather than an episode or a book."""
    station = getattr(getattr(controller, "state", None), "station", None)
    if station is None:
        return False
    where = " ".join(
        str(getattr(station, name, "") or "") for name in ("homepage", "stream_url", "source")
    ).lower()
    return "youtu" in where


def _length_ms(controller: Any) -> int:
    try:
        return max(0, int(controller.duration_ms()))
    except Exception:  # noqa: BLE001 - nothing loaded, or no length yet
        return 0


def open_chapters(host: Any) -> None:
    """A list of this item's chapters; Enter jumps, Preview checks a mark.

    The uploader's chapters when the resolve captured some. Otherwise whatever
    already exists for the file -- its own chapter frames, or a list QUILL Cast
    worked out earlier and left in the shared cache. Radio works none out
    itself: see :mod:`quill.core.radio.chapter_lookup`.
    """
    if _refuse(host):
        return
    controller = _controller(host)
    chapters = controller.chapters()
    if not chapters:
        _discover(host, 0)
        return
    _show_chapters(host, chapters, chapter_discovery.snapshot(controller))


def _show_chapters(
    host: Any, chapters: list[Any], media: chapter_discovery.Media, found: str | None = None
) -> None:
    """Probe local preview support off the UI thread, only when opening the list."""
    from quill.ui.surface_lifetime import window_is_going

    if media.local is None:
        _display_list(host, chapters, media, found, None)
        return
    pending = getattr(host, "_radio_chapter_preview", None)
    if (
        pending
        and pending.media == media
        and not (pending.task and pending.task.future.cancelled())
    ):
        return
    pending = chapter_discovery.Request(media, 0)
    host._radio_chapter_preview = pending
    window = _parent(host)

    def prepare(**_kw: Any) -> Any:
        from quill.ui.media.chapter_preview import ChapterPreviewPlayer

        player = ChapterPreviewPlayer(media.local)
        return player if player.is_available else None

    def ready(_operation: str, preview: Any) -> None:
        if host._radio_chapter_preview is not pending:
            return
        host._radio_chapter_preview = None
        if window is not None and window_is_going(window):
            return
        controller = _controller(host)
        if chapter_discovery.snapshot(controller) == media and controller.is_seekable():
            _display_list(host, chapters, media, found, preview)

    pending.task = chapter_discovery.submit(
        host, prepare, ready, lambda op, _error: ready(op, None)
    )


def _display_list(
    host: Any, chapters: list[Any], media: chapter_discovery.Media, found: str | None, preview: Any
) -> None:
    from quill.core.podcasts.chapter_words import chapter_index_at
    from quill.ui.radio.chapter_list_dialog import ChapterListDialog

    controller = _controller(host)
    video = _is_video(controller)
    source_label = found or ("published by the uploader" if video else "published by the podcast")

    def jump(index: int) -> bool:
        if not 0 <= index < len(chapters) or chapter_discovery.snapshot(_controller(host)) != media:
            return False
        if found is None:
            return bool(controller.go_to_chapter(index))
        return bool(controller.seek_to(chapters[index].start_ms))

    dialog = ChapterListDialog(
        _parent(host),
        chapters=chapters,
        current_index=controller.current_chapter_index()
        if found is None
        else chapter_index_at(chapters, _position_ms(controller)),
        show_modal_dialog=lambda d, title: _show_modal(host, d, title),
        announce=host._announce,
        go_to_chapter=jump,
        transport_host=host,
        preview=preview,
        source_label=source_label,
        item_kind="video" if video else "episode",
        length_ms=_length_ms(controller),
    )
    dialog.show()


# Speed and Skip Silence live in bounded_speed_ui; re-exported so every caller and
# the key table keep importing them from here.
from quill.ui.radio.bounded_speed_ui import (  # noqa: E402
    SPEED_STEPS,  # noqa: F401
    reset_speed,  # noqa: F401
    set_speed,  # noqa: F401
    slow_down,  # noqa: F401
    speed_up,  # noqa: F401
    toggle_skip_silence,  # noqa: F401
)
