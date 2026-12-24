"""QUILL Player's default volume: keep a level, and go back to it with one key.

* **Set Default Volume** (Sound menu, Ctrl+Alt+Shift+Home) keeps the volume you
  have now and says "Default volume set to 60 percent."
* **Return to Default Volume** (Sound menu, Ctrl+0) sets the volume to it and
  says "Volume 60 percent, your default." With none kept it goes to the
  starting volume, 100 percent, and says that no default is set yet.
* Preferences (Ctrl+,) has **Default volume** and **Start at my default
  volume** (off to start with) in its Volume box
  (:func:`preference_rows` and :func:`apply_preference_rows`).

The values and sentences are :mod:`quill.core.media.default_volume`'s. What
is said goes through ``_announce`` or ``_say``, so braille gets it too; the
return answers to the "Say the volume" switch, as every volume key does.
"""

from __future__ import annotations

from typing import Any

from quill.apps.player_transport import deck_pref, save_deck_pref
from quill.core.media import default_volume as dv
from quill.core.media.deck_settings import flag_value

__all__ = [
    "VOLUME_GROUP",
    "PlayerDefaultVolumeMixin",
    "apply_preference_rows",
    "kept_default_volume",
    "preference_rows",
]

#: The Preferences box the two rows sit in.
VOLUME_GROUP = "Volume"


def kept_default_volume() -> int | None:
    """The default volume saved for next time, or None when none is kept."""
    return dv.parse_default_volume(deck_pref(dv.DEFAULT_VOLUME_KEY))


def _start_at_default() -> bool:
    return flag_value(deck_pref(dv.START_AT_DEFAULT_KEY), False)


class PlayerDefaultVolumeMixin:
    """The two Sound menu rows, and the start-up level."""

    _player: Any
    _announce: Any

    def _on_set_default_volume(self) -> None:
        """Ctrl+Alt+Shift+Home: keep the volume you have now as your default."""
        percent = int(self._player.volume())
        save_deck_pref(dv.DEFAULT_VOLUME_KEY, str(percent))
        self._announce(dv.set_text(percent))

    def _on_return_to_default_volume(self) -> None:
        """Ctrl+0: back to the kept default, or to the starting volume."""
        kept = kept_default_volume()
        if kept is None:
            # Always said: the sentence is the only place that tells the
            # listener there is no default yet, and how to keep one.
            self._announce(dv.unset_text(self._player.set_volume(dv.STARTING_VOLUME)))
            return
        self._say("volume", dv.returned_text(self._player.set_volume(kept)))  # type: ignore[attr-defined]

    def _apply_start_volume(self) -> None:
        """At start-up: open at the default when Preferences asks to. Silent."""
        kept = kept_default_volume()
        if kept is not None and _start_at_default():
            self._player.set_volume(kept)


def preference_rows() -> tuple[Any, Any]:
    """The Default volume choice and the Start at my default volume check box."""
    from quill.ui.app_preferences_dialog import PreferenceCheckbox, PreferenceChoice

    kept = kept_default_volume()
    values = dv.choice_values(kept)
    choice = PreferenceChoice(
        "Default volume:",
        "Default volume: the level Return to Default Volume (Ctrl+0) goes back "
        "to. Set Default Volume (Ctrl+Alt+Shift+Home) keeps the volume you have "
        "instead. Not set, Ctrl+0 goes to the starting volume, 100 percent. "
        "Saved for next time.",
        [dv.choice_label(value) for value in values],
        values.index(dv.NOT_SET if kept is None else kept),
        group=VOLUME_GROUP,
        key="player.default_volume",
    )
    check = PreferenceCheckbox(
        "Start at my default volume",
        "Start at my default volume: the Player opens at your default volume "
        "rather than at 100 percent. Off to start with, and nothing happens "
        "while no default volume is set. Saved for next time.",
        _start_at_default(),
        group=VOLUME_GROUP,
        key="player.start_at_default_volume",
    )
    return choice, check


def apply_preference_rows(index: int, start_at_default: bool) -> None:
    """Save what Preferences chose, in :func:`preference_rows` order."""
    values = dv.choice_values(kept_default_volume())
    value = values[index] if 0 <= index < len(values) else dv.NOT_SET
    save_deck_pref(dv.DEFAULT_VOLUME_KEY, str(value))
    save_deck_pref(dv.START_AT_DEFAULT_KEY, "on" if start_at_default else "off")
