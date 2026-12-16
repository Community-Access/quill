"""Player navigation commands, listening-time reports and the F1 keyboard reference."""

from __future__ import annotations

import math
import time
from typing import Any

from quill.apps.player_transitions import PlayerTransitionsMixin
from quill.core.media.player_info import spoken_duration
from quill.core.media.player_navigation import SKIP_SECONDS, skip_seconds, step_skip, time_at_speed


class PlayerNavigationMixin(PlayerTransitionsMixin):
    _sleep_deadline: float = 0.0
    _skip_state: tuple[bool, int] | None = None
    _skip_control_key: tuple | None = None

    def _navigation_rows(self, menu: Any) -> None:
        import wx

        def add(label: str, callback: Any) -> None:
            ref = wx.NewIdRef()
            menu.Append(ref, label)
            self._keep_menu_ids(ref)
            self.frame.Bind(wx.EVT_MENU, lambda _e: callback(), id=ref)

        add("Go to the Chapter&s Page\tCtrl+Alt+H", lambda: self._show_page(0))
        add("&Where Am I?\tCtrl+Alt+W", self._deck_where_am_i)
        add("Time &Left at This Speed\tCtrl+Shift+T", self._say_time_at_speed)
        add("Skip B&ack\tCtrl+Left", lambda: self._chosen_skip(-1))
        add("Skip F&orward\tCtrl+Right", lambda: self._chosen_skip(1))
        amounts = wx.Menu()
        self._skip_choices = {}
        for letter, seconds in zip("1234567890A", SKIP_SECONDS, strict=True):
            key = wx.NewIdRef()
            item = amounts.AppendRadioItem(key, f"&{letter}. {spoken_duration(seconds * 1000)}")
            self._skip_choices[seconds] = item
            self._keep_menu_ids(key)
            self.frame.Bind(wx.EVT_MENU, lambda _e, s=seconds: self._choose_skip_seconds(s), id=key)
        menu.AppendSubMenu(amounts, "Sk&ip Amount")

    def _show_page(self, page: int) -> None:
        if self._compact:
            self._compact = False
            self._now_playing.Show()
            self._notebook.Show()
            self.frame.GetMenuBar().Check(int(self._view_toggle_ids["compact"]), False)
            self._main_panel.Layout()
        self._notebook.SetSelection(page)
        (self._chapter_tree if page == 0 else self._bookmarks_list).SetFocus()

    def _skip_category(self) -> bool:
        return bool(self._player.has_media() and self._playing_a_book())

    def _skip_amount(self) -> int:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

        book = self._skip_category()
        if self._skip_state is None or self._skip_state[0] != book:
            raw = read_device_pref(MEDIA_PLAYER_PREFS, "book_skip" if book else "music_skip")
            self._skip_state = (book, skip_seconds(raw, book=book))
        return self._skip_state[1]

    def _sync_skip_controls(self) -> None:
        """Change the buttons silently, once per change of item kind or setting."""
        key = (
            self._book_path,
            self._player.has_media(),
            self._player.length_ms(),
            bool(self._chapters),
            self._whole_book,
        )
        if self._skip_control_key == key:
            return
        self._skip_control_key = key
        seconds = self._skip_amount()
        self._player._skip_step_ms = seconds * 1000
        for name, direction, chord in (
            ("_rew_btn", "back", "Ctrl+Left"),
            ("_fwd_btn", "forward", "Ctrl+Right"),
        ):
            control = getattr(self._player, name, None)
            if control is not None:
                control.SetHelpText(
                    f"Skip {direction} {spoken_duration(seconds * 1000)}. {chord}. "
                    "Change the amount with Shift and the left or right bracket."
                )
        if getattr(self, "_skip_choices", None):
            self._skip_choices[seconds].Check(True)

    def _choose_skip_seconds(self, seconds: int) -> None:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

        book = self._skip_category()
        self._skip_state = (book, seconds)
        self._skip_control_key = None
        self._sync_skip_controls()
        saved = save_device_pref(
            MEDIA_PLAYER_PREFS, "book_skip" if book else "music_skip", str(seconds)
        )
        words = spoken_duration(seconds * 1000)
        kind = "books" if book else "music"
        self._announce(f"Skip {words} for {kind}." + ("" if saved else " This session only."))

    def _adjust_skip(self, direction: int) -> None:
        current = self._skip_amount()
        value = step_skip(current, direction)
        if value != current:
            self._choose_skip_seconds(value)
        else:
            edge = "shortest" if direction < 0 else "longest"
            self._announce(f"Already at the {edge} skip, {spoken_duration(current * 1000)}.")

    def _chosen_skip(self, direction: int) -> None:
        self._winamp_seek(direction * self._skip_amount() * 1000)

    def _arm_sleep(self, minutes: int) -> None:
        if self._fade is not None and self._fade.reason != "stop":
            self._cancel_fade()
        self._sleep_timer.Stop()
        self._sleep_deadline = 0.0
        self._sleep_eoc = minutes == -1
        if self._sleep_eoc:
            self._sleep_eoc_from = self._player.current_chapter_index()
        elif minutes > 0:
            self._sleep_deadline = time.monotonic() + minutes * 60
            self._sleep_timer.StartOnce(minutes * 60_000)
        for key, choice in getattr(self, "_sleep_minutes_by_id", {}).items():
            if minutes == choice:
                self.frame.GetMenuBar().Check(key, True)

    def _sleep_status(self) -> str:
        return "On" if self._sleep_timer.IsRunning() else "Off"

    def _sleep_seconds(self) -> int:
        if self._sleep_deadline and self._sleep_timer.IsRunning():
            return max(0, math.ceil(self._sleep_deadline - time.monotonic()))
        return 0

    def _say_time_at_speed(self) -> None:
        if not self._player.has_media():
            self._announce("Nothing is playing.")
            return
        self._announce(
            time_at_speed(
                self._player.playhead_ms(),
                self._player.length_ms(),
                self._player.current_speed(),
                sleep_seconds=self._sleep_seconds(),
                sleep_at_chapter=self._sleep_eoc,
            )
        )

    def _player_help(self) -> None:
        """Use the family help topics and give the second F1 to the keyboard reference."""
        import wx

        from quill.ui.app_context_help import topics_for
        from quill.ui.context_help import ContextHelpDialog

        surface, control = topics_for(self.frame, wx)
        # Let the help dialog close before giving focus to the reference.
        requested = False

        def request_reference(_section: Any = None) -> None:
            nonlocal requested
            requested = True

        dialog = ContextHelpDialog(
            self.frame,
            dialog_topic=surface,
            ctrl_topic=control,
            user_guide_opener=request_reference,
            guide_label="&Keyboard Reference (F1)",
        )

        def help_key(event: Any) -> None:
            if event.GetKeyCode() == wx.WXK_F1 and not event.GetModifiers():
                dialog.EndModal(wx.ID_HELP)
            else:
                event.Skip()

        dialog.Bind(wx.EVT_CHAR_HOOK, help_key)
        try:
            result = self._show_modal_dialog(dialog, "Context Help")
        finally:
            dialog.Destroy()
        if requested or result == wx.ID_HELP:
            self._on_winamp_keys()
