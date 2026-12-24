"""The two sound keys every family player with a filter chain answers.

QUILL Player, Quill Radio's recordings player and QUILL Cast's Now Playing
resolve these from the shared map (:mod:`quill.ui.radio.winamp_keys`), and all
three run them here, so the key and the words are the same in each (winamp.md
part 4, "family-wide where it applies"):

* **Shift+N** turns Night mode on or off, and says "Night mode on" or "Night
  mode off";
* **Alt+Shift+0** sets every effect aside to compare -- zero effects -- and
  says "Effects off"; pressed again, "Effects on". The settings are kept.

The host's controller does the work through two methods, ``toggle_night_mode``
and ``toggle_effects_off``, each returning the new state, or None when this
player cannot apply effects to what is playing; the Player overrides the hooks
for its own Effects page. Everything said goes through ``_say`` by kind where
the host has one (QUILL Player's "What the keys say" switches), else
``_announce``, and so to braille (GATE-BRAILLE).
"""

from __future__ import annotations

from typing import Any

__all__ = ["FamilySoundMixin", "night_words", "effects_words"]


def night_words(on: bool) -> str:
    return "Night mode on" if on else "Night mode off"


def effects_words(off: bool) -> str:
    return "Effects off" if off else "Effects on"


class FamilySoundMixin:
    """Runs Shift+N and Alt+Shift+0 against a host's filter chain."""

    _announce: Any

    def _run_family_sound(self, action: str) -> bool:
        """Run *action* when it is one of these; False lets the host try it."""
        from quill.ui.radio import winamp_keys as wk

        if action == wk.ACTION_NIGHT_MODE:
            self._family_night_mode()
            return True
        if action == wk.ACTION_EFFECTS_OFF:
            self._family_effects_off()
            return True
        return False

    # -- hooks, with defaults for Radio's and Cast's controllers ---------------

    def _sound_controller(self) -> Any:
        probe = getattr(self, "_readout_controller", None)
        return probe() if callable(probe) else getattr(self, "_controller", None)

    def _sound_toggle_night(self) -> bool | None:
        """Night mode flipped: the new state, or None when it cannot apply."""
        toggle = getattr(self._sound_controller(), "toggle_night_mode", None)
        return toggle() if callable(toggle) else None

    def _sound_toggle_effects_off(self) -> bool | None:
        """Effects off flipped: True when now off, or None when it cannot apply."""
        toggle = getattr(self._sound_controller(), "toggle_effects_off", None)
        return toggle() if callable(toggle) else None

    def _sound_say(self, kind: str, text: str) -> None:
        say = getattr(self, "_say", None)
        if callable(say):
            say(kind, text)
        else:
            self._announce(text)

    # -- the keys ---------------------------------------------------------------

    def _family_night_mode(self) -> None:
        """Shift+N: Night mode on or off."""
        state = self._sound_toggle_night()
        if state is None:
            self._announce("Night mode needs the sound effects, which this player cannot use here.")
            return
        self._sound_say("night", night_words(state))

    def _family_effects_off(self) -> None:
        """Alt+Shift+0: every effect set aside to compare, or back on."""
        state = self._sound_toggle_effects_off()
        if state is None:
            self._announce("There are no sound effects here to turn off.")
            return
        self._sound_say("effects", effects_words(state))
