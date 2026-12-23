"""Winamp classic-skin playback keys for the QUILL Player (item 13).

The map itself lives in :mod:`quill.ui.radio.winamp_keys` and is deliberately
wx-free so a surface can adopt it without a second implementation. Quill Radio's
recordings list was the first, QUILL Cast the second
(:mod:`quill.ui.podcasts.winamp_mixin`), and the Media Player was the last
holdout -- which mattered, because it is the surface a Winamp user is *most*
likely to reach for: an audiobook player with a track list is a playlist
editor with a transport, which is exactly what the classic skin's main window
was.

The whole value of muscle memory is that it does not have to be relearned per
app, so the same ``Z X C V B``, the same arrow seeking, the same ``T`` /
``J`` / ``Ctrl+J`` / ``L`` answer here, with the same words spoken back.

Two meanings the Media Player gives the shared actions, both falling out of
what it plays rather than invented for it:

* **B / Z** step through the book's own track list (the chapter nodes that are
  separate files), because in an audiobook "next" means the next section.
  A book whose chapters are positions *inside one file* has no track list, so
  B and Z move by chapter instead -- the same intent against the other shape.
* **L (Open)** is Open File..., which is what Open means on a player whose
  content is files rather than a subscribed library.

Shift+V is stop-with-fade in Winamp, and since 2.0.0 the Player fades too
(the panel's ``fade_out_and_stop``). Radio's Recordings list and Cast still
stop cleanly: their volume setters save the listener's level, so a fade there
needs an engine-level ramp first.

**QUILL Player 2.0 (player.md sections 3 and 4).** The Deck answers the
shared map's Deck layer first (:func:`~quill.ui.radio.winamp_keys.resolve_player_action`):
Up and Down are volume there and only there, Home, End and the top-row digits
jump, Space plays and pauses, Enter says where you are. The numpad runs the
transport from the Deck and the Playlist. **X restarts** a short track, as in
Winamp, and says "Already playing" for a book, decided by the "Treat items
longer than N minutes as books" rule (player.md 16.4). **R, S and Ctrl+V**
are the shared :class:`~quill.core.radio.play_queue.PlayQueue` over the
Playlist: shuffle is a permutation, so Z goes back to what you just heard.
Radio and Cast never resolve the Deck layer, so their keys are unchanged.

The letters are only claimed when no text field has focus -- the trap #1263
hit. The Media Player has no search box today, but the Bookmarks page can grow
one, and a letter binding that eats what is being typed is not a bug worth
discovering later.
"""

from __future__ import annotations

from typing import Any

from quill.ui.radio.winamp_keys import normalize_player_key_code, resolve_player_action

#: Arrow-key seek steps, matching the other two surfaces exactly.
_SEEK_SMALL_MS = 5_000
_SEEK_LARGE_MS = 30_000

#: CB_SHOWDROPDOWN: a wx.Choice is a Windows combo box underneath.
_CB_SHOWDROPDOWN = 0x014F


def _show_drop_down(control: Any) -> None:
    """Open *control*'s list, as Alt+Down would have if the menu had not taken it."""
    popup = getattr(control, "Popup", None)
    if callable(popup):  # wx.ComboBox
        popup()
        return
    try:
        import ctypes

        ctypes.windll.user32.SendMessageW(int(control.GetHandle()), _CB_SHOWDROPDOWN, 1, 0)  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - not Windows, or no handle: F4 still opens it
        return


_VOLUME_STEP = 5


def _is_read_only_text(control: Any, wx: Any) -> bool:
    """A text control nothing can be typed into (Now Playing, File Info)."""
    text_ctrl = getattr(wx, "TextCtrl", None)
    if text_ctrl is None or not isinstance(control, text_ctrl):
        return False
    try:
        return not control.IsEditable()
    except Exception:  # noqa: BLE001 - a control that cannot say is treated as typing
        return False


