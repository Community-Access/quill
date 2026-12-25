"""QUILL Player's Deck settings: the steps, the crossfade, and what is spoken.

wx-free, so every value, label and curve is unit-tested without a window. The
Player keeps these in its own small settings file
(:data:`quill.ui.media.output_device_apps.MEDIA_PLAYER_PREFS`) under the names
:data:`quill.core.media.config.MEDIA_DEFAULTS` reserves; this module turns a
saved string back into a value, falling back to the default for anything it
does not recognise.

* **Steps.** How far Left and Right seek, how far Ctrl+Left and Ctrl+Right
  jump, and how much Up and Down change the volume.
* **Crossfade.** On libmpv the two tracks overlap: over the ending track's
  last seconds the next one starts beside it, the first fading out as the
  second fades in on an equal-power curve (:func:`equal_power_gains`, turned
  into mpv's cubic volume by :func:`mpv_level_for_gain`), so the sum stays
  as loud as either. Windows Media plays one item at a time, so there the
  nearest honest thing is a dip: the ending track fades out over its last
  seconds and the next one fades in over its first (:func:`fade_out_level`
  and :func:`fade_in_level`).
* **What is spoken.** One switch per kind of key result (:data:`SPOKEN_KINDS`).
  Every one starts on, because each is the only answer the key gives: the
  Deck has no value of its own for the screen reader to read back.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

__all__ = [
    "CROSSFADE_KEY",
    "CROSSFADE_MANUAL_KEY",
    "CROSSFADE_SECONDS_CHOICES",
    "CROSSFADE_SECONDS_KEY",
    "DEFAULT_CROSSFADE_SECONDS",
    "DEFAULT_LONG_JUMP_SECONDS",
    "DEFAULT_SEEK_STEP_SECONDS",
    "DEFAULT_VOLUME_STEP",
    "LONG_JUMP_CHOICES",
    "BALANCE_KEY",
    "LONG_JUMP_KEY",
    "MONO_KEY",
    "REVIEW_KEY",
    "SEEK_STEP_CHOICES",
    "SEEK_STEP_KEY",
    "SOUND_EFFECTS_KEY",
    "SPOKEN_KINDS",
    "VOLUME_STEP_CHOICES",
    "VOLUME_STEP_KEY",
    "SpokenKind",
    "choice_value",
    "equal_power_gains",
    "fade_in_level",
    "fade_out_level",
    "flag_value",
    "long_jump_label",
    "mpv_level_for_gain",
    "seconds_label",
    "spoken_key",
]

SEEK_STEP_KEY: Final = "media_seek_step_seconds"
LONG_JUMP_KEY: Final = "media_long_jump_seconds"
VOLUME_STEP_KEY: Final = "media_volume_step"
CROSSFADE_KEY: Final = "media_crossfade"
CROSSFADE_SECONDS_KEY: Final = "media_crossfade_seconds"
CROSSFADE_MANUAL_KEY: Final = "media_crossfade_manual"
#: Shift+R's review length, in seconds (quill.core.media.readouts.REVIEW_SECONDS).
REVIEW_KEY: Final = "media_review_seconds"
#: Balance, -100 (full left) to 100 (full right), and Mono, remembered.
BALANCE_KEY: Final = "media_balance"
MONO_KEY: Final = "media_mono"
#: Every sound effect's setting, as JSON (quill.core.media.sound_effects).
SOUND_EFFECTS_KEY: Final = "media_sound_effects"

#: Left and Right, in seconds.
SEEK_STEP_CHOICES: Final = (1, 2, 3, 5, 10, 15, 20, 30, 60)
DEFAULT_SEEK_STEP_SECONDS: Final = 5

#: Ctrl+Left and Ctrl+Right, in seconds.
LONG_JUMP_CHOICES: Final = (60, 120, 180, 300, 600, 900, 1800)
DEFAULT_LONG_JUMP_SECONDS: Final = 300

#: Up and Down, in percentage points of the volume.
VOLUME_STEP_CHOICES: Final = (1, 2, 3, 5, 10)
DEFAULT_VOLUME_STEP: Final = 5

#: How long the fade out and the fade in each take, in seconds.
CROSSFADE_SECONDS_CHOICES: Final = (1, 2, 3, 4, 5, 6, 8, 10, 12)
DEFAULT_CROSSFADE_SECONDS: Final = 4


@dataclass(frozen=True)
class SpokenKind:
    """One kind of key result a listener can silence."""

    kind: str  # the id the Player passes to its announcer
    label: str  # the Preferences check box
    help_text: str  # its F1 help


SPOKEN_KINDS: Final[tuple[SpokenKind, ...]] = (
    SpokenKind(
        "track",
        "Say the track name on B, Z and the next track",
        "Say the track name: when B, Z, Page Up or Page Down moves to another "
        "track, and when the next one starts by itself, its name is spoken. Off, "
        "the window title and the status bar still change; F6 reads them.",
    ),
    SpokenKind(
        "play",
        "Say Playing",
        "Say Playing: X, Space and C say Playing, or Playing from the start when "
        "X restarts the track. Off, they start playback silently.",
    ),
    SpokenKind(
        "pause",
        "Say Paused",
        "Say Paused: C and Space say Paused when they pause. Off, they pause silently.",
    ),
    SpokenKind(
        "stop",
        "Say Stopped",
        "Say Stopped: V and Shift+V say Stopped once playback has stopped. Off, "
        "they stop silently.",
    ),
    SpokenKind(
        "seek",
        "Say where Left and Right land",
        "Say where a seek lands: after Left, Right, Ctrl+Left or Ctrl+Right, "
        "the new position is spoken once, when you let go of the key. Off, "
        "seeking is silent; Enter on the Deck still says where you are.",
    ),
    SpokenKind(
        "jump",
        "Say where Home, End and the digits land",
        "Say where a jump lands: Home, End and the top-row digits say the new "
        "position. Off, they jump silently.",
    ),
    SpokenKind(
        "volume",
        "Say the volume",
        "Say the volume: Up and Down (and Ctrl+Up and Ctrl+Down) say the new "
        "volume, and nothing else. Off, the volume changes silently.",
    ),
    SpokenKind(
        "speed",
        "Say the speed",
        "Say the speed: the speed keys say the new speed. Off, they change it silently.",
    ),
    # The sound effects round (winamp.md part 4): one switch per new answer.
    SpokenKind(
        "night",
        "Say Night mode on or off",
        "Say Night mode on or off: Shift+N says Night mode on or Night mode off. "
        "Off, it changes silently; the Effects page's Night mode check box still "
        "shows which.",
    ),
    SpokenKind(
        "effects",
        "Say Effects off or on",
        "Say Effects off or on: Alt+Shift+0, which sets every effect aside to "
        "compare, says Effects off or Effects on. Off, it changes silently.",
    ),
    SpokenKind(
        "sound_loaded",
        "Say when remembered sound settings load",
        "Say when remembered sound settings load: opening a book, show or folder "
        "you remembered sound settings for says so, once, when they load. Off, "
        "they load silently.",
    ),
)

_KINDS: Final = frozenset(kind.kind for kind in SPOKEN_KINDS)


def spoken_key(kind: str) -> str:
    """The saved setting for one spoken kind: ``media_say_volume`` and so on."""
    if kind not in _KINDS:
        raise KeyError(kind)
    return f"media_say_{kind}"


def choice_value(raw: str, choices: tuple[int, ...], default: int) -> int:
    """A saved number back as one of *choices*, or *default*."""
    try:
        value = int(float(str(raw).strip()))
    except ValueError:
        return default
    return value if value in choices else default


def flag_value(raw: str, default: bool) -> bool:
    """A saved on or off back as a bool, or *default* when it is neither."""
    text = str(raw).strip().lower()
    if text in ("on", "true", "1"):
        return True
    if text in ("off", "false", "0"):
        return False
    return default


def seconds_label(seconds: int) -> str:
    """``1 second``, ``5 seconds``: how Preferences says a step."""
    return "1 second" if seconds == 1 else f"{seconds} seconds"


def long_jump_label(seconds: int) -> str:
    """``1 minute``, ``5 minutes``, ``30 minutes``."""
    minutes = seconds // 60
    return "1 minute" if minutes == 1 else f"{minutes} minutes"


def fade_out_level(level: int, *, remaining_ms: int, fade_ms: int) -> int:
    """The engine's volume with *remaining_ms* left of a track, fading over *fade_ms*.

    *level* (0 to 100) is the listener's own volume. Outside the fade it is
    returned as it is; inside, it falls in a straight line to 0 at the end.
    """
    level = max(0, min(100, int(level)))
    if fade_ms <= 0 or remaining_ms >= fade_ms:
        return level
    return round(level * max(0, remaining_ms) / fade_ms)


def fade_in_level(level: int, *, elapsed_ms: int, fade_ms: int) -> int:
    """The engine's volume *elapsed_ms* into a fade in of *fade_ms*, up to *level*."""
    level = max(0, min(100, int(level)))
    if fade_ms <= 0 or elapsed_ms >= fade_ms:
        return level
    return round(level * max(0, elapsed_ms) / fade_ms)


def equal_power_gains(elapsed_ms: int, overlap_ms: int) -> tuple[float, float]:
    """(outgoing, incoming) amplitude gains *elapsed_ms* into an overlap of *overlap_ms*.

    The equal-power crossfade: cos and sin of the same quarter turn, so their
    squares always sum to one and two unrelated tracks together are as loud
    as either alone -- a straight-line pair dips by 3 dB in the middle. Before
    the overlap it is (1, 0); once it is over, (0, 1).
    """
    import math

    if overlap_ms <= 0 or elapsed_ms >= overlap_ms:
        return 0.0, 1.0
    t = max(0, elapsed_ms) / overlap_ms
    return math.cos(t * math.pi / 2), math.sin(t * math.pi / 2)


def mpv_level_for_gain(level: int, gain: float) -> int:
    """The mpv volume that plays at *gain* times the listener's *level*.

    mpv's volume is cubic (amplitude = (volume / 100) cubed), so a gain is a
    cube root on the volume: half the amplitude is 79 percent of the level,
    not 50. Clamped to 0 to *level*.
    """
    level = max(0, min(100, int(level)))
    gain = max(0.0, min(1.0, float(gain)))
    return int(round(level * float(gain ** (1.0 / 3.0))))
