"""QUILL Player's verbosity: what each kind of announcement says at each level.

One table, in code (:data:`VERBOSITY_TABLE`), with a row for every kind of
thing the Player says. The levels are the family's
(:mod:`quill.core.announce.levels`): Minimal, Normal, Verbose.

The rules the table keeps, and the tests hold it to:

* **Normal is exactly what the Player said before verbosity existed**, which
  was already the minimal-correct, GATE-13-clean answer: what the app alone
  knows, never what the screen reader already says.
* **Minimal shortens; it never silences.** It drops the secondary detail -- the
  track number and the count, keeping the title; on a seek, the position
  without the length. Turning a kind off is what the "What the keys say" check
  boxes are for.
* **Verbose adds facts only the app knows**: the time left, the format, the
  chapter, how long the rest takes at this speed. Never a control's name, role,
  value or a window title, at any level.
* **Failures, refusals and readouts somebody asked for are the same at every
  level** (F6, Shift+F6, Enter on the Deck, Alt+Shift+T, a dialog's outcome).
  "Minimal" asks for less chatter, not for less help.

wx-free: :func:`shape` takes the Normal sentence the Player already built and
the facts it knows (:class:`PlayFacts`), and returns what to say.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

from quill.core.announce.levels import MINIMAL, VERBOSE, normalize_level
from quill.core.media import format_spoken

__all__ = [
    "SHAPED_KINDS",
    "VERBOSITY_KEY",
    "VERBOSITY_TABLE",
    "PlayFacts",
    "Shaped",
    "VerbosityRow",
    "shape",
]

#: The Player's setting, under the name the media config reserves.
VERBOSITY_KEY: Final = "media_verbosity"


@dataclass(frozen=True)
class VerbosityRow:
    """One kind of announcement, and what each level says for it."""

    kind: str
    minimal: str
    normal: str
    verbose: str


#: Every Player announcement, by kind. The first eleven are the key results
#: that go through ``_say`` and :func:`shape`; the rest are the same at every
#: level, and say why.
VERBOSITY_TABLE: Final[tuple[VerbosityRow, ...]] = (
    VerbosityRow(
        "track",
        "The title only: 'Bravo'.",
        "The title and where it sits: 'Bravo, track 2 of 3'.",
        "Normal, then the format: 'Bravo, track 2 of 3, MP3'.",
    ),
    VerbosityRow(
        "play",
        "'Playing'.",
        "'Playing', or 'Playing from the start'.",
        "Normal, then where: 'Playing, at 12 minutes of 1 hour'.",
    ),
    VerbosityRow("pause", "'Paused'.", "'Paused'.", "'Paused, 48 minutes left'."),
    VerbosityRow("stop", "'Stopped'.", "'Stopped'.", "'Stopped': there is nothing to add."),
    VerbosityRow(
        "seek",
        "The position only: '12 minutes', or '48 minutes left'.",
        "The position and the length: '12 minutes of 1 hour', or '48 minutes remaining'.",
        "Normal, then the chapter: '12 minutes of 1 hour, chapter 3 of 14'.",
    ),
    VerbosityRow(
        "jump",
        "The position only, keeping 'Start' and 'End'.",
        "'Start, 0 seconds of 1 hour', and so on.",
        "Normal, then the chapter.",
    ),
    VerbosityRow(
        "volume",
        "'Volume 50'.",
        "'Volume 50'.",
        "'Volume 50': a bare number would be ambiguous, and there is nothing to add.",
    ),
    VerbosityRow(
        "speed",
        "'Speed 1.5', and the engine's limit when it applies.",
        "'Speed 1.5.', and the engine's limit when it applies.",
        "Normal, then 'About 40 minutes left at this speed.'",
    ),
    VerbosityRow("night", "As Normal.", "Night mode on or off.", "As Normal."),
    VerbosityRow("effects", "As Normal.", "Effects on or off.", "As Normal."),
    VerbosityRow("sound_loaded", "As Normal.", "Your sound settings loaded.", "As Normal."),
    VerbosityRow(
        "chapter",
        "As Normal.",
        "The family's landing sentence: 'Chapter 12 of 14, The Return, 4 minutes long'.",
        "As Normal: the shared player panel says it, the same in QUILL and Studio.",
    ),
    VerbosityRow(
        "loaded",
        "As Normal.",
        "'Loaded: 14 chapters, 11:00:00', or 'Resuming where you left off, at ...'.",
        "As Normal.",
    ),
    VerbosityRow(
        "asked",
        "As Normal.",
        "A readout you asked for: F6, Shift+F6, Enter on the Deck, Alt+Shift+T, R and S.",
        "As Normal: you asked for exactly this.",
    ),
    VerbosityRow(
        "failure",
        "As Normal.",
        "A failure or a refusal: 'Nothing is playing.', 'Already at the last track.'",
        "As Normal: always said in full.",
    ),
    VerbosityRow(
        "outcome",
        "As Normal.",
        "What a command or a dialog did: 'Bookmark added at 3 minutes.'",
        "As Normal.",
    ),
)

#: The kinds :func:`shape` changes; every other kind is the same at every level.
SHAPED_KINDS: Final = frozenset({"track", "play", "pause", "seek", "jump", "speed"})


@dataclass(frozen=True)
class PlayFacts:
    """What the Player knows at the moment it speaks. Anything unknown is empty."""

    state: str = ""  # "Playing", "Paused" or "Stopped"
    position_ms: int = 0
    length_ms: int = 0
    speed: float = 1.0
    chapter_index: int = -1
    chapter_count: int = 0
    chapter_title: str = ""
    track_index: int = -1
    track_count: int = 0
    title: str = ""
    item_format: str = ""  # "MP3", "M4B"...


@dataclass(frozen=True)
class Shaped:
    """What to say, and the part of it Verbose added (for the braille line)."""

    speech: str
    extra: str = ""


_TRACK_OF = re.compile(r", track \d+ of \d+")
_REMAINING = re.compile(r"^(?P<lead>.*?)(?P<amount>[^,]+) remaining(?P<tail>\.?)$")
_OF_LENGTH = re.compile(r"^(?P<lead>.*) of [^,]+?(?P<tail>\.?)$")


def shape(kind: str, level: object, text: str, facts: PlayFacts | None = None) -> Shaped:
    """What the Player says for *kind* at *level*; *text* is the Normal sentence."""
    chosen = normalize_level(level)
    if kind not in SHAPED_KINDS or not text:
        return Shaped(text)
    if chosen == MINIMAL:
        return Shaped(_minimal(kind, text))
    if chosen == VERBOSE:
        extra = _verbose_extra(kind, facts or PlayFacts())
        if not extra:
            return Shaped(text)
        if kind == "speed":
            return Shaped(
                f"{text.rstrip()} {extra}" if text.endswith(".") else f"{text}. {extra}", extra
            )
        return Shaped(_join(text, extra), extra)
    return Shaped(text)


def _minimal(kind: str, text: str) -> str:
    if kind == "track":
        return _TRACK_OF.sub("", text)
    if kind in ("seek", "jump"):
        remaining = _REMAINING.match(text)
        if remaining:
            return f"{remaining['lead']}{remaining['amount']} left{remaining['tail']}"
        of_length = _OF_LENGTH.match(text)
        if of_length:
            return f"{of_length['lead']}{of_length['tail']}"
        return text
    if kind == "speed":
        first, dot, rest = text.partition(". ")
        return f"{first}. {rest}" if dot else text.rstrip(".")
    return text


def _verbose_extra(kind: str, facts: PlayFacts) -> str:
    length, position = max(0, facts.length_ms), max(0, facts.position_ms)
    left = max(0, length - position)
    if kind == "track":
        return facts.item_format
    if kind == "play" and length > 0:
        return f"at {format_spoken(position)} of {format_spoken(length)}"
    if kind == "pause" and length > 0:
        return f"{format_spoken(left)} left"
    if kind in ("seek", "jump") and facts.chapter_count > 0 and facts.chapter_index >= 0:
        return f"chapter {facts.chapter_index + 1} of {facts.chapter_count}"
    if kind == "speed" and length > 0 and facts.speed > 0:
        return f"About {format_spoken(int(left / facts.speed))} left at this speed."
    return ""


def _join(text: str, extra: str) -> str:
    """'Bravo, track 2 of 3' + 'MP3' -> 'Bravo, track 2 of 3, MP3' (a stop kept)."""
    if text.endswith("."):
        return f"{text[:-1]}, {extra}."
    return f"{text}, {extra}"