class MediaWinampKeysMixin:
    """Winamp transport keys over the Media Player's track list."""

    # -- state the frame initialises -------------------------------------

    #: Whether T last chose "remaining" over "elapsed".
    _winamp_show_remaining: bool = False

    # -- dispatch ---------------------------------------------------------

    def _winamp_focus_is_text_entry(self) -> bool:
        """True when a text field has focus, so a letter must not be eaten.

        A *read-only* field is not one: nothing can be typed there, so a letter
        is a command. Now Playing and the getting-started line are read-only
        text, and with them counted as typing, L (Open) and every other Deck
        letter did nothing from them (owner report, 2026-12-23). Their arrows
        still move through the text (:meth:`_winamp_focus_takes_arrows`).
        """
        import wx

        try:
            focused = wx.Window.FindFocus()
        except Exception:  # noqa: BLE001 - no focus is not a text entry
            return False
        if focused is None:
            return False
        if _is_read_only_text(focused, wx):
            return False
        for name in ("TextCtrl", "ComboBox", "SearchCtrl", "SpinCtrl", "Choice"):
            control = getattr(wx, name, None)
            if control is not None and isinstance(focused, control):
                return True
        return False

    def _winamp_focus_takes_arrows(self) -> bool:
        """True when the focused control uses Left and Right itself (todo 48).

        The hook is on the frame, so it saw the Chapters tree's Left and Right
        first and seeked five seconds instead: a DAISY book's parts could not
        be collapsed or expanded from the keyboard at all. A tree (collapse,
        expand), a report list (columns), a slider (its own value: the volume
        slider turned the volume down by seeking backwards) and the notebook's
        page tabs keep their arrows, bare or with Shift; everywhere else the
        arrows still seek, as the guide says. Quill Cast fixed the same trap on
        2026-09-30 (``quill/ui/podcasts/winamp_mixin.py``).
        """
        import wx

        try:
            focused = wx.Window.FindFocus()
        except Exception:  # noqa: BLE001 - no focus needs no arrows
            return False
        if focused is None:
            return False
        if _is_read_only_text(focused, wx):
            return True  # the caret still reads the text, letter by letter
        for name in ("TreeCtrl", "TreeListCtrl", "ListCtrl", "Slider", "Notebook"):
            control = getattr(wx, name, None)
            if control is not None and isinstance(focused, control):
                return True
        return False

    def _winamp_on_deck(self) -> bool:
        """True when the Deck has focus (the frame says; a host without one never does)."""
        probe = getattr(self, "_deck_has_focus", None)
        return bool(probe()) if callable(probe) else False

    def _winamp_in_playlist(self) -> bool:
        probe = getattr(self, "_playlist_has_focus", None)
        return bool(probe()) if callable(probe) else False

    def _on_winamp_char_hook(self, event: Any) -> None:
        """The classic transport keys. Anything unmapped passes through."""
        import wx

        code = event.GetKeyCode()
        ctrl = bool(event.ControlDown())
        shift = bool(event.ShiftDown())
        alt = bool(event.AltDown())
        in_playlist = self._winamp_in_playlist()
        if in_playlist and not (ctrl or shift or alt) and code == getattr(wx, "WXK_ESCAPE", 27):
            self._focus_deck_from_list()  # Escape in the Playlist: back to the Deck
            return
        # Preferences > Winamp Keys first, then Winamp's classic keys beyond the
        # shared map (winamp_classic.py): Insert opens a folder outside the
        # Playlist, so these run before its guard.
        for name in ("_winamp_switch_key", "_winamp_classic_key"):
            hook = getattr(self, name, None)
            if callable(hook) and hook(code, ctrl=ctrl, shift=shift, alt=alt):
                return
        if (
            not in_playlist
            and self._winamp_playlist_key(code, ctrl=ctrl, shift=shift, alt=alt)
            # A drop-down counts as typing for the letters, but its Alt+Down
            # still has to reach it, so Alt never defers to the typing rule.
            and (alt or not self._winamp_focus_is_text_entry())
        ):
            # Delete, Insert and Alt+Up/Down are the Playlist's menu keys; this
            # hook runs before the menu's accelerators, so outside the Playlist
            # they never edit it behind the listener's back (rule 4).
            self._winamp_outside_playlist(alt=alt, down=code == getattr(wx, "WXK_DOWN", -1))
            return
        key = normalize_player_key_code(code, wx)
        if not key or self._winamp_focus_is_text_entry():
            event.Skip()
            return
        on_deck = self._winamp_on_deck()
        if (
            key in ("LEFT", "RIGHT")
            and not ctrl
            and not alt
            and not on_deck
            and self._winamp_focus_takes_arrows()
        ):
            event.Skip()  # the tree's collapse and expand, the slider's own step
            return
        # Ctrl+arrow volume predates the letter map and can never collide with
        # typing, so it is outside the opt-out.
        if ctrl and not shift and not alt and key in ("UP", "DOWN"):
            self._winamp_volume(up=key == "UP")
            return
        action = resolve_player_action(
            key, ctrl=ctrl, shift=shift, alt=alt, on_deck=on_deck, in_playlist=in_playlist
        )
        if action is None:
            event.Skip()
            return
        self._run_winamp_action(action)

    def _winamp_playlist_key(self, code: int, *, ctrl: bool, shift: bool, alt: bool) -> bool:
        """Delete, Insert, Shift+Insert, Alt+Up or Alt+Down, in a host with a Playlist."""
        import wx

        if getattr(self, "_playlist_view", None) is None or ctrl:
            return False
        if alt:
            return not shift and code in (getattr(wx, "WXK_UP", -1), getattr(wx, "WXK_DOWN", -1))
        if code == getattr(wx, "WXK_DELETE", -1):
            return not shift
        return code == getattr(wx, "WXK_INSERT", -1)

    def _winamp_outside_playlist(self, *, alt: bool, down: bool) -> None:
        """A Playlist key pressed elsewhere: give a drop-down its Alt+arrow back,
        and otherwise say where the key works rather than doing nothing."""
        import wx

        focused = wx.Window.FindFocus()
        if alt and isinstance(focused, (wx.Choice, wx.ComboBox)):
            if down:
                _show_drop_down(focused)
            return
        self._announce("That key works in the Playlist. Alt+E goes there.")

    def _focus_deck_from_list(self) -> None:
        focus = getattr(self, "_focus_deck", None)
        if callable(focus):
            focus()

    def _on_playlist_select_all(self) -> None:
        """Overridden by the Player's Playlist; nothing to select without one."""

    def _run_winamp_action(self, action: str) -> None:
        from quill.ui.radio import winamp_keys as wk

        handlers = {
            wk.ACTION_PLAY: self._winamp_play,
            wk.ACTION_PAUSE: self._winamp_pause,
            wk.ACTION_PLAY_PAUSE: self._winamp_pause,
            wk.ACTION_STOP: self._winamp_stop,
            wk.ACTION_STOP_FADE: self._winamp_stop_fade,
            wk.ACTION_NEXT: lambda: self._winamp_step(1),
            wk.ACTION_PREVIOUS: lambda: self._winamp_step(-1),
            wk.ACTION_BACK_10_TRACKS: lambda: self._winamp_step(-10),
            wk.ACTION_FORWARD_10_TRACKS: lambda: self._winamp_step(10),
            wk.ACTION_BACK_5: lambda: self._winamp_seek(-_SEEK_SMALL_MS),
            wk.ACTION_FORWARD_5: lambda: self._winamp_seek(_SEEK_SMALL_MS),
            wk.ACTION_BACK_30: lambda: self._winamp_seek(-_SEEK_LARGE_MS),
            wk.ACTION_FORWARD_30: lambda: self._winamp_seek(_SEEK_LARGE_MS),
            wk.ACTION_VOLUME_UP: lambda: self._winamp_volume(up=True),
            wk.ACTION_VOLUME_DOWN: lambda: self._winamp_volume(up=False),
            wk.ACTION_SHUFFLE: self._winamp_toggle_shuffle,
            wk.ACTION_REPEAT: self._winamp_cycle_repeat,
            wk.ACTION_STOP_AFTER_CURRENT: self._winamp_toggle_stop_after_current,
            wk.ACTION_TOGGLE_TIME: self._winamp_toggle_time,
            wk.ACTION_JUMP_TO_TIME: self._winamp_jump_to_time,
            wk.ACTION_JUMP_TO_FILE: self._winamp_jump_to_file,
            wk.ACTION_OPEN: self._winamp_open,
            wk.ACTION_OPEN_FOLDER: lambda: self._winamp_host_call("_on_open_folder", None),
            wk.ACTION_TOTAL_LENGTH: lambda: self._winamp_host_call("_deck_total_length"),
            wk.ACTION_TO_START: lambda: self._winamp_host_call("_deck_to_start"),
            wk.ACTION_TO_END: lambda: self._winamp_host_call("_deck_to_end"),
            wk.ACTION_WHERE_AM_I: lambda: self._winamp_host_call("_deck_where_am_i"),
            wk.ACTION_PREVIOUS_CHAPTER: lambda: self._winamp_host_call("_deck_chapter", -1),
            wk.ACTION_NEXT_CHAPTER: lambda: self._winamp_host_call("_deck_chapter", 1),
            wk.ACTION_SPEED_UP: lambda: self._winamp_host_call("_speed_step", 1),
            wk.ACTION_SPEED_DOWN: lambda: self._winamp_host_call("_speed_step", -1),
            wk.ACTION_SPEED_NORMAL: lambda: self._winamp_host_call("_speed_normal"),
        }
        if action.startswith(wk.ACTION_PERCENT_PREFIX):
            percent = int(action.removeprefix(wk.ACTION_PERCENT_PREFIX))
            self._winamp_host_call("_deck_percent", percent)
            return
        handler = handlers.get(action)
        if handler is not None:
            handler()

    def _winamp_host_call(self, name: str, *args: Any) -> None:
        """Run one of the Deck's commands, when this host has it."""
        method = getattr(self, name, None)
        if callable(method):
            method(*args)

    # -- the play order (R repeat, S shuffle, Ctrl+V), over the Playlist ----

    #: The shared play order, built on first use (:meth:`_play_queue`).
    _queue: Any = None

    def _order_prefs(self) -> tuple[bool, str]:
        """(shuffle, repeat) to start with; the Player reads them from its prefs."""
        return False, "off"

    def _save_order_prefs(self) -> None:
        """Remember shuffle and repeat; the Player writes them to its prefs."""

    def _play_queue(self) -> Any:
        from quill.core.radio.play_queue import PlayQueue

        if self._queue is None:
            shuffle, repeat = self._order_prefs()
            self._queue = PlayQueue(shuffle=shuffle, repeat=repeat)
        rows = range(len(self._playlist))
        if sorted(self._queue.order) != list(rows):
            self._queue.follow(rows)
        return self._queue

    def _winamp_toggle_shuffle(self) -> None:
        """S: shuffle on or off, as in Winamp. Shuffle is a permutation, so Z goes back."""
        queue = self._play_queue()
        on = queue.toggle_shuffle(range(len(self._playlist)))
        self._save_order_prefs()
        self._winamp_host_call("_sync_order_menu")
        self._announce("Shuffle on" if on else "Shuffle off")

    def _winamp_cycle_repeat(self) -> None:
        """R: repeat off, all, then this track, as in Winamp."""
        words = {"off": "Repeat off", "all": "Repeat all", "one": "Repeat this track"}
        mode = self._play_queue().cycle_repeat()
        self._save_order_prefs()
        self._winamp_host_call("_sync_order_menu")
        self._announce(words.get(mode, "Repeat off"))

    def _winamp_toggle_stop_after_current(self) -> None:
        """Ctrl+V: a one-shot that stops when this track ends, then clears itself."""
        on = self._play_queue().toggle_stop_after_current()
        self._winamp_host_call("_sync_order_menu")
        self._announce("Stop after this track" if on else "Stop after this track off")

    def _after_track_finished(self) -> None:
        """A track ended on its own: what plays next, by the shared order rules."""
        from quill.core.radio.play_queue import NO_ROW

        tracks = list(self._playlist)
        queue = self._play_queue()
        stopping = queue.stop_after_current
        if len(tracks) <= 1 and not stopping and queue.repeat == "off":
            return  # one file: the panel has already said it ended
        row = queue.row_after_finishing(self._playlist_index)
        if stopping:
            self._winamp_host_call("_sync_order_menu")  # the one-shot cleared itself
        if row == NO_ROW:
            if stopping:
                self._announce("Stopped after this track.")
            elif len(tracks) > 1:
                self._announce("End of playlist." if not self._is_whole_book() else "End of book.")
            return
        again = row == self._playlist_index
        self._playlist_index = row
        title, payload = tracks[row]
        # Repeat on one track goes round silently; "Next" would be untrue.
        if self._play_payload(payload, title, autoplay=True) and not again:
            self._announce(f"Next: {title}.")
        refresh = getattr(self, "_refresh_playlist", None)
        if callable(refresh):
            refresh()

    def _is_whole_book(self) -> bool:
        return bool(getattr(self, "_whole_book", False))

    # -- transport --------------------------------------------------------

    def _playing_a_book(self) -> bool:
        """Whether X should leave a playing item alone; the Player decides by
        length and kind (player.md 16.4). Without that rule, nothing restarts."""
        return True

    def _winamp_play(self) -> None:
        """X: play, or resume what is paused; while playing, restart a short
        track (Winamp) and leave a book alone ("Already playing")."""
        getattr(self._player, "end_fade", lambda: None)()  # X ends a Shift+V fade
        if not self._player.has_media():
            self._announce("Open a file or a folder first.")
            return
        if self._player.is_playing():
            if self._playing_a_book():
                self._announce("Already playing")
                return
            self._player.seek_to(0, announce=False)
            self._announce("Playing from the start")
            return
        self._player.play()
        self._announce("Playing")

    def _winamp_pause(self) -> None:
        """C: pause or unpause, and say which it was."""
        if not self._player.has_media():
            self._announce("Nothing is playing.")
            return
        was_playing = self._player.is_playing()
        self._player.toggle()
        self._announce("Paused" if was_playing else "Playing")

    def _winamp_stop(self) -> None:
        """V: stop -- or fade out first, when Preferences says V fades too."""
        if not self._player.has_media():
            self._announce("Nothing is playing.")
            return
        if self._winamp_fade_on_stop():
            self._winamp_stop_fade()
            return
        self._player.stop()
        self._announce("Stopped")

    def _winamp_stop_fade(self) -> None:
        """Shift+V: fade out, then stop, as in Winamp; "Stopped" once, at the end
        (the panel's ``fade_out_and_stop`` restores the volume; see there)."""
        if not self._player.has_media():
            self._announce("Nothing is playing.")
            return
        fade = getattr(self._player, "fade_out_and_stop", None)
        if not callable(fade):
            self._player.stop()
            self._announce("Stopped")
            return
        fade(self._winamp_fade_seconds(), lambda: self._announce("Stopped"))

    def _winamp_fade_seconds(self) -> float:
        """How long Shift+V fades; the Player reads Preferences."""
        from quill.core.media.fade import DEFAULT_FADE_SECONDS

        return DEFAULT_FADE_SECONDS

    def _winamp_fade_on_stop(self) -> bool:
        """Whether plain V fades too (Preferences; off unless chosen)."""
        return False

    def _winamp_open(self) -> None:
        """L: Open File... -- what Open means on a player of files."""
        self._on_open_file(None)

    def _winamp_step(self, direction: int) -> None:
        """B / Z: the next or previous track, or chapter for a single file.

        An audiobook that is one file per chapter has a real track list; one
        that is a single file with chapter marks has none, and stepping by
        chapter is the same intent against the other shape rather than a
        different feature. The steps follow the play order, so with shuffle on
        Z goes back to what was just heard. Numpad 1 and 3 step ten at a time,
        stopping at the end rather than refusing.
        """
        from quill.core.radio.play_queue import NO_ROW

        tracks = list(self._playlist)
        if len(tracks) <= 1:
            self._winamp_step_chapter(1 if direction > 0 else -1)
            return
        queue = self._play_queue()
        row = self._playlist_index
        for _ in range(abs(direction)):
            following = queue.next_row(row) if direction > 0 else queue.previous_row(row)
            if following == NO_ROW:
                break
            row = following
        if row == self._playlist_index or not (0 <= row < len(tracks)):
            self._announce(
                "Already at the last track." if direction > 0 else "Already at the first track."
            )
            return
        self._playlist_index = row
        title, payload = tracks[row]
        self._play_payload(payload, title, autoplay=True)
        self._announce(title)
        refresh = getattr(self, "_refresh_playlist", None)
        if callable(refresh):
            refresh()

    def _winamp_step_chapter(self, direction: int) -> None:
        if not self._chapters:
            self._announce("There is nothing to step through.")
            return
        if direction > 0:
            self._player.next_chapter()
        else:
            self._player.previous_chapter()

    def _winamp_seek(self, delta_ms: int) -> None:
        """Arrows: move along the timeline, and say where we landed -- once.

        A held arrow is a burst of nudges, and :class:`SeekCoalescer` answers
        it as one movement: the newest target reaches the engine a few times a
        second, repeats in between are dropped rather than queued, the end of
        the item stops the burst, and the landing is said once the key is let
        go (owner report, 2026-12-23: holding Right "hung until all the keys
        were processed").
        """
        if not self._player.has_media():
            self._announce("Nothing is playing.")
            return
        self._winamp_seeker().nudge(delta_ms)

    def _winamp_seeker(self) -> Any:
        seeker = getattr(self, "_seek_coalescer", None)
        if seeker is None:
            from quill.ui.media.seek_coalescer import SeekCoalescer

            player = self._player
            seeker = SeekCoalescer(
                position_ms=player.playhead_ms,
                length_ms=player.length_ms,
                # Said once, by the settle: the panel's own timestamp is off,
                # because this sentence (elapsed or remaining, as T chose) is
                # the one the person asked for.
                seek=lambda ms: player.seek_to(ms, announce=False),
                announce=lambda ms: self._announce(self._winamp_position_text(ms)),
            )
            self._seek_coalescer = seeker
        return seeker

    def _winamp_volume(self, *, up: bool) -> None:
        step = _VOLUME_STEP if up else -_VOLUME_STEP
        self._announce(f"Volume {self._player.set_volume(self._player.volume() + step)}")

    # -- position ---------------------------------------------------------

    def _winamp_toggle_time(self) -> None:
        """T: flip between elapsed and remaining, and say the new reading."""
        self._winamp_show_remaining = not self._winamp_show_remaining
        self._announce(self._winamp_position_text())

    def _winamp_position_text(self, position_ms: int | None = None) -> str:
        """Spoken as words, never as a clock face.

        ``1:05:00`` read aloud is a time of day; "1 hour 5 minutes" is a
        duration. Same rule as the chapter list and Cast's own announcements.
        *position_ms* is a seek's own target, which an engine still catching
        up may not report yet; without it, the playhead.
        """
        from quill.core.media import format_spoken

        if not self._player.has_media():
            return "Nothing is playing."
        position = self._player.playhead_ms() if position_ms is None else int(position_ms)
        length = self._player.length_ms()
        if self._winamp_show_remaining and length > 0:
            return f"{format_spoken(max(0, length - position))} remaining"
        if length > 0:
            return f"{format_spoken(position)} of {format_spoken(length)}"
        return format_spoken(position)

    def _winamp_jump_to_time(self) -> None:
        """Ctrl+J: the shared Go to Position dialog.

        The Media Player already had this on Ctrl+G, built to the desktop
        accessibility checklist (labelled H/M/S spin controls plus a timecode
        field). Ctrl+J is the Winamp muscle memory for the same thing, so it
        opens the same dialog rather than a second, lesser prompt.
        """
        self._on_go_to_position(None)

    def _winamp_jump_to_file(self) -> None:
        """J: type part of a title and land on the first track that matches."""
        import wx

        from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

        tracks = list(self._playlist)
        if not tracks:
            self._announce("There are no tracks to jump to.")
            return
        with wx.TextEntryDialog(
            self.frame,
            "Jump to which track? Type any part of its title.",
            "Jump to File",
        ) as dialog:
            apply_modal_ids(dialog)
            if show_modal_dialog(dialog, "Jump to File", announce=self._announce) != wx.ID_OK:
                return
            needle = dialog.GetValue().strip().casefold()
        if not needle:
            return
        for index, (title, payload) in enumerate(tracks):
            if needle in title.casefold():
                self._playlist_index = index
                self._play_payload(payload, title, autoplay=True)
                self._announce(title)
                return
        self._announce(f"No track matches {needle}.")


__all__ = ["MediaWinampKeysMixin"]
