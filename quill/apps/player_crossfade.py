"""QUILL Player's crossfade between tracks: what the engine can honestly do.

**What it cannot do.** A true crossfade plays the end of one track and the
start of the next at the same time. The Player's engine plays one item at a
time -- libmpv through one player handle, or Windows Media without it -- so two
tracks never sound together, and a crossfade that pretended otherwise would be
a lie about what you hear.

**What it does instead** (Preferences, "Crossfade between tracks"): as a track
nears its end the volume slides down over the fade length, the next track
starts, and its volume slides back up over the same length. So the change is
a smooth dip rather than a cut. With "Crossfade when I skip with B or Z too",
a track you skip to fades in as well; the one you leave stops at once, because
you asked to move now.

Only the engine's level moves (:meth:`PlayerVolumeMixin.set_engine_level`):
the Volume slider -- your level, which is saved -- never does, and anything
that ends the fade early (a seek back out of the last seconds, Stop, a Shift+V
fade, mute) puts the engine back to it. Nothing here speaks.
"""

from __future__ import annotations

import time
from typing import Any

from quill.core.media import deck_settings as ds

__all__ = ["TICK_MS", "PlayerCrossfadeMixin"]

#: How often the fade steps: ten times a second is smooth to the ear.
TICK_MS = 100


class PlayerCrossfadeMixin:
    """Fades the end of a track out and the next one in, on the engine's level."""

    frame: Any
    _player: Any
    _playlist: list
    _playlist_index: int

    _crossfade_timer: Any = None
    #: A load is coming that should fade in: "auto" after a track ended,
    #: "manual" for a skip; "" for none.
    _fade_in_reason: str = ""
    #: Waiting for the new track to start playing before the fade in counts.
    _fade_in_waiting: bool = False
    _fade_in_since: float | None = None
    #: The engine's level is lowered (by either fade) and must be put back.
    _level_lowered: bool = False

    # -- the settings (read once, and again when Preferences saves) ---------

    _crossfade_config: tuple[bool, bool, int] | None = None

    def _reload_crossfade(self) -> None:
        """Read the three settings again: the clock asks ten times a second."""
        from quill.apps.player_transport import deck_pref

        seconds = ds.choice_value(
            deck_pref(ds.CROSSFADE_SECONDS_KEY),
            ds.CROSSFADE_SECONDS_CHOICES,
            ds.DEFAULT_CROSSFADE_SECONDS,
        )
        self._crossfade_config = (
            ds.flag_value(deck_pref(ds.CROSSFADE_KEY), False),
            ds.flag_value(deck_pref(ds.CROSSFADE_MANUAL_KEY), False),
            seconds * 1000,
        )

    def _crossfade_settings(self) -> tuple[bool, bool, int]:
        if self._crossfade_config is None:
            self._reload_crossfade()
        return self._crossfade_config  # type: ignore[return-value]

    def _crossfade_on(self) -> bool:
        return self._crossfade_settings()[0]

    def _crossfade_on_skips(self) -> bool:
        return self._crossfade_settings()[1]

    def _crossfade_ms(self) -> int:
        return self._crossfade_settings()[2]

    # -- the clock ----------------------------------------------------------

    def _start_crossfade_clock(self) -> None:
        import wx

        if self._crossfade_timer is not None:
            return
        self._crossfade_timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, lambda _e: self._crossfade_tick(), self._crossfade_timer)
        self._crossfade_timer.Start(TICK_MS)

    def _stop_crossfade_clock(self) -> None:
        timer = self._crossfade_timer
        if timer is not None:
            timer.Stop()

    # -- where the fades begin ------------------------------------------------

    def _after_track_finished(self) -> None:
        """A track ended by itself: the next one, if any, fades in."""
        self._fade_in_reason = "auto" if self._crossfade_on() else ""
        try:
            super()._after_track_finished()  # type: ignore[misc]
        finally:
            self._fade_in_reason = ""

    def _crossfade_after_load(self) -> None:
        """A track was just loaded to play: start it silent when it fades in."""
        reason = self._fade_in_reason or "manual"
        if not self._crossfade_on() or (reason == "manual" and not self._crossfade_on_skips()):
            self._end_fades()
            return
        if self._player.set_engine_level(0):
            self._level_lowered = True
            self._fade_in_waiting = True
            self._fade_in_since = None
            self._start_crossfade_clock()

    # -- each tick ------------------------------------------------------------

    def _crossfade_tick(self) -> None:
        """Move the engine's level one step along whichever fade is running."""
        try:
            self._crossfade_step(time.monotonic())
        except Exception:  # noqa: BLE001 - a fade must never break playback
            self._end_fades()

    def _crossfade_step(self, now: float) -> None:
        player = self._player
        if not self._crossfade_on():
            if self._level_lowered:
                self._end_fades()  # turned off mid-fade
            return
        if player.fading():
            self._end_fades()  # Shift+V owns the level now
            return
        if not player.has_media() or not player.is_playing():
            return  # loading, paused or stopped: hold the level where it is
        fade_ms = self._crossfade_ms()
        level = player.volume()
        if self._fade_in_waiting:
            self._fade_in_waiting = False
            self._fade_in_since = now
        if self._fade_in_since is not None:
            elapsed = int((now - self._fade_in_since) * 1000)
            player.set_engine_level(ds.fade_in_level(level, elapsed_ms=elapsed, fade_ms=fade_ms))
            if elapsed >= fade_ms:
                self._end_fades()
            return
        length = player.length_ms()
        remaining = length - player.playhead_ms()
        if length > 0 and remaining < fade_ms and self._crossfade_has_next():
            if player.set_engine_level(
                ds.fade_out_level(level, remaining_ms=remaining, fade_ms=fade_ms)
            ):
                self._level_lowered = True
        elif self._level_lowered:
            self._end_fades()  # a seek back out of the last seconds

    def _crossfade_has_next(self) -> bool:
        """Whether a next track will start when this one ends."""
        from quill.core.radio.play_queue import NO_ROW

        rows = list(getattr(self, "_playlist", []))
        queue = self._play_queue()  # type: ignore[attr-defined]
        if queue.stop_after_current:
            return False
        if queue.repeat != "off":
            return bool(rows)
        return len(rows) > 1 and queue.next_row(self._playlist_index) != NO_ROW

    def _end_fades(self) -> None:
        """No fade running: the engine back at the listener's level."""
        self._fade_in_waiting = False
        self._fade_in_since = None
        if self._level_lowered:
            self._level_lowered = False
            self._player.restore_engine_level()
