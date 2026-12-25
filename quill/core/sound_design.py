"""Earcons as data: what each cue is made of, and whether two can be told apart (#2587).

A person who cannot tell two sounds apart gets no feedback from either, and
nothing in the tree could say so: a cue was a block of synthesis code and a
comment about what it had been changed to avoid. This module writes the note
recipe down as data and compares every pair.

**The convention** (the family's, stated once):

* **rising** means something started or arrived;
* **falling** means something failed, stopped or was taken back;
* a **repeated** note means the app wants you.

**The comparison** (:func:`confusable`). Two cues fail together when all of
these hold: their **shape** is near-identical (the same contour of steps and
glides, the same kinds of sound, lengths within a third of each other), both
are **short**, both are **soft**, and they **start within seven semitones**.
Rhythm and timbre count as well as pitch: two ticks and a bell is not a bell.

The recipes are transcribed from the Ink pack's generator
(``scripts/gen_ink_sounds.py``) on 2026-12-25. This module generates nothing
and changes no pack; a custom pack's clips are its author's, and are not
judged here.

The idea of note recipes as data with a pairwise test is Kelly Ford's
(``dev-notes/sound-design.md`` and the app-kit's ``test_sound_design.py``,
MIT), re-implemented here.

wx-free and strict-typed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = [
    "FALLING",
    "KNOWN_CLOSE",
    "LEVEL",
    "MIXED",
    "RECIPES",
    "REPEATED",
    "RISING",
    "SHORT_MS",
    "SOFT_LEVEL",
    "START_SEMITONES",
    "Part",
    "Recipe",
    "confusable",
    "confusable_pairs",
    "contour",
    "direction",
    "recipe_for",
    "semitones",
]

RISING = "rising"
FALLING = "falling"
REPEATED = "repeated"
LEVEL = "level"
MIXED = "mixed"

#: A cue this long or shorter is short: it is over before the ear has settled.
SHORT_MS = 350.0
#: A cue at this level or below is soft (the generator's ``vol``, 0 to 1).
SOFT_LEVEL = 0.6
#: Two cues that start this close in pitch start "on the same note" to the ear.
START_SEMITONES = 7.0
#: Lengths within this fraction of the longer one count as the same length.
_LENGTH_TOLERANCE = 1 / 3
#: Less than this many semitones between two notes is the same note.
_SAME_NOTE = 0.5

TONE = "tone"
BELL = "bell"
TICK = "tick"
GLIDE = "glide"
BUZZ = "buzz"
GAP = "gap"


@dataclass(frozen=True)
class Part:
    """One piece of a cue: a sound of a kind at a pitch for a time, or a gap."""

    kind: str
    hz: float = 0.0
    ms: float = 0.0
    #: Where a glide ends. Zero for everything else.
    to_hz: float = 0.0


@dataclass(frozen=True)
class Recipe:
    """One event's cue: what it means, what it is made of, how loud it is."""

    event: str
    family: str
    meaning: str
    parts: tuple[Part, ...]
    level: float
    #: What its shape was chosen, or changed, to avoid.
    avoids: str = ""

    @property
    def sounding(self) -> tuple[Part, ...]:
        return tuple(part for part in self.parts if part.kind != GAP)

    @property
    def duration_ms(self) -> float:
        return sum(part.ms for part in self.parts)

    @property
    def start_hz(self) -> float:
        sounding = self.sounding
        return sounding[0].hz if sounding else 0.0

    def notes_text(self) -> str:
        """The recipe as words, for the design table."""
        words = []
        for part in self.parts:
            if part.kind == GAP:
                words.append(f"gap {part.ms:g} ms")
            elif part.kind == GLIDE:
                words.append(f"glide {part.hz:g} to {part.to_hz:g} Hz, {part.ms:g} ms")
            else:
                words.append(f"{part.kind} {part.hz:g} Hz, {part.ms:g} ms")
        return "; ".join(words)


def semitones(low: float, high: float) -> float:
    """Semitones from *low* up to *high* (negative when it falls)."""
    if low <= 0 or high <= 0:
        return 0.0
    return 12.0 * math.log2(high / low)


def _step(before: float, after: float) -> str:
    distance = semitones(before, after)
    if abs(distance) < _SAME_NOTE:
        return "same"
    return "up" if distance > 0 else "down"


def contour(recipe: Recipe) -> tuple[str, ...]:
    """The cue's shape: each step between sounds, and each glide's own direction."""
    shape: list[str] = []
    previous = 0.0
    for part in recipe.sounding:
        if previous:
            shape.append(_step(previous, part.hz))
        if part.kind == GLIDE:
            shape.append("glide-" + _step(part.hz, part.to_hz))
            previous = part.to_hz
        else:
            previous = part.hz
    return tuple(shape)


def direction(recipe: Recipe) -> str:
    """Rising, falling, repeated, level or mixed: which way the cue goes."""
    shape = contour(recipe)
    ups = sum(1 for step in shape if step.endswith("up"))
    downs = sum(1 for step in shape if step.endswith("down"))
    if ups and not downs:
        return RISING
    if downs and not ups:
        return FALLING
    if ups and downs:
        return MIXED
    return REPEATED if shape else LEVEL


def _same_shape(first: Recipe, second: Recipe) -> bool:
    if contour(first) != contour(second):
        return False
    if [part.kind for part in first.sounding] != [part.kind for part in second.sounding]:
        return False  # timbre and rhythm: two ticks and a bell is not two bells
    longer = max(first.duration_ms, second.duration_ms)
    if longer <= 0:
        return True
    return abs(first.duration_ms - second.duration_ms) <= longer * _LENGTH_TOLERANCE


