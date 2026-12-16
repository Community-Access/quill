"""Explicit Player listening choices, separate from Studio's book preferences."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from quill.core.media.player_playlist import item_path
from quill.core.media.player_sound import (
    AppliedSound,
    ListeningChoices,
    SoundChoice,
    pitch_filter,
)
from quill.core.media.speed_scale import QUICK_SPEEDS


class PlayerSoundMixin:
    _sound_state: ListeningChoices | None = None
    _playlist_sound = SoundChoice()
    _pitch = 0
    _saved_speed: float | None = None
    _saved_level: int | None = None
    _player: Any
    _announce: Any

    def _sound_menu(self, menu: Any) -> None:
        import wx

        def add(group: Any, label: str, action: Callable[[], None]) -> Any:
            key = wx.NewIdRef()
            row = group.Append(key, label)
            self._keep_menu_ids(key)
            self.frame.Bind(wx.EVT_MENU, lambda _e: action(), id=key)
            return row

        quick = wx.Menu()
        self._quick_rows = {}
        for i, rate in enumerate(QUICK_SPEEDS, 1):
            self._quick_rows[rate] = add(
                quick,
                f"&{i}. {rate:g} times\tCtrl+Alt+Shift+{i}",
                lambda r=rate: self._quick_speed(r),
            )
        add(quick, "All &Speeds\tCtrl+Alt+Shift+0", self._focus_rates)
        menu.AppendSubMenu(quick, "S&peed")
        pitch = wx.Menu()
        add(pitch, "One Semitone &Higher\tCtrl+Alt+Shift+Right", lambda: self._step_pitch(1))
        add(pitch, "One Semitone &Lower\tCtrl+Alt+Shift+Left", lambda: self._step_pitch(-1))
        add(pitch, "&Original Pitch\tCtrl+Alt+Shift+Down", lambda: self._step_pitch(0))
        self._pitch_menu = menu, menu.AppendSubMenu(pitch, "P&itch")
        memory = wx.Menu()
        add(
            memory,
            "Remember &Volume for This Item\tCtrl+Alt+Shift+V",
            lambda: self._remember_volume(True),
        )
        add(memory, "Forget Its Vol&ume\tCtrl+Alt+Shift+M", lambda: self._remember_volume(False))
        add(
            memory,
            "Remember &Speed for This Item\tCtrl+Alt+Shift+E",
            lambda: self._remember_rate("item"),
        )
        add(
            memory,
            "Forget &Its Speed\tCtrl+Alt+Shift+K",
            lambda: self._remember_rate("item", False),
        )
        memory.AppendSeparator()
        add(memory, "Remember Speed for This &Folder", lambda: self._remember_rate("folder"))
        add(memory, "Forget This F&older's Speed", lambda: self._remember_rate("folder", False))
        add(memory, "Remember Speed for This &Playlist", lambda: self._remember_rate("playlist"))
        add(memory, "Forget This P&laylist's Speed", lambda: self._remember_rate("playlist", False))
        add(memory, "Remember Speed for &Everything", lambda: self._remember_rate("everything"))
        add(memory, "Forget the &Default Speed", lambda: self._remember_rate("everything", False))
        menu.AppendSubMenu(memory, "&Remember")

    def _start_sound(self) -> None:
        from quill.core.audio_studio.book_prefs import load_prefs

        self._sound_state = self._list_library.sound
        self._legacy_levels = load_prefs(self._list_library.folder).entries
        self._saved_speed = None
        self._saved_level = None
        self._initial_level = self._player.volume()
        self._initial_speed = self._player.current_speed()
        self._sound_cache: dict[str, AppliedSound] = {}
        self._sound_members: set[str] = set()
        self._playlist_sound_changed()
        self._sync_sound_rows()
        if not self._player.supports_dsp():
            self._hide_pitch("Pitch needs libmpv with Rubber Band.")
        self._refresh_playlist()
        self._refresh_up_next()

    def _sync_sound_rows(self) -> None:
        self._player.refresh_rates()
        top = self._player.rate_limit()
        for speed, row in getattr(self, "_quick_rows", {}).items():
            row.Enable(speed <= top)
            row.SetHelp("" if speed <= top else f"This setup plays up to {top:g} times.")

    def _hide_pitch(self, reason: str) -> None:
        import wx

        pair = getattr(self, "_pitch_menu", None)
        if pair is None:
            return
        menu, row = pair
        self._pitch_menu = None
        menu.DestroyItem(row)
        menu.Append(wx.ID_ANY, reason).Enable(False)

    def _step_pitch(self, delta: int) -> None:
        if not self._speed_ready():
            return
        value = max(-12, min(12, self._pitch + delta)) if delta else 0
        if not self._send_dsp(self._dsp_panel.settings(), value):
            self._send_dsp(self._dsp_panel.settings(), self._pitch)
            reason = "Pitch needs libmpv with Rubber Band."
            self._hide_pitch(reason)
            self._announce(reason)
            return
        self._pitch = value
        self._announce(f"Pitch {value:+d} semitones." if value else "Original pitch.")

    def _send_dsp(self, settings: Any, pitch: int) -> bool:
        from quill.core.media import build_audio_filters

        filters = build_audio_filters(settings)
        if shifted := pitch_filter(pitch):
            filters.append(shifted)
        return self._player.apply_audio_filters(filters)

    def _quick_speed(self, rate: float) -> None:
        if self._speed_ready():
            self._speed_say(self._player.play_at(rate), rate)

    def _focus_rates(self) -> None:
        if self._speed_ready():
            self._player._rate.SetFocus()

    def _sound_path(self) -> str:
        active = getattr(self._player, "item", None)
        return active.path if active is not None else getattr(self, "_book_key", "")

    def _playlist_sound_changed(self) -> None:
        if self._sound_state is not None:
            self._sound_members = {item_path(item) for item in self._playlist}
            self._sound_cache.clear()

    def _row_sound(self, path: str) -> AppliedSound:
        if not path or self._sound_state is None:
            return AppliedSound()
        if path not in self._sound_cache:
            legacy = self._legacy_levels.get(path)
            row = self._playlist_sound if path in self._sound_members else None
            self._sound_cache[path] = self._sound_state.resolve(
                path, row, legacy=legacy.volume_percent if legacy else -1
            )
        return self._sound_cache[path]

    def _sound_for_load(self, path: str) -> Any:
        from quill.core.audio_studio.book_prefs import BookPrefs

        # Hold on to the listener's own levels across a run of overridden items.
        choice = self._row_sound(path)
        level = self._player.volume()
        if choice.volume is not None:
            if self._saved_level is None:
                self._saved_level = level
            level = choice.volume
        elif self._saved_level is not None:
            level, self._saved_level = self._saved_level, None
        self._initial_level = level
        return BookPrefs(volume_percent=level, muted=self._player._muted)

    def _sound_on_ready(self, path: str, *, editing: bool = False) -> None:
        speed = self._row_sound(path).speed
        if speed is not None:
            if self._saved_speed is None:
                self._saved_speed = self._initial_speed if editing else self._player.current_speed()
        elif self._saved_speed is not None:
            speed, self._saved_speed = self._saved_speed, None
        else:
            speed = self._player.current_speed()
        applied = self._player.play_at(speed)
        if not editing:
            self._initial_speed = applied
        if applied != speed:
            self._speed_say(applied, speed)

    def _store_sound(self, message: str) -> None:
        library = self._list_library
        try:
            library.save_sound(self._playlist_sound)
            if library.problem:
                message += " This change lasts only for this session."
        except OSError:
            message += " Could not save. Use Retry in Activity."
        self._sound_cache.clear()
        self._refresh_playlist()
        self._refresh_up_next()
        self._announce(message)

    def _remember_volume(self, remember: bool) -> None:
        if not self._speed_ready():
            return
        path = self._sound_path()
        level = self._player.volume() if remember else None
        if remember and self._saved_level is None:
            self._saved_level = self._initial_level
        self._sound_state.set_volume(path, level)
        if not remember:
            self._sound_cache.pop(path, None)
            self._player.apply_listening_volume(self._sound_for_load(path))
        self._store_sound(
            f"Remembered volume {level} for this item."
            if remember
            else "Forgot this item's volume."
        )

    def _remember_rate(self, scope: str, remember: bool = True) -> None:
        if self._speed_ready():
            self._set_choice_rate(
                self._sound_path(), scope, self._player.current_speed() if remember else None
            )

    def _set_choice_rate(self, path: str, scope: str, value: float | None) -> None:
        state = self._sound_state
        if not path or state is None:
            self._announce("Choose an item first.")
            return
        if scope == "playlist":
            if path not in self._sound_members:
                self._announce("Play a track from this playlist first.")
                return
            self._playlist_sound = replace(self._playlist_sound, speed=value)
        else:
            try:
                row = (
                    state.item(path)
                    if scope == "item"
                    else state.folder(path)
                    if scope == "folder"
                    else state.default
                )
                state.put(path, scope, replace(row, speed=value))
            except ValueError as exc:
                self._announce(str(exc))
                return
        self._sound_cache.clear()
        what = scope if scope == "everything" else f"this {scope}"
        message = (
            f"Remembered speed {value:g} for {what}."
            if value is not None
            else f"Forgot the speed for {what}."
        )
        if path == self._sound_path() and self._player.has_media():
            self._sound_on_ready(path, editing=True)
            source = self._row_sound(path).source
            if source and scope != source:
                message += f" Using the {source} speed."
        self._store_sound(message)

    def _set_row_speed(self, side: str, index: int) -> None:
        from quill.ui.speed_prefs import ask_speed

        path = (
            self._up_next.entries[index].path
            if side == "up_next"
            else item_path(self._playlist[index])
        )
        initial = self._row_sound(path).speed or self._player.current_speed()
        value = ask_speed(self, initial, show=lambda dlg: self._show_modal_dialog(dlg, "Set Speed"))
        if value is not None:
            self._set_choice_rate(path, "item", value)
