"""QUILL Player's speed keys and Set Speed... (player.md 7).

The family's speed rules are shared and not re-implemented here: one press
moves by the listener's Speed Steps (:func:`quill.ui.speed_prefs.next_speed`),
Set Speed reads a number or a formula through the Calculator's evaluator
(:func:`quill.ui.speed_prefs.ask_speed`), and the speed is said the family's
way (:func:`quill.core.media.speed_scale.speed_phrase`). This mixin only joins
them to the Player's transport panel, which keeps the Speed choice showing the
speed actually playing (``PlayerSpeedMixin.play_at``).

The keys are QUILL Cast's and Quill Radio's: Ctrl+Shift+Up and Ctrl+Shift+Down
anywhere, Shift+Up and Shift+Down as an alias on the Deck, period and comma,
Backspace on the Deck for normal speed, and Set Speed... on Ctrl+Alt+Shift+Up.
"""

from __future__ import annotations

from typing import Any

from quill.apps.player_sound import PlayerSoundMixin

__all__ = ["PlayerSpeedKeysMixin"]


class PlayerSpeedKeysMixin(PlayerSoundMixin):
    """Mixed into :class:`quill.apps.player.QuillMediaPlayerFrame`."""

    _player: Any
    _announce: Any

    def _speed_say(self, applied: float, wanted: float | None = None) -> None:
        from quill.core.media.speed_scale import speed_phrase
        from quill.ui.speed_prefs import engine_limit_note

        engine = getattr(self._player, "_engine", None)
        note = engine_limit_note(engine, wanted or applied) if engine is not None else ""
        self._announce(f"{speed_phrase(applied)}.{note}")

    def _speed_ready(self) -> bool:
        if not self._player.has_media():
            self._announce("Nothing is playing.")
            return False
        return True

    def _speed_step(self, direction: int) -> None:
        """Ctrl+Shift+Up / Down, period / comma: one Speed Step faster or slower."""
        if not self._speed_ready():
            return
        from quill.ui.speed_prefs import next_speed

        current = self._player.current_speed()
        target = next_speed(current, direction)
        if abs(target - current) < 1e-9:
            self._announce(f"Already at {current:g} times speed.")
            return
        self._speed_say(self._player.play_at(target), target)

    def _speed_normal(self) -> None:
        """Backspace on the Deck: back to normal speed."""
        if not self._speed_ready():
            return
        if abs(self._player.current_speed() - 1.0) < 1e-9:
            self._announce("Already at normal speed.")
            return
        self._player.play_at(1.0)
        self._announce("Normal speed.")

    def _on_set_speed(self, _event: Any = None) -> None:
        """Sound > Set Speed... (Ctrl+Alt+Shift+Up): a speed or a formula."""
        if not self._speed_ready():
            return
        from quill.ui import speed_prefs

        shower = getattr(self, "_show_modal_dialog", None)
        chosen = speed_prefs.ask_speed(
            self,
            self._player.current_speed(),
            show=(lambda dialog: shower(dialog, "Set Speed")) if callable(shower) else None,
        )
        if chosen is None:
            return
        self._speed_say(self._player.play_at(chosen), chosen)
