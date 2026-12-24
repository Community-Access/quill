"""QUILL Player's default volume: a level you keep, and the way back to it.

The owner asked for "a key to set a default volume and allow you to return to
it" (2026-12-24). Two keys and two Preferences rows, all reading and writing
the Player's own settings file
(:data:`quill.ui.media.output_device_apps.MEDIA_PLAYER_PREFS`) under the names
:data:`quill.core.media.config.MEDIA_DEFAULTS` reserves:

* **Set Default Volume** (Ctrl+Alt+Shift+Home) keeps the volume you have now.
* **Return to Default Volume** (Ctrl+0) puts the volume back to it. With none
  kept it goes to :data:`STARTING_VOLUME`, the level the Player opens at, and
  says that no default is set and which key sets one.
* **Default volume** in Preferences chooses one without the keys, and **Start
  at my default volume** (off to start with) opens the Player at it.

wx-free, so every value and sentence is unit-tested without a window. The
sentences live here so the keys, the menu rows and the tests say one thing.
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "DEFAULT_VOLUME_KEY",
    "NOT_SET",
    "RETURN_KEY",
    "SET_KEY",
    "START_AT_DEFAULT_KEY",
    "STARTING_VOLUME",
    "choice_values",
    "choice_label",
    "parse_default_volume",
    "returned_text",
    "set_text",
    "unset_text",
]

#: The kept level, 0 to 100; -1 (or nothing saved) means none is kept.
DEFAULT_VOLUME_KEY: Final = "media_default_volume"
#: Whether the Player opens at the kept level rather than at 100 percent.
START_AT_DEFAULT_KEY: Final = "media_start_at_default_volume"

#: What "no default volume" is saved as.
NOT_SET: Final = -1
#: The level the Player opens at when nothing else says otherwise.
STARTING_VOLUME: Final = 100

#: The keys, as the menu rows show them and the sentences name them. Ctrl+0
#: sits beside Ctrl+Up and Ctrl+Down, the volume keys, and is free in all three
#: players. Ctrl+Alt+Shift+Home is Quill Weather's Make This the Primary Place,
#: the same "keep this as mine" idea; Ctrl+Alt with a digit is not used, because
#: AltGr+0 types a character on many European layouts.
SET_KEY: Final = "Ctrl+Alt+Shift+Home"
RETURN_KEY: Final = "Ctrl+0"

#: Preferences' Default volume list: every 5 percent (a kept level off this
#: grid is added in its place by :func:`choice_values`).
_GRID: Final = tuple(range(5, 101, 5))


def parse_default_volume(raw: object) -> int | None:
    """A saved default volume back as 0 to 100, or None when none is kept."""
    try:
        value = int(float(str(raw).strip()))
    except ValueError:
        return None
    if value < 0:
        return None
    return min(100, value)


def set_text(percent: int) -> str:
    """What Set Default Volume says."""
    return f"Default volume set to {int(percent)} percent."


def returned_text(percent: int) -> str:
    """What Return to Default Volume says when a default is kept."""
    return f"Volume {int(percent)} percent, your default."


def unset_text(percent: int = STARTING_VOLUME) -> str:
    """What Return to Default Volume says when no default is kept yet."""
    return (
        f"Volume {int(percent)} percent, the starting volume. No default volume "
        f"is set yet; {SET_KEY} makes the volume you have your default."
    )


def choice_values(kept: int | None) -> list[int]:
    """Preferences' Default volume list as levels, :data:`NOT_SET` first."""
    values = [NOT_SET, *_GRID]
    if kept is not None and kept not in values:
        values.append(kept)
        values = [NOT_SET, *sorted(value for value in values if value != NOT_SET)]
    return values


def choice_label(value: int) -> str:
    """How Preferences names one level in that list."""
    if value == NOT_SET:
        return f"Not set (the Player starts at {STARTING_VOLUME} percent)"
    return f"{int(value)} percent"
