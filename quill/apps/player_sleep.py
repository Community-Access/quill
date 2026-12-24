"""QUILL Player's sleep timer: minutes, the end of the chapter or of the track.

Moved out of :mod:`quill.apps.player` when it grew (Winamp parity, part 2,
2026-12-23), and now:

* **It fades out** before it pauses, with the same fade as Shift+V, so you are
  not woken by a sudden stop. The pause keeps your place.
* **Custom minutes**, beside 15, 30, 45, 60 and 90.
* **End of this chapter** and **End of this track** are separate choices and say
  which they mean. End of chapter on an item with no chapters is refused in
  words rather than quietly meaning the track.
* **Its own key**, Alt+Shift+Z (Z for sleep), opens the choices in a list from
  anywhere in the window; Play > Sleep Timer has them as menu rows too.
* Alt+Shift+5 (or Alt+Shift+S) says how long is left (:meth:`_sleep_left_ms`).
"""

from __future__ import annotations

import time
from typing import Any

__all__ = ["SLEEP_CHOICES", "PlayerSleepMixin"]

#: Minutes, or one of the three special values, with what each is called.
OFF, END_OF_CHAPTER, END_OF_TRACK, CUSTOM = 0, -1, -2, -3
SLEEP_CHOICES: tuple[tuple[int, str], ...] = (
    (OFF, "Off"),
    (15, "15 minutes"),
    (30, "30 minutes"),
    (45, "45 minutes"),
    (60, "60 minutes"),
    (90, "90 minutes"),
    (END_OF_CHAPTER, "End of this chapter"),
    (END_OF_TRACK, "End of this track"),
    (CUSTOM, "Custom minutes..."),
)


