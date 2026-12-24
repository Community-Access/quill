"""QUILL Player's listening aids, from the Winamp screen reader scripts (part 2).

Each is a key, kept away from every chapter key (Ctrl+Alt+Left and Right, Alt+C
and Alt+X stay the chapters'), and each works all over the window except in
text, as the transport keys do:

* the shared readouts, review and jumps (:mod:`quill.ui.media.family_readouts`),
  answered here for the Player's own panel -- Alt+Shift+1, 2, 3 and 5 (and the
  JAWS scripts' Alt+Shift+T, R and S), Shift+R, Alt+Shift+J, Alt+J, and
  Alt+Shift+7, 8, 9 (and Ctrl+Alt+comma, period, slash) for the volume;
* **Ctrl+Alt+Down** goes to the playing track in the Playlist;
* a **stop marker**: Ctrl+V in the Playlist on a track other than the one
  playing stops playback when *that* track ends (Ctrl+V again there clears
  it), and **F12** (or X) continues with the next track after any stop;
* **"Track 3 of 12"**, in Where am I? and when B, Z or the next track moves on.

Everything said goes through ``_announce`` or ``_say`` (by kind, so the
"What the keys say" switches apply), and so to braille.
"""

from __future__ import annotations

from typing import Any

from quill.core.media import readouts
from quill.ui.media.family_readouts import FamilyReadoutsMixin

__all__ = ["PlayerListeningMixin"]


