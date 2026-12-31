"""QUILL Player's crossfade between tracks: the two really sound together.

**On libmpv: a true crossfade** (Preferences, "Crossfade between tracks").
When the playing track has the fade length left and another track follows,
the next track starts *beside* it: the panel is handed a second engine
(:mod:`quill.ui.audio_studio.engine_handoff`) that loads the next track with
every effect, the speed and the sound card carried over, while the first
engine keeps playing the end of the old one as the *tail*. From the moment
the new track is heard, the tail fades out and the new track fades in over
what is left of the old one, on the equal-power curve
(:func:`~quill.core.media.deck_settings.equal_power_gains`), so the blend is
as loud as either track alone. The tail is then closed. The Deck, the title
and the Playlist move to the new track as it starts, as Winamp's do.

**On Windows Media: a dip.** That engine plays one item at a time, so the
nearest honest thing is to fade the ending track out over its last seconds
and the next one in over its first. The help for the setting says so.

**With plugins on: mixed inside the plugin helper.** The helper is the audio
engine then, and it overlaps the two tracks itself, ahead of the plugin chain,
on the same curve (:mod:`quill.core.media.plugin_host.following`). This mixin
only stands aside: it neither dips the ending track nor fades the new one in
on top of the helper's mix.

**Never between chapters of one file**: a single file is a Playlist of one,
and nothing follows it to overlap with. Nor when the sleep timer or a stop
marker is to stop at this track's end -- the track plays out as it would.

With "Crossfade when I skip with B or Z too", a track you skip to fades in;
the one you leave stops at once (a running tail too), because you asked to
move now. Only engines' levels move (:meth:`PlayerVolumeMixin.set_engine_level`):
the Volume slider -- your level, which is saved -- never does, and anything
that ends a fade early (Stop, pause, a Shift+V fade, mute, turning crossfade
off) puts the engine back to it and closes the tail. Nothing here speaks.
"""

from __future__ import annotations

import time
from typing import Any

from quill.core.media import deck_settings as ds

__all__ = ["TICK_MS", "PlayerCrossfadeMixin"]

#: How often the fade steps: ten times a second is smooth to the ear.
TICK_MS = 100
#: The shortest overlap worth shaping; less than this and the tail just ends.
_MIN_OVERLAP_MS = 300