class PlayerSleepMixin:
    """The sleep timer, its fade and its readout."""

    _announce: Any
    _player: Any
    frame: Any

    _sleep_deadline: float | None = None
    _sleep_eoc: bool = False
    _sleep_eoc_from: int = -1
    _sleep_eot: bool = False

    # -- setting it -----------------------------------------------------------

    def _on_set_sleep(self, event: Any) -> None:
        """A Play > Sleep Timer row."""
        self._set_sleep(self._sleep_minutes_by_id.get(event.GetId(), OFF))  # type: ignore[attr-defined]

    def _on_sleep_key(self, _event: Any = None) -> None:
        """Alt+Shift+Z: the choices in one list, the current one selected."""
        import wx

        labels = [label for _minutes, label in SLEEP_CHOICES]
        dialog = wx.SingleChoiceDialog(self.frame, "Pause playback after:", "Sleep Timer", labels)
        dialog.SetSelection(self._sleep_choice_index())
        try:
            if self._show_modal_dialog(dialog, "Sleep Timer") != wx.ID_OK:  # type: ignore[attr-defined]
                return
            minutes = SLEEP_CHOICES[dialog.GetSelection()][0]
        finally:
            dialog.Destroy()
        self._set_sleep(minutes)

    def _sleep_choice_index(self) -> int:
        if self._sleep_eoc:
            return 6
        if self._sleep_eot:
            return 7
        return 0 if self._sleep_deadline is None else len(SLEEP_CHOICES) - 1

    def _ask_custom_minutes(self) -> int:
        """Custom minutes: a number from 1 to 720, or 0 when cancelled."""
        import wx

        dialog = wx.TextEntryDialog(
            self.frame, "Pause playback after how many minutes? (1 to 720)", "Sleep Timer"
        )
        try:
            if self._show_modal_dialog(dialog, "Sleep Timer") != wx.ID_OK:  # type: ignore[attr-defined]
                return 0
            typed = dialog.GetValue().strip()
        finally:
            dialog.Destroy()
        if not typed.isdigit() or not 1 <= int(typed) <= 720:
            self._announce("Type a number of minutes from 1 to 720.")
            return 0
        return int(typed)

    def _set_sleep(self, minutes: int, *, speak: bool = True) -> None:
        if minutes == CUSTOM:
            minutes = self._ask_custom_minutes()
            if minutes <= 0:
                return
        self._sleep_clear()
        said = "Sleep timer off."
        if minutes == END_OF_CHAPTER:
            if not getattr(self, "_chapters", []):
                said = "This item has no chapters. Choose End of this track instead."
            else:
                self._sleep_eoc = True
                self._sleep_eoc_from = self._player.current_chapter_index()
                said = "Sleep at the end of this chapter."
        elif minutes == END_OF_TRACK:
            self._sleep_eot = True
            said = "Sleep at the end of this track."
        elif minutes > 0:
            self._sleep_timer.StartOnce(minutes * 60 * 1_000)  # type: ignore[attr-defined]
            self._sleep_deadline = time.monotonic() + minutes * 60
            said = f"Sleep timer set for {minutes} minutes."
        self._sync_sleep_menu(minutes)
        if speak:
            self._announce(said)

    def _sleep_clear(self) -> None:
        self._sleep_timer.Stop()  # type: ignore[attr-defined]
        self._sleep_deadline = None
        self._sleep_eoc = False
        self._sleep_eot = False

    def _sync_sleep_menu(self, minutes: int) -> None:
        ids = getattr(self, "_sleep_minutes_by_id", {})
        bar = self.frame.GetMenuBar()
        for item_id, value in ids.items():
            if value == minutes and bar is not None and minutes != CUSTOM:
                item = bar.FindItemById(item_id)
                if item is not None and item.IsCheckable():
                    item.Check(True)

    # -- what is left --------------------------------------------------------

    def _sleep_left_ms(self) -> int | None:
        if self._sleep_deadline is None:
            return None
        return max(0, int((self._sleep_deadline - time.monotonic()) * 1000))

    def _sleep_status(self) -> str:
        """The status bar's Sleep field."""
        if self._sleep_eoc:
            return "End of chapter"
        if self._sleep_eot:
            return "End of track"
        left = self._sleep_left_ms()
        if left is None:
            return "Off"
        return f"{max(1, round(left / 60_000))} min"

    # -- going to sleep -------------------------------------------------------

    def _on_sleep_fired(self) -> None:
        self._sleep_clear()
        self._sync_sleep_menu(OFF)
        self._sleep_now("Sleep timer: paused. Goodnight.")

    def _sleep_tick(self) -> None:
        """From the status tick: the end of the chapter, crossed."""
        if self._sleep_eoc and getattr(self, "_chapters", []):
            if self._player.current_chapter_index() > self._sleep_eoc_from:
                self._sleep_clear()
                self._sync_sleep_menu(OFF)
                self._sleep_now("End of chapter. Paused. Goodnight.")

    def _sleep_at_track_end(self) -> bool:
        """A track ended on its own: True when the sleep timer takes it from here."""
        if not self._sleep_eot:
            return False
        self._sleep_clear()
        self._sync_sleep_menu(OFF)
        self._save_resume()  # type: ignore[attr-defined]
        self._announce("End of track. Sleep timer: stopped. Goodnight.")
        return True

    def _sleep_now(self, said: str) -> None:
        """Fade out, as Shift+V does, then pause, keeping the place."""
        seconds = float(getattr(self, "_winamp_fade_seconds", lambda: 2.0)() or 2.0)

        finished: list[bool] = []

        def done() -> None:
            finished.append(True)
            self._save_resume()  # type: ignore[attr-defined]
            self._announce(said)

        self._player.fade_out_and_stop(max(1.0, seconds), done, pause=True)
        if not finished and not self._player.fading():
            self._player.pause()  # no engine to fade: pause at once
            done()

    # -- voice commands ("sleep in twenty", "sleep at the end of the chapter") --

    def voice_set_sleep(self, minutes: int) -> None:
        self._set_sleep(minutes if minutes > 0 else OFF, speak=False)

    def voice_sleep_eoc(self) -> None:
        self._set_sleep(END_OF_CHAPTER, speak=False)