class PlayerListeningMixin(FamilyReadoutsMixin):
    """The family readouts for the Player's panel, plus its own aids."""

    _announce: Any
    _player: Any
    _playlist: list
    _playlist_index: int

    #: The Playlist row a stop marker sits on, or -1.
    _stop_marker_row: int = -1
    #: The row F12 (or X) plays after a stop-after or a marker, or -1.
    _continue_row: int = -1

    # -- the family hooks, for the Player's panel -------------------------------

    def _readout_controller(self) -> Any:
        return self._player

    def _readout_has_media(self) -> bool:
        return bool(self._player.has_media())

    def _readout_position_ms(self) -> int:
        return int(self._player.playhead_ms())

    def _readout_length_ms(self) -> int:
        return max(0, int(self._player.length_ms()))

    def _readout_seek_to(self, ms: int) -> None:
        self._player.seek_to(int(ms), announce=False)
        self._refresh_deck()  # type: ignore[attr-defined]

    def _readout_chapters(self) -> list[Any]:
        return list(getattr(self, "_chapters", []) or [])

    def _readout_set_volume(self, percent: int) -> str:
        return f"Volume {self._player.set_volume(int(percent))}"

    def _readout_title(self) -> str:
        """Alt+Shift+6: the title, and where it sits in the Playlist."""
        title = self._now_playing.GetValue()  # type: ignore[attr-defined]
        tracks = list(getattr(self, "_playlist", []) or [])
        row = int(getattr(self, "_playlist_index", -1))
        return readouts.with_track_of(title, row, len(tracks)) if row >= 0 else title

    def _readout_play_order(self) -> readouts.PlayOrder:
        queue = self._play_queue()  # type: ignore[attr-defined]
        eoc = bool(getattr(self, "_sleep_eoc", False))
        eot = bool(getattr(self, "_sleep_eot", False))
        return readouts.PlayOrder(
            shuffle=bool(queue.shuffle),
            repeat=str(queue.repeat),
            stop_after_current=bool(queue.stop_after_current),
            stop_marker=self._stop_marker_words(),
            sleep_left_ms=getattr(self, "_sleep_left_ms", lambda: None)(),
            sleep_at_end_of="this chapter" if eoc else ("this track" if eot else ""),
            volume=int(self._player.volume()),
            has_sleep=True,
        )

    def _review_seconds(self) -> int:
        from quill.apps.player_transport import deck_pref
        from quill.core.media.deck_settings import REVIEW_KEY, choice_value

        return choice_value(deck_pref(REVIEW_KEY), readouts.REVIEW_SECONDS, readouts.REVIEW_DEFAULT)

    def _family_resume(self) -> None:
        if not self._player.is_playing():
            self._player.play()

    # -- dispatch --------------------------------------------------------------

    def _run_winamp_action(self, action: str) -> None:
        from quill.ui.radio import winamp_keys as wk

        if self._run_family_readout(action):
            return
        own = {
            wk.ACTION_GO_TO_PLAYING: self._go_to_playing_track,
            wk.ACTION_CONTINUE: self._continue_after_stop,
            wk.ACTION_SLEEP: lambda: self._on_sleep_key(),  # type: ignore[attr-defined]
            wk.ACTION_EQ_SUMMARY: self._say_eq_summary,
        }
        handler = own.get(action)
        if handler is not None:
            handler()
            return
        if action == wk.ACTION_STOP_AFTER_CURRENT and self._marker_row_chosen() >= 0:
            self._toggle_stop_marker(self._marker_row_chosen())
            return
        if action == wk.ACTION_PLAY and self._continue_row >= 0 and not self._player.is_playing():
            self._continue_after_stop()
            return
        super()._run_winamp_action(action)  # type: ignore[misc]

    # -- the playing track, in the Playlist --------------------------------------

    def _go_to_playing_track(self) -> None:
        """Ctrl+Alt+Down: the Playlist, on the row that is playing.

        The reader says the row as focus lands on it, so nothing more is said
        -- except when there is no playing track to land on.
        """
        view = getattr(self, "_playlist_view", None)
        if view is None or not (0 <= self._playlist_index < len(self._playlist)):
            self._announce("Nothing in the Playlist is playing.")
            return
        visible = list(getattr(self, "_playlist_visible", range(len(self._playlist))))
        if self._playlist_index not in visible:
            self._announce("The playing track is hidden in this view.")
            return
        if not view.IsShown():
            self._set_playlist_shown(True)  # type: ignore[attr-defined]
        view.select_rows([visible.index(self._playlist_index)])
        view.SetFocus()

    # -- the stop marker, and continuing ---------------------------------------

    def _marker_row_chosen(self) -> int:
        """The Playlist row Ctrl+V means, when it means a marker; else -1.

        Only in the Playlist, and only on a row other than the one playing --
        on the playing row Ctrl+V keeps its meaning, stop after this track.
        """
        if not self._winamp_in_playlist():  # type: ignore[attr-defined]
            return -1
        view = self._playlist_view  # type: ignore[attr-defined]
        shown = view.GetFocusedItem()
        visible = list(getattr(self, "_playlist_visible", range(len(self._playlist))))
        if not 0 <= shown < len(visible):
            return -1
        row = visible[shown]
        if row == self._playlist_index and self._stop_marker_row != row:
            return -1
        return row

    def _toggle_stop_marker(self, row: int) -> None:
        if self._stop_marker_row == row:
            self._stop_marker_row = -1
            self._announce("Stop marker cleared.")
            return
        self._stop_marker_row = row
        self._announce(f"Stop marker {self._stop_marker_words()}. Playback stops when it ends.")

    def _stop_marker_words(self) -> str:
        row = self._stop_marker_row
        if not 0 <= row < len(self._playlist):
            return ""
        return f"after track {row + 1}, {self._playlist[row][0]}"

    def _stop_at_marker(self, finished_row: int) -> bool:
        """A track ended: True when it was the marked one, and playback stops."""
        if self._stop_marker_row < 0 or finished_row != self._stop_marker_row:
            return False
        words = self._stop_marker_words()
        self._stop_marker_row = -1
        self._continue_row = self._row_after(finished_row)
        self._announce(f"Stopped at the stop marker, {words}. F12 continues.")
        return True

    def _row_after(self, row: int) -> int:
        from quill.core.radio.play_queue import NO_ROW

        following = self._play_queue().next_row(row)  # type: ignore[attr-defined]
        return -1 if following == NO_ROW else int(following)

    def _continue_after_stop(self) -> None:
        """F12, or X after a stop: the track after the one that stopped."""
        row = self._continue_row
        if not 0 <= row < len(self._playlist):
            if self._player.has_media() and not self._player.is_playing():
                self._player.play()
                self._say("play", "Playing")  # type: ignore[attr-defined]
                return
            self._announce("There is nothing to continue with.")
            return
        self._continue_row = -1
        self._playlist_index = row
        title, payload = self._playlist[row]
        if self._play_payload(payload, title, autoplay=True):  # type: ignore[attr-defined]
            self._say("track", self._title_with_place(title, row))  # type: ignore[attr-defined]
        refresh = getattr(self, "_refresh_playlist", None)
        if callable(refresh):
            refresh()

    def _title_with_place(self, title: str, row: int) -> str:
        """ "Bravo, track 2 of 3", or the title alone for a single track."""
        return readouts.with_track_of(title, row, len(self._playlist))

    # -- balance and mono (Sound > Balance) ---------------------------------------

    def _balance_step(self, direction: int, *, fine: bool = False) -> None:
        """Ctrl+Alt+Shift+Left and Right: 10 percent towards that ear; with
        *fine* (Alt+Shift+Left and Right on the menu), 1 percent."""
        panel = getattr(self, "_dsp_panel", None)
        if panel is None:
            return
        said = panel.step_balance(direction * (1 if fine else readouts.BALANCE_STEP))
        if not panel.mono() and self._playing_is_mono():
            said += ". This recording is mono, so balance moves it only with Mono on"
        self._announce(said)

    def _balance_centre(self) -> None:
        """Ctrl+Alt+Shift+Down: both ears alike."""
        panel = getattr(self, "_dsp_panel", None)
        if panel is not None:
            self._announce(panel.centre_balance())

    def _mono_toggle(self) -> None:
        """Ctrl+Alt+Shift+M: Mono on or off, saying when it changes nothing."""
        panel = getattr(self, "_dsp_panel", None)
        if panel is None:
            return
        said = panel.toggle_mono()
        if panel.mono() and self._playing_is_mono():
            said += ". This recording is mono already, so it sounds the same."
        self._announce(said)

    def _playing_is_mono(self) -> bool:
        from quill.core.media.audio_facts import read_audio_facts

        path = getattr(self, "_book_path", None)
        if path is None:
            return False
        try:
            return bool(read_audio_facts(path).is_mono)
        except Exception:  # noqa: BLE001 - unknown is not mono
            return False

    def _restore_balance(self) -> None:
        """At start: the balance and Mono you left, put back silently."""
        from quill.apps.player_transport import deck_pref
        from quill.core.media.deck_settings import BALANCE_KEY, MONO_KEY, flag_value

        panel = getattr(self, "_dsp_panel", None)
        if panel is None:
            return
        try:
            balance = int(float(deck_pref(BALANCE_KEY) or 0))
        except ValueError:
            balance = 0
        panel.restore_balance(balance, flag_value(deck_pref(MONO_KEY), False))

    def _remember_balance(self, settings: Any) -> None:
        """Every DSP change: keep the balance and Mono for next time."""
        from quill.apps.player_transport import save_deck_pref
        from quill.core.media.deck_settings import BALANCE_KEY, MONO_KEY

        try:
            save_deck_pref(BALANCE_KEY, str(int(settings.balance)))
            save_deck_pref(MONO_KEY, "on" if settings.mono else "off")
        except Exception:  # noqa: BLE001 - not remembering is no reason to stop
            return

    # -- the equalizer, in words ----------------------------------------------

    def _say_eq_summary(self) -> None:
        """Ctrl+Shift+E: the preset and every band, from anywhere in the window."""
        panel = getattr(self, "_dsp_panel", None)
        if panel is None:
            return
        self._announce(panel.summary())
