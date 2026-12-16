"""Player's optional hand-off between two local songs. Never preview a web address."""

from __future__ import annotations

from pathlib import Path
from time import monotonic
from typing import Any

from quill.core.media.listening_item import ListeningItem
from quill.core.media.player_playlist import item_path
from quill.core.media.player_transitions import crossfade_seconds, overlap_levels, seconds_left


class PlayerMixMixin:
    _crossfade = 0
    _gapless = True
    _primed: Any = None
    _leaving: Any = None
    _mix_timer: Any = None
    _promoting = False
    _skipped_mix = ""
    _mix_since = 0.0
    _mix_window = 0.0
    _out_level = 0

    def _mix_menu(self, menu: Any) -> None:
        import wx

        enabled = wx.NewIdRef()
        self._keep_menu_ids(enabled)
        self._gapless_row = menu.AppendCheckItem(enabled, "&Gapless Audio")
        self.frame.Bind(wx.EVT_MENU, self._change_gapless, id=enabled)
        mix = wx.Menu()
        self._mix_options = {}
        for seconds in range(11):
            key = wx.NewIdRef()
            label = (
                "&Off"
                if not seconds
                else f"&{seconds % 10}. {seconds} second" + ("s" if seconds > 1 else "")
            )
            self._mix_options[seconds] = mix.AppendRadioItem(key, label)
            self._keep_menu_ids(key)
            self.frame.Bind(wx.EVT_MENU, lambda _e, n=seconds: self._change_mix(n), id=key)
        menu.AppendSubMenu(mix, "Cr&ossfade")

    def _read_mix(self) -> None:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

        self._gapless = read_device_pref(MEDIA_PLAYER_PREFS, "gapless_audio") != "no"
        saved = crossfade_seconds(read_device_pref(MEDIA_PLAYER_PREFS, "crossfade_seconds"))
        self._crossfade = saved if self._player.supports_dsp() else 0
        if not self._music_option(
            self._player._engine, "gapless-audio", "yes" if self._gapless else "no"
        ):
            if self._player.supports_dsp():
                self._announce("Gapless audio is unavailable on this engine.")
            self._gapless = False
        if getattr(self, "_gapless_row", None) is not None:
            self._gapless_row.Check(self._gapless)
            self._mix_options[self._crossfade].Check(True)

    def _change_gapless(self, _event: Any = None) -> None:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

        mode = "no" if self._gapless else "yes"
        if self._music_option(self._player._engine, "gapless-audio", mode):
            self._gapless = not self._gapless
            saved = save_device_pref(MEDIA_PLAYER_PREFS, "gapless_audio", mode)
            self._announce(
                ("Gapless audio on." if self._gapless else "Gapless audio off.")
                + ("" if saved else " This session only.")
            )
        else:
            self._announce("Gapless audio needs a compatible libmpv engine.")
        self._gapless_row.Check(self._gapless)

    def _change_mix(self, seconds: int) -> None:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

        if seconds and not self._player.supports_dsp():
            self._mix_options[0].Check(True)
            self._announce("Crossfade needs libmpv. Tracks will play in order.")
            return
        self._discard_mix()
        self._crossfade = crossfade_seconds(seconds)
        self._mix_options[self._crossfade].Check(True)
        saved = save_device_pref(MEDIA_PLAYER_PREFS, "crossfade_seconds", str(self._crossfade))
        message = (
            "Crossfade off."
            if not self._crossfade
            else f"Music crossfade {self._crossfade} second"
            + ("s." if self._crossfade != 1 else ".")
        )
        self._announce(message + ("" if saved else " This session only."))

    def _mix_candidate(self) -> str:
        """Peek without clearing Stop After Current or changing the shuffle order."""
        queue = self._play_queue()
        panel = self._player
        if (
            queue.stop_after_current
            or self._sleep_eoc
            or self._fade is not None
            or self._playing_a_book()
            or not panel.item
            or not panel.item.local
        ):
            return ""
        if self._up_next.entries:
            first = self._up_next.entries[0]
            path = first.path if not self._up_next_is_book(first) else ""
        else:
            if self._up_next_playing is None and queue.repeat == "one":
                return ""
            row = queue.next_row(self._playlist_index)
            path = item_path(self._playlist[row]) if 0 <= row < len(self._playlist) else ""
        from quill.core.media.playable_formats import PLAYABLE_SUFFIXES

        if (
            not path
            or Path(path).suffix.casefold() not in PLAYABLE_SUFFIXES
            or "://" in path
            or path.startswith(("\\\\", "//"))
            or path == panel.item.path
            or Path(path).suffix.casefold() in (".m4b", ".m3u8", ".cue", ".m3u")
            or path in getattr(self, "_cue_chapters", {})
            or self._part_of_book(path)
        ):
            return ""
        return path

    def _make_preload(self, path: str) -> Any:
        from quill.ui.media.player_preload import PreparedMusic

        return PreparedMusic(self._player, path)

    def _mix_clock(self) -> None:
        """Wait until the last few seconds. An unsuccessful preload leaves the queue alone."""
        if not self._crossfade or self._leaving is not None or self._promoting:
            return
        panel = self._player
        if not panel.has_media() or not panel.supports_dsp() or self._sleep_eoc:
            self._discard_mix()
            return
        seconds = seconds_left(panel.length_ms(), panel.playhead_ms(), panel.current_speed())
        imminent = self._sleep_deadline and self._sleep_deadline - monotonic() <= seconds
        if not 0 < seconds <= self._crossfade + 3 or imminent:
            self._discard_mix()
            return
        path = self._mix_candidate()
        if self._primed is not None and self._primed.path != path:
            self._discard_mix()
        if not path or path == self._skipped_mix:
            return
        if self._primed is None:
            try:
                if not Path(path).is_file() or self._read_chapters(Path(path)):
                    self._skipped_mix = path
                    return
                self._primed = self._make_preload(path)
                if not self._primed.prime():
                    self._skipped_mix = path
                    self._discard_mix()
            except (OSError, RuntimeError, ValueError):
                self._skipped_mix = path
                self._discard_mix()
            return
        upcoming = self._primed
        if upcoming.failed:
            self._skipped_mix = path
            self._discard_mix()
            return
        if not upcoming.duration or seconds > self._crossfade:
            return
        if upcoming.audio_device() != panel.output_device() or not Path(path).is_file():
            self._skipped_mix = path
            self._discard_mix()
            return
        song = ListeningItem(path, path)
        rate = self._row_sound(path).speed or self._saved_speed or panel.current_speed()
        if (
            song.is_book(upcoming.duration, self._book_minutes(), chapters=False)
            or seconds_left(upcoming.duration, 0, rate) <= seconds
        ):
            self._skipped_mix = path
            self._discard_mix()
            return
        self._promoting = True
        self._mix_window = seconds
        try:
            # One route for real starts: queue consumption and history still
            # happen after the panel receives its successful load callback.
            self._after_track_finished()
        finally:
            self._promoting = False
            if self._primed is not None:
                self._discard_mix()

    def _mix_for_load(self, panel: Any, path: str, chapters: list) -> None:
        upcoming = self._primed
        self._skipped_mix = ""
        if (
            not self._promoting
            or not upcoming
            or upcoming.path != path
            or chapters
            or panel.item.whole_book
            or panel.item.cue
            or upcoming.failed
            or panel.output_device() != upcoming.audio_device()
        ):
            self._discard_mix()
            return
        self._music_option(upcoming, "gapless-audio", "yes" if self._gapless else "no")
        self._music_option(upcoming, "replaygain", self._replay_gain)
        self._primed = None
        self._leaving = panel._engine
        self._out_level = self._ramp_level()
        # This engine no longer owns the playlist. Its EOF cannot advance it.
        self._leaving._on_finished = lambda: None
        self._leaving._on_error = lambda _message: None
        upcoming.adopt(panel)
        panel._engine = upcoming

    def _start_overlap(self) -> None:
        if self._leaving is not None:
            self._mix_since = monotonic()
            self._blend_tick(self._leaving)

    def _blend_tick(self, old: Any) -> None:
        import wx

        if old is not self._leaving:
            return
        self._mix_timer = None
        progress = (monotonic() - self._mix_since) / max(0.01, self._mix_window)
        if progress >= 1 or not self._player.is_playing():
            self._discard_mix()
            return
        outgoing, incoming = overlap_levels(progress)
        old.set_volume(0 if self._player._muted else round(self._out_level * outgoing))
        self._player._engine.blend(incoming)
        self._mix_timer = wx.CallLater(40, self._blend_tick, old)

    def _discard_mix(self) -> None:
        if self._mix_timer is not None:
            self._mix_timer.Stop()
            self._mix_timer = None
        if self._primed is None and self._leaving is None:
            return
        from quill.ui.media.player_preload import retire

        if self._primed is not None:
            staged, self._primed = self._primed, None
            retire(staged)
        if self._leaving is not None:
            old, self._leaving = self._leaving, None
            retire(old)
            self._player._engine.blend(1.0)
