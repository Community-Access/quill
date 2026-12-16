"""Stop and sleep ramps and the libmpv music controls for standalone Player."""

from __future__ import annotations

from time import monotonic
from typing import Any

from quill.apps.player_mix import PlayerMixMixin
from quill.core.media.player_transitions import FADE_SECONDS, GAIN_MODES, Fade, seconds_left

_LEVEL_NAMES = {"no": "Off", "track": "Track", "album": "Album"}


class PlayerTransitionsMixin(PlayerMixMixin):
    _fade: Fade | None = None
    _fade_call: Any = None
    _replay_gain = "no"
    _gain_rows: dict[str, Any]
    _sleep_eoc: bool = False
    _sleep_deadline: float
    _sleep_eoc_from: int = -1
    _player: Any

    def _music_menus(self, menu: Any) -> None:
        import wx

        gain = wx.Menu()
        self._gain_rows = {}
        for mode in GAIN_MODES:
            key = wx.NewIdRef()
            self._keep_menu_ids(key)
            self._gain_rows[mode] = gain.AppendRadioItem(key, "&" + _LEVEL_NAMES[mode])
            self.frame.Bind(wx.EVT_MENU, lambda _e, m=mode: self._choose_gain(m), id=key)
        menu.AppendSubMenu(gain, "ReplayG&ain")
        self._mix_menu(menu)

    def _start_music(self) -> None:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

        saved = read_device_pref(MEDIA_PLAYER_PREFS, "replay_gain")
        engine = self._player._engine
        self._replay_gain = saved if saved in GAIN_MODES else "no"
        if not self._music_option(engine, "replaygain", self._replay_gain):
            if self._replay_gain != "no":
                self._announce("ReplayGain is unavailable on this playback engine.")
            self._replay_gain = "no"
        self._gain_rows[self._replay_gain].Check(True)
        self._read_mix()

    @staticmethod
    def _music_option(engine: Any, key: str, value: str) -> bool:
        mpv = getattr(engine, "_mpv", None)
        if mpv is None:
            return False
        try:
            return mpv.set_str(key, value) >= 0
        except (OSError, RuntimeError):
            return False

    def _choose_gain(self, mode: str) -> None:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

        if mode not in GAIN_MODES or not self._music_option(
            self._player._engine, "replaygain", mode
        ):
            self._gain_rows[self._replay_gain].Check(True)
            self._announce("ReplayGain needs a compatible libmpv engine. Kept the old setting.")
            return
        self._replay_gain = mode
        self._gain_rows[mode].Check(True)
        saved = save_device_pref(MEDIA_PLAYER_PREFS, "replay_gain", mode)
        self._announce(
            f"ReplayGain {_LEVEL_NAMES[mode]}." + ("" if saved else " This session only.")
        )

    def _ramp_level(self) -> int:
        return 0 if self._player._muted else self._player.volume()

    def _cancel_fade(self) -> None:
        if self._fade_call is not None:
            self._fade_call.Stop()
            self._fade_call = None
        if self._fade is not None:
            self._fade = None
            if self._player._engine is not None:
                self._player._engine.set_volume(self._ramp_level())

    def _fade_to_stop(self) -> None:
        if not self._player.has_media() or not self._player.is_playing():
            self._winamp_stop()
            return
        self._begin_fade("stop", FADE_SECONDS)

    def _begin_fade(self, reason: str, seconds: float) -> None:
        if self._fade is not None and self._fade.reason == reason:
            return
        self._discard_mix()
        self._cancel_fade()
        now = monotonic()
        self._fade = Fade(reason, now, now + min(FADE_SECONDS, max(0, seconds)))
        self._fade_tick(self._fade)

    def _fade_tick(self, fade: Fade) -> None:
        import wx

        if self._fade is not fade:
            return
        self._fade_call = None
        player = self._player
        if not player.has_media() or not player.is_playing():
            self._cancel_fade()
            return
        now = monotonic()
        if fade.reason == "chapter":
            # Recompute after seeks or speed changes. Do not cut off a sentence
            # when a listener has moved backwards during the fade.
            left = self._chapter_seconds()
            if left is None or left > FADE_SECONDS:
                self._cancel_fade()
                return
            now = fade.finish - left
        player._engine.set_volume(fade.level(self._ramp_level(), now))
        if now >= fade.finish:
            self._finish_fade(fade.reason)
        else:
            self._fade_call = wx.CallLater(40, self._fade_tick, fade)

    def _finish_fade(self, reason: str) -> None:
        if self._fade_call is not None:
            self._fade_call.Stop()
            self._fade_call = None
        # Disarm before the panel callback. Restore the listener's volume only
        # after stop/pause; the last audio samples must remain quiet.
        faded = self._fade is not None
        self._fade = None
        try:
            if reason == "stop":
                self._winamp_stop()
            else:
                self._arm_sleep(0)
                self._player.pause()
                self._save_resume()
                self._announce(
                    "End of chapter. Paused. Goodnight."
                    if reason == "chapter"
                    else "Sleep timer: paused. Goodnight."
                )
        finally:
            if faded and self._player._engine is not None:
                self._player._engine.set_volume(self._ramp_level())

    def _chapter_seconds(self) -> float | None:
        player = self._player
        following = self._sleep_eoc_from + 1
        chapters = player._chapters
        end = chapters[following].start_ms if 0 <= following < len(chapters) else player.length_ms()
        if end <= 0:
            return None
        return seconds_left(end, player.playhead_ms(), player.current_speed())

    def _playback_clock(self) -> None:
        """Use the panel's existing timer to start the final two seconds."""
        if self._fade or not self._player.is_playing():
            return
        if not getattr(self, "_clip_preview", None):
            self._mix_clock()
        if self._sleep_eoc:
            left = self._chapter_seconds()
            if left is not None and left <= FADE_SECONDS:
                self._begin_fade("chapter", left)
        elif self._sleep_deadline:
            left = self._sleep_deadline - monotonic()
            if left <= FADE_SECONDS:
                self._begin_fade("sleep", left)

    def _on_sleep_fired(self) -> None:
        # Ignore an obsolete, already posted event after cancel or re-arm.
        if not self._sleep_deadline:
            return
        left = self._sleep_deadline - monotonic()
        if left > 0.05:
            self._sleep_timer.StartOnce(max(1, round(left * 1000)))
        else:
            self._finish_fade("sleep")

    def _transition_at_end(self) -> bool:
        self._discard_mix()
        if self._fade is not None:
            self._finish_fade(self._fade.reason)
            return True
        if self._sleep_eoc:
            self._finish_fade("chapter")
            return True
        return False
