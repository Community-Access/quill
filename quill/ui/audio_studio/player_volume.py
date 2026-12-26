"""Volume, mute and duck for the book player panel.

Extracted from ``player_panel.py`` on 2026-09-28, when binding Up-means-more
on its two sliders took the panel over its GATE-11 ceiling. These methods
own one thing: the relationship between the Volume slider (the level the
listener chose, and what unmute restores to), the engine's actual volume
(zero while muted, lowered while ducked) and the two callbacks the host
frame watches. The slider itself is built in the panel, beside its F1 help.

Mixed into :class:`quill.ui.audio_studio.player_panel.PlayerPanel`, which
supplies ``_engine``, ``_volume``, ``_mute_btn``, ``_muted``,
``_pre_mute_volume``, ``_announce``, ``_on_mute_cb`` and ``_on_volume_cb``.

Since 1.0.0 it also owns Winamp's Shift+V, the fade-out stop
(:meth:`PlayerVolumeMixin.fade_out_and_stop`): a fade is the engine's volume
leaving the slider's for a moment, which is the same relationship.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.i18n import _


class PlayerVolumeMixin:
    _engine: Any
    _volume: wx.Slider
    _mute_btn: wx.Button
    _muted: bool
    _pre_mute_volume: int
    _duck_saved: int | None
    _on_mute_cb: Any
    _on_volume_cb: Any
    _mute_label: Any  # the host's Mute/Unmute wording (PlayerPanel's labels)

    def toggle_mute(self) -> None:
        """Flip mute; unmuting restores the pre-mute engine volume."""
        if self._engine is None:
            return
        if self._muted:
            self._muted = False
            self._engine.set_volume(self._pre_mute_volume)
            self._mute_btn.SetLabel(self._mute_label(False))
        else:
            self._pre_mute_volume = self._volume.GetValue()
            self._muted = True
            self._engine.set_volume(0)
            self._mute_btn.SetLabel(self._mute_label(True))
        self._announce(_("Muted") if self._muted else _("Unmuted"))
        if self._on_mute_cb is not None:
            self._on_mute_cb(self._muted)

    def volume(self) -> int:
        """The current volume (0-100)."""
        return int(self._volume.GetValue())

    def set_volume(self, percent: int) -> int:
        """Set the volume (0-100) and return what it ended up as.

        Moves the slider and then takes the *same* path a manual drag does,
        so the mute state, the engine and the on-volume callback all stay in
        step -- a keyboard volume change that only told the engine would
        leave the slider lying about the level, and the slider is what
        :meth:`toggle_mute` restores to.
        """
        self._volume.SetValue(max(0, min(100, int(percent))))
        self._on_volume(None)  # type: ignore[arg-type]
        return int(self._volume.GetValue())

    def duck(self, level_percent: int = 20) -> None:
        """Temporarily lower the *engine* volume for a spoken prompt.

        Leaves the slider (the user's chosen level) untouched so :meth:`unduck`
        restores exactly what was playing. Used while listening for a voice
        command so an earcon/announcement is clearly audible over the book
        without pausing or losing the user's place.
        """
        if self._engine is None or self._muted:
            # A muted player is already quieter than the duck level; raising
            # the engine to 20 percent would un-mute it behind the listener.
            return
        self._duck_saved = int(self._volume.GetValue())
        self._engine.set_volume(min(self._duck_saved, max(0, int(level_percent))))

    def unduck(self) -> None:
        """Restore the volume ducked by :meth:`duck` (respecting mute)."""
        if self._engine is None:
            return
        saved = getattr(self, "_duck_saved", None)
        if saved is None:
            return
        self._engine.set_volume(0 if self._muted else saved)
        self._duck_saved = None

    def _on_volume(self, _evt: wx.Event) -> None:
        if self._engine is not None:
            value = self._volume.GetValue()
            self._engine.set_volume(value)
            # A manual volume change exits the muted state (slider is the
            # source of truth for the level we restored to).
            if self._muted and value > 0:
                self._muted = False
                self._pre_mute_volume = value
                self._mute_btn.SetLabel(self._mute_label(False))
            if self._on_volume_cb is not None:
                self._on_volume_cb(value)

    # -- the engine's level alone (QUILL Player's crossfade) -------------------

    def set_engine_level(self, percent: int) -> bool:
        """Set only the engine's volume, leaving the listener's level alone.

        For a fade the host runs itself (QUILL Player's crossfade): the slider
        stays the saved level, so :meth:`restore_engine_level` puts it back.
        Does nothing while muted or during a Shift+V fade, which own the
        engine's level then. Returns True when the level was set.
        """
        if self._engine is None or self._muted or self.fading():
            return False
        self._engine.set_volume(max(0, min(100, int(percent))))
        return True

    def restore_engine_level(self) -> None:
        """Put the engine back to the listener's level (or silence, muted)."""
        if self._engine is not None and not self.fading():
            self._engine.set_volume(0 if self._muted else int(self._volume.GetValue()))

    # -- Shift+V: fade out, then stop ----------------------------------------

    def fade_out_and_stop(
        self, seconds: float, on_done: Callable[[], None], *, pause: bool = False
    ) -> bool:
        """Winamp's Shift+V: ramp the engine down over *seconds*, then stop.

        Only the engine's volume moves. The slider -- the listener's level,
        which is what is saved per book and what unmute restores -- is never
        touched, and once the player has stopped the engine goes back to it,
        so the next play starts where the listener left it. While the fade
        runs the engine is behind a :class:`_FadeGuard`: anything that plays,
        pauses, stops, seeks, loads or sets the volume ends the fade first
        and puts the level back, so no path can leave the player quiet.

        *on_done* runs once the player has stopped (at once when there was
        nothing to fade). *pause* pauses instead of stopping, keeping the
        place: the sleep timer's fade. Returns True when a fade started.
        """
        engine = self._engine
        if engine is None:
            return False
        if getattr(self, "_fade", None) is not None:
            return True  # already fading: a second Shift+V lets it finish
        if self._muted or seconds <= 0 or not engine.is_playing():
            self.pause() if pause else self.stop()  # type: ignore[attr-defined]
            on_done()
            return False
        from quill.core.media.fade import fade_interval_ms, fade_levels

        timer = wx.Timer(self)  # type: ignore[arg-type]
        self._fade = _Fade(engine, fade_levels(int(self._volume.GetValue())), on_done, timer)
        self._fade.pause = pause
        self._engine = _FadeGuard(engine, self.end_fade)
        self.Bind(wx.EVT_TIMER, lambda _e: self.fade_step(), timer)  # type: ignore[attr-defined]
        timer.Start(fade_interval_ms(seconds))
        return True

    def _bind_clocks(self, on_tick: Callable[[], None]) -> None:
        """Bind the position tick, and stop it and any fade when the panel dies.

        wx does not stop a timer whose owner is deleted: the next tick lands on
        freed memory. Closing the window stops them too, but a panel can be
        destroyed without its frame's close path (a test, a host that drops it).
        """
        self.Bind(wx.EVT_TIMER, lambda _e: on_tick(), self._timer)  # type: ignore[attr-defined]
        own_id = self.GetId()  # type: ignore[attr-defined]

        def on_destroy(event: Any) -> None:
            event.Skip()
            if event.GetId() == own_id:  # a child's destroy is not ours
                self.stop_clocks()

        self.Bind(wx.EVT_WINDOW_DESTROY, on_destroy)  # type: ignore[attr-defined]

    def stop_clocks(self) -> None:
        """Stop the position tick and drop any fade, touching no engine.

        For a panel going away: the engine is the host's to close, and the
        slider -- the saved level -- was never lowered by a fade.
        """
        self._timer.Stop()  # type: ignore[attr-defined]
        fade = getattr(self, "_fade", None)
        if fade is None:
            return
        self._fade = None
        fade.timer.Stop()
        self._engine = fade.engine

    def fade_step(self) -> None:
        """One step down; after the last, stop and restore the level."""
        fade = getattr(self, "_fade", None)
        if fade is None:
            return
        if fade.step < len(fade.levels):
            fade.engine.set_volume(fade.levels[fade.step])
            fade.step += 1
            if fade.step < len(fade.levels):
                return
        self.end_fade(stopped=True)
        fade.on_done()

    def fading(self) -> bool:
        """Whether a Shift+V fade is running."""
        return getattr(self, "_fade", None) is not None

    def end_fade(self, *, stopped: bool = False) -> None:
        """Stop fading now and put the engine back to the listener's level.

        *stopped* is the fade finishing: the engine stops first, so the
        restored level is never heard as a last loud moment.
        """
        fade = getattr(self, "_fade", None)
        if fade is None:
            return
        self._fade = None
        fade.timer.Stop()
        self.Unbind(wx.EVT_TIMER, source=fade.timer)  # type: ignore[attr-defined]
        self._engine = fade.engine
        if stopped:
            self.pause() if fade.pause else self.stop()  # type: ignore[attr-defined]
        fade.engine.set_volume(0 if self._muted else int(self._volume.GetValue()))


class _Fade:
    """One fade in progress: the real engine, its levels and where it is."""

    __slots__ = ("engine", "levels", "on_done", "pause", "step", "timer")

    def __init__(self, engine: Any, levels: list[int], on_done: Any, timer: Any) -> None:
        self.engine, self.levels, self.on_done, self.timer = engine, levels, on_done, timer
        self.step = 0
        self.pause = False


#: Engine calls that mean the listener did something else: each ends the fade.
_INTERRUPTS = frozenset({"play", "pause", "stop", "seek", "load", "set_volume"})


class _FadeGuard:
    """Stands in for the engine while a fade runs; see ``fade_out_and_stop``."""

    def __init__(self, engine: Any, end_fade: Callable[[], None]) -> None:
        self._guarded = engine
        self._end_fade = end_fade

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._guarded, name)
        if name not in _INTERRUPTS or not callable(attr):
            return attr

        def interrupted(*args: Any, **kwargs: Any) -> Any:
            self._end_fade()
            return attr(*args, **kwargs)

        return interrupted