def confusable(first: Recipe, second: Recipe) -> bool:
    """Whether a listener could take one cue for the other."""
    if first.event == second.event:
        return False
    if not _same_shape(first, second):
        return False
    if first.duration_ms > SHORT_MS or second.duration_ms > SHORT_MS:
        return False
    if first.level > SOFT_LEVEL or second.level > SOFT_LEVEL:
        return False
    return abs(semitones(first.start_hz, second.start_hz)) <= START_SEMITONES


def confusable_pairs(recipes: tuple[Recipe, ...]) -> list[tuple[str, str]]:
    """Every pair in *recipes* that fails :func:`confusable`, names sorted."""
    found: list[tuple[str, str]] = []
    for index, first in enumerate(recipes):
        for second in recipes[index + 1 :]:
            if confusable(first, second):
                low, high = sorted((first.event, second.event))
                found.append((low, high))
    return sorted(found)


# -- the recipes ----------------------------------------------------------------------- #


def _bells(*hz: float, ms: float, gap: float = 24.0) -> tuple[Part, ...]:
    parts: list[Part] = []
    for index, pitch in enumerate(hz):
        if index:
            parts.append(Part(GAP, ms=gap))
        parts.append(Part(BELL, pitch, ms))
    return tuple(parts)


_AI = "AI"
_MESSAGE = "Message"
_CONVERSATION = "Conversation"

#: The cues an AI task plays, and the cues nearest to them in the Ink pack.
RECIPES: tuple[Recipe, ...] = (
    Recipe(
        "ai_thinking_started",
        _AI,
        "The AI has started working.",
        (Part(TONE, 440, 40), Part(TONE, 550, 40), Part(TONE, 660, 40), Part(TONE, 880, 50)),
        0.65,
        "Four notes up, so it is never a single message tone.",
    ),
    Recipe(
        "ai_response_received",
        _AI,
        "The AI's answer has arrived.",
        (Part(TONE, 880, 50), Part(TONE, 660, 40), Part(TONE, 550, 40), Part(TONE, 440, 40)),
        0.65,
        "The start played backwards: the same family, the other end.",
    ),
    Recipe(
        "ai_error",
        _AI,
        "The AI could not finish.",
        (
            Part(BUZZ, 784, 55),
            Part(GAP, ms=8),
            Part(BUZZ, 523, 55),
            Part(GAP, ms=8),
            Part(BUZZ, 392, 80),
        ),
        0.60,
        "Three notes down over a buzz: not the bright answer, not the plain error buzz.",
    ),
    Recipe(
        "error",
        _MESSAGE,
        "Something failed.",
        (Part(BUZZ, 220, 85), Part(GAP, ms=30), Part(BUZZ, 220, 85)),
        0.60,
        "Harsh on purpose; the only low double buzz.",
    ),
    Recipe(
        "warning",
        _MESSAGE,
        "Something needs care.",
        (Part(GLIDE, 440, 90, 300),),
        0.60,
        "One falling glide, softer than the error buzz.",
    ),
    Recipe(
        "information",
        _MESSAGE,
        "Here is a fact.",
        (Part(BELL, 659, 170),),
        0.42,
        "One bell that does not move: it asks nothing.",
    ),
    Recipe(
        "question",
        _MESSAGE,
        "An answer is needed.",
        (Part(BELL, 587, 95), Part(GLIDE, 659, 130, 988)),
        0.44,
        "A bell then a rising glide. It was two bells, 587 then 880, which is "
        "note for note what conversation_wake plays.",
    ),
    Recipe(
        "task_complete",
        _MESSAGE,
        "A long job has finished.",
        (
            Part(TICK, 784, 26),
            Part(GAP, ms=26),
            Part(TICK, 784, 26),
            Part(GAP, ms=20),
            Part(BELL, 1319, 190),
        ),
        0.50,
        "Two ticks then a bell. It was two bells, 659 then 880, too close to conversation_review.",
    ),
    Recipe(
        "conversation_wake",
        _CONVERSATION,
        "Conversation mode is listening.",
        _bells(587, 880, ms=130),
        0.55,
    ),
    Recipe(
        "conversation_review",
        _CONVERSATION,
        "The conversation is ready to review.",
        _bells(659, 784, ms=130),
        0.50,
    ),
    Recipe(
        "conversation_error",
        _CONVERSATION,
        "Conversation mode failed.",
        _bells(392, 294, ms=150),
        0.50,
    ),
)

#: Pairs in :data:`RECIPES` that fail the comparison today and are kept, each
#: with its reason. Changing a clip is a sound-design decision for the pack's
#: owner, which this module does not make. The set may only shrink
#: (``tests/unit/core/test_sound_design.py``).
KNOWN_CLOSE: dict[tuple[str, str], str] = {
    ("conversation_review", "conversation_wake"): (
        "Both are two bells rising, the same length, starting two semitones "
        "apart. They are told apart by the size of the rise (a third against a "
        "fifth) and by when they play: wake at the start of a conversation, "
        "review at its end. Neither is an AI task's cue."
    ),
}


def recipe_for(event: str) -> Recipe | None:
    """The recipe for *event*, when this module has it written down."""
    return next((recipe for recipe in RECIPES if recipe.event == event), None)
