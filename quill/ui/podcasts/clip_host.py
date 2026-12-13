"""Clips on Cast's frame: marking, previewing and making (Podcast PR 8).

Free functions over the host (the Cast app frame), so ``main_frame_podcasts``
only gains one-line delegates. The pure rules -- what ``[`` says, the range a
clip becomes -- are :mod:`quill.core.podcasts.clips`.

**Preview plays exactly what Save will write.** Both ask
:class:`~quill.core.podcasts.clips.ClipRender` for the range, so they cannot
disagree about the start or the padding. The fades are applied to the saved
file; the live preview plays the same padded range through the player, which
already carries the listener's Sound Enhancements.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import wx

from quill.core.media.timecode import format_timecode
from quill.core.podcasts import clips as cl

__all__ = [
    "PAD_MS",
    "FADE_MS",
    "Context",
    "context",
    "make_clip",
    "mark",
    "nudge_from_player",
    "play_edge",
    "preview",
    "render_for",
    "store",
    "stop_preview",
]

#: Padding either side and the fade length: the defaults until the settings page lands.
PAD_MS = 250
FADE_MS = 150
_EDGE_MS = 2000


@dataclass(slots=True)
class Context:
    host: Any
    controller: Any
    show: Any
    episode: Any

    @property
    def key(self) -> tuple[str, str]:
        return (str(self.show.id), str(self.episode.guid))

    def position(self) -> int:
        return int(self.controller.position_ms())

    def duration(self) -> int:
        return int(self.controller.length_ms())


def context(host: Any) -> Context | None:
    """The episode that is playing, or ``None`` (and the person is told)."""
    controller = getattr(host, "_podcast_controller", None)
    state = getattr(controller, "state", None)
    show = host._podcast_library.find_show(getattr(state, "show_id", "") or "")
    episode = show.find_episode(state.episode_guid or "") if show is not None else None
    if show is None or episode is None:
        host._announce("Nothing is playing to make a clip from.")
        return None
    return Context(host, controller, show, episode)


def store(host: Any) -> cl.ClipStore:
    existing = getattr(host, "_clip_store", None)
    if existing is None:
        from quill.core.paths import app_data_dir

        existing = cl.ClipStore(app_data_dir() / "podcast-clips.json")
        host._clip_store = existing
    return existing  # type: ignore[no-any-return]


def render_for(clip: cl.Clip, duration_ms: int = 0) -> cl.ClipRender:
    """The range and fades for *clip*: the one answer Preview, Save and Post all use."""
    return cl.ClipRender.of(clip, pad_ms=PAD_MS, fade_ms=FADE_MS, duration_ms=duration_ms)


def _marks(ctx: Context) -> cl.ClipMarks:
    table: dict[tuple[str, str], cl.ClipMarks] = ctx.host.__dict__.setdefault("_clip_marks", {})
    return table.setdefault(ctx.key, cl.ClipMarks())


# -- the keys ----------------------------------------------------------------------


def mark(host: Any, edge: str) -> None:
    """``[`` or ``]``: mark the start or the end at the playing position."""
    ctx = context(host)
    if ctx is None:
        return
    marks = _marks(ctx)
    said = (
        marks.mark_start(ctx.position(), ctx.duration())
        if edge == "start"
        else marks.mark_end(ctx.position(), ctx.duration())
    )
    host._announce(said)


def play_edge(host: Any, edge: str) -> None:
    """Shift+``[`` or Shift+``]``: hear the first two seconds, or the last two, of the clip."""
    ctx = context(host)
    if ctx is None:
        return
    marks = _marks(ctx)
    at = marks.start_ms if edge == "start" else marks.end_ms
    if at is None:
        host._announce(f"No clip {edge} is marked yet.")
        return
    first = at if edge == "start" else max(0, at - _EDGE_MS)
    _play_range(ctx, first, first + _EDGE_MS, loop=False, said="")


def nudge_from_player(host: Any, edge: str, delta_ms: int) -> None:
    """Alt+``[`` / Alt+``]`` (Shift for later): move a marked edge without the dialog."""
    ctx = context(host)
    if ctx is None:
        return
    marks = _marks(ctx)
    if marks.start_ms is None or marks.end_ms is None:
        host._announce("Mark both ends first with [ and ].")
        return
    clip = cl.Clip("", *ctx.key, "", marks.start_ms, marks.end_ms)
    moved, said = cl.nudge(clip, edge, delta_ms, ctx.duration())
    marks.start_ms, marks.end_ms = moved.start_ms, moved.end_ms
    host._announce(said)
    play_edge(host, edge)


# -- preview ------------------------------------------------------------------------


class _Preview:
    """The one running preview: plays the range, then returns to where you were."""

    def __init__(self, ctx: Context, render: cl.ClipRender, loop: bool, back_to: int) -> None:
        self.ctx, self.render, self.loop, self.back_to = ctx, render, loop, back_to
        self.timer = wx.Timer()
        self.timer.Bind(wx.EVT_TIMER, self._tick)

    def start(self) -> None:
        self.ctx.controller.seek(self.render.start_ms)
        if not self.ctx.controller.is_playing():
            self.ctx.controller.toggle_play_pause()
        if self.timer.Start(100) is False:
            self.finish("The clip preview could not start.")

    def _same_episode(self) -> bool:
        from quill.ui.podcasts.player_controller import PodcastPlayerState

        host = self.ctx.host
        if (
            getattr(host, "_cast_closing", False)
            or getattr(host, "_cast_closed", False)
            or host._podcast_controller is not self.ctx.controller
        ):
            return False
        state = self.ctx.controller.state
        if (state.show_id, state.episode_guid) != self.ctx.key:
            return False
        return getattr(state, "state", None) not in (
            PodcastPlayerState.STOPPED,
            PodcastPlayerState.ERROR,
        )

    def _tick(self, _event: Any) -> None:
        # EOF clears the episode ids and may advance to a different episode
        # before this timer fires. Never seek or pause the new player.
        if self.ctx.host._clip_preview is not self:
            return
        if not self._same_episode():
            self.release()
            return
        if self.ctx.position() < self.render.end_ms:
            return
        if self.loop:
            self.ctx.controller.seek(self.render.start_ms)
            return
        self.finish(f"End of clip, {cl.spoken_length(self.render.length_ms)}")

    def release(self) -> None:
        if self.ctx.host._clip_preview is self:
            self.ctx.host._clip_preview = None
        self.timer.Stop()
        self.timer.Unbind(wx.EVT_TIMER, handler=self._tick)

    def finish(self, said: str) -> None:
        if self.ctx.host._clip_preview is not self:
            return
        self.release()
        if not self._same_episode():
            return
        if self.ctx.controller.is_playing():
            self.ctx.controller.toggle_play_pause()
        self.ctx.controller.seek(self.back_to)
        if said:
            self.ctx.host._announce(said)


def _play_range(ctx: Context, start_ms: int, end_ms: int, *, loop: bool, said: str) -> None:
    stop_preview(ctx.host, quiet=True)
    back_to = ctx.position()
    first = max(0, start_ms)
    end = max(end_ms, first + cl.MIN_CLIP_MS)
    duration = ctx.duration()
    if duration > 0:
        end = min(end, duration)
        if first >= end:
            ctx.host._announce("There is no audio left at this position.")
            return
    render = cl.ClipRender(first, end, 0)
    running = _Preview(ctx, render, loop, back_to)
    ctx.host._clip_preview = running
    if said:
        ctx.host._announce(said)
    try:
        running.start()
    except Exception:
        running.release()
        raise


def preview(host: Any, clip: cl.Clip | None = None, *, loop: bool = False) -> None:
    """``\\`` plays what Save would write; again stops it. Shift+``\\`` loops it."""
    ctx = context(host)
    if ctx is None:
        return
    if getattr(host, "_clip_preview", None) is not None:
        stop_preview(host)
        return
    if clip is None:
        marks = _marks(ctx)
        if not marks.complete:
            host._announce("Mark a start with [ and an end with ] first.")
            return
        clip = cl.Clip("", *ctx.key, "", int(marks.start_ms or 0), int(marks.end_ms or 0))
    render = render_for(clip, ctx.duration())
    _play_range(
        ctx,
        render.start_ms,
        render.end_ms,
        loop=loop,
        said=f"{'Looping' if loop else 'Previewing'} the clip, {cl.spoken_length(clip.length_ms)}",
    )


def stop_preview(host: Any, *, quiet: bool = False) -> None:
    running = getattr(host, "_clip_preview", None)
    if running is not None:
        running.finish("" if quiet else "Preview stopped")


# -- making -------------------------------------------------------------------------


def make_clip(host: Any, edge: str = "start") -> cl.Clip | None:
    """Make Clip...: the Clip Editor, filled from the marks (or from around the place)."""
    from quill.ui.podcasts.clip_editor_dialog import edit_clip

    ctx = context(host)
    if ctx is None:
        return None
    marks = _marks(ctx)
    duration = ctx.duration()
    here = ctx.position()
    start = marks.start_ms if marks.start_ms is not None else max(0, here - 30_000)
    end = marks.end_ms if marks.end_ms is not None else max(start + cl.MIN_CLIP_MS, here)
    if duration > 0:
        end = min(end, duration)
    clip = cl.Clip(
        cl.new_id(), *ctx.key, f"{ctx.episode.title}, {format_timecode(start)}", start, end
    )
    edited = edit_clip(ctx, clip, edge=edge)
    if edited is None:
        return None
    store(host).add(edited)
    marks.clear()
    host._announce(f"Saved clip {edited.title}, {cl.spoken_length(edited.length_ms)}")
    return edited
