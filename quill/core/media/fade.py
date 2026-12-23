"""Winamp's Shift+V, stop with fade-out: the curve and the settings' values.

wx-free, so the shape of the fade is unit-tested without a window. The
Player's engines (libmpv and Windows Media) have no volume slide of their own,
unlike BASS's ``BASS_ChannelSlideAttribute``, so the panel ramps the engine's
volume itself on a timer (:mod:`quill.ui.audio_studio.player_volume`), down
these levels, and puts the listener's own level back once it has stopped.
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "DEFAULT_FADE_SECONDS",
    "FADE_SECONDS_CHOICES",
    "FADE_STEPS",
    "fade_interval_ms",
    "fade_levels",
    "fade_seconds_label",
]

#: How many volume steps a fade takes, however long it is.
FADE_STEPS: Final = 30

#: Preferences' choices for the fade's length, in seconds.
FADE_SECONDS_CHOICES: Final = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)

DEFAULT_FADE_SECONDS: Final = 2.0

#: The curve's exponent: above 1 the level falls faster at first, which the
#: ear hears as an even fade; a straight line seems to hang and then drop.
_CURVE: Final = 1.6


def fade_levels(start: int, steps: int = FADE_STEPS) -> list[int]:
    """The volume after each step, from *start* (0-100) down to exactly 0."""
    start = max(0, min(100, int(start)))
    steps = max(1, int(steps))
    levels = [round(start * (1 - step / steps) ** _CURVE) for step in range(1, steps + 1)]
    levels[-1] = 0
    return levels


def fade_interval_ms(seconds: float, steps: int = FADE_STEPS) -> int:
    """Milliseconds between steps, so *steps* of them take *seconds*."""
    return max(1, round(max(0.0, float(seconds)) * 1000 / max(1, int(steps))))


def fade_seconds_label(seconds: float) -> str:
    """``2 seconds``, ``half a second``, ``1.5 seconds``: as Preferences says it."""
    if seconds == 0.5:
        return "Half a second"
    if seconds == 1.0:
        return "1 second"
    text = f"{seconds:g}"
    return f"{text} seconds"