class PlayerCrossfadeMixin:
    """Overlaps the end of a track with the start of the next (or dips, on Windows Media)."""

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
    #: The running overlap: a Handoff whose tail plays the old track's end.
    _overlap: Any = None
    #: How long the overlap runs, fixed when the new track is first heard.
    _overlap_ms: int = 0
    #: Loads seen, so a handoff knows whether the next track really started.
    _crossfade_loads: int = 0
    #: The playlist row a handoff was refused for, so it is not retried each tick.
    _overlap_refused_row: int = -2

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
        self._crossfade_loads += 1
        self._overlap_refused_row = -2  # a new track may overlap its own end
        if getattr(getattr(self._player, "_engine", None), "carried_over", False):
            # The plugin helper is already playing it, joined or mixed in: no fade on top.
            self._end_overlap()
            self._end_fades()
            return
        reason = self._fade_in_reason or "manual"
        if reason == "manual":
            self._end_overlap()  # a skip: the track you leave stops at once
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
        """Move the engines' levels one step along whichever fade is running."""
        try:
            self._crossfade_step(time.monotonic())
        except Exception:  # noqa: BLE001 - a fade must never break playback
            self._end_overlap()
            self._end_fades()

    def _crossfade_step(self, now: float) -> None:
        player = self._player
        if getattr(player, "_checked_plan", None) is not None or getattr(
            player, "_checked_end_guard", False
        ):
            self._end_overlap()
            self._end_fades()
            return  # explicit checked chapter boundary wins over crossfade
        if not self._crossfade_on() or player.fading():
            # Turned off mid-fade, or Shift+V owns the level now.
            self._end_overlap()
            if self._level_lowered:
                self._end_fades()
            return
        if not player.has_media() or not player.is_playing():
            if player.has_media():
                self._end_overlap()  # paused or stopped: the tail goes too
            elif self._overlap is not None and not self._overlap.tail.is_playing():
                self._end_overlap()  # the old track ended before the new one loaded
            return  # loading, paused or stopped: hold the level where it is
        fade_ms = self._crossfade_ms()
        level = player.volume()
        if self._fade_in_waiting:
            self._fade_in_waiting = False
            self._fade_in_since = now
            if self._overlap is not None:
                self._overlap_ms = self._tail_remaining_ms(fade_ms)
        if self._fade_in_since is not None:
            self._fade_in_step(now, level, fade_ms)
            return
        length = player.length_ms()
        remaining = length - player.playhead_ms()
        if length > 0 and remaining < fade_ms and self._crossfade_has_next():
            if getattr(getattr(player, "_engine", None), "crossfade_cued", False):
                if self._level_lowered:
                    self._end_fades()
                return  # the plugin helper mixes the two tracks itself
            if self._begin_overlap():
                return
            if player.set_engine_level(
                ds.fade_out_level(level, remaining_ms=remaining, fade_ms=fade_ms)
            ):
                self._level_lowered = True
        elif self._level_lowered:
            self._end_fades()  # a seek back out of the last seconds

    def _fade_in_step(self, now: float, level: int, fade_ms: int) -> None:
        """The new track's fade in -- and, in an overlap, the old one's fade out."""
        elapsed = int((now - (self._fade_in_since or now)) * 1000)
        overlap = self._overlap
        if overlap is None:
            self._player.set_engine_level(
                ds.fade_in_level(level, elapsed_ms=elapsed, fade_ms=fade_ms)
            )
            if elapsed >= fade_ms:
                self._end_fades()
            return
        out_gain, in_gain = ds.equal_power_gains(elapsed, self._overlap_ms)
        self._player.set_engine_level(ds.mpv_level_for_gain(level, in_gain))
        overlap.tail.set_volume(ds.mpv_level_for_gain(level, out_gain))
        if elapsed >= self._overlap_ms or not overlap.tail.is_playing():
            self._end_overlap()
            self._end_fades()

    def _tail_remaining_ms(self, fade_ms: int) -> int:
        """What is left of the old track as the new one is first heard."""
        tail = self._overlap.tail
        try:
            left = int(tail.length_ms()) - int(tail.position_ms())
        except Exception:  # noqa: BLE001 - an engine that cannot say gets the setting
            left = fade_ms
        return max(_MIN_OVERLAP_MS, min(fade_ms, left))

    # -- the overlap ----------------------------------------------------------

    def _overlap_allowed(self) -> bool:
        """Whether this track's end may overlap the next one's start."""
        player = self._player
        recovery = getattr(player, "output_recovery", None)
        if recovery is not None and recovery.preferred:
            return False  # the selected-device guard must own the sole renderer
        if self._overlap is not None or self._overlap_refused_row == self._playlist_index:
            return False
        if getattr(player, "_muted", False) or player.fading():
            return False
        if getattr(self, "_sleep_eot", False):
            return False  # the sleep timer stops at this track's end
        return getattr(self, "_stop_marker_row", -1) != self._playlist_index

    def _begin_overlap(self) -> bool:
        """Start the next track beside this one. False when it cannot be done
        here (Windows Media, or the next track would not start): then the
        caller dips instead."""
        if not self._overlap_allowed():
            return False
        from quill.ui.audio_studio.engine_handoff import hand_off

        row = self._playlist_index
        handoff = hand_off(self._player)
        if handoff is None:
            self._overlap_refused_row = row
            return False
        self._overlap = handoff
        self._overlap_ms = 0
        loads = self._crossfade_loads
        try:
            self._after_track_finished()  # the next track, by the shared order rules
        finally:
            if self._crossfade_loads == loads:  # nothing started after all
                self._overlap = None
                handoff.undo()
                self._overlap_refused_row = row
        return self._overlap is not None

    def _end_overlap(self) -> None:
        """Close the tail, if one is playing. Safe to call when none is."""
        overlap, self._overlap = self._overlap, None
        self._overlap_ms = 0
        if overlap is not None:
            from quill.ui.audio_studio.engine_handoff import close_engine

            close_engine(overlap.tail)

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
