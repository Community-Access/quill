"""What QUILL Capture's "Sources being recorded" list says (Mix and Rehearse).

The owner, 2026-12-14: "we need to show the list of items being recorded in
the list and allow one to adjust each and the track that they fall on." One
row per source that will be recorded -- the microphone when it is included,
then each recorded app and screen reader in the recorded order -- and each row
carries everything about that source, so arrowing says it all:

    "JAWS, level 80 percent, center, Track 2, Voice compression"

Tracks are what the recorder can really do (:mod:`quill.core.demo_tracks`):
every source is always in the **mixed** sound unless Preferences says
separate tracks only, and with separate track files each source is saved on a
numbered track; sources with the same number share that file. So with one
mixed track (the default) a row says "Mixed track", and choosing a numbered
track turns on track files alongside the mix. There is no per-source
"left out of the mix": the recorder has no such thing, so neither does the list.

wx-free.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from quill.core.capture_source_effects import SourceEffects
from quill.core.demo_tracks import TRACK_MAX

__all__ = [
    "MIXED",
    "WHILE_RECORDING",
    "MixEntry",
    "empty_words",
    "position_words",
    "row_text",
    "track_items",
    "track_words",
]

#: Said when Enter or the row menu reaches for a control recording has locked.
WHILE_RECORDING = "Levels, positions, tracks and effects are set before recording, not during it."


def empty_words(*, video_only: bool, system_audio: bool) -> str:
    """The list's one line when it has no sources, saying why."""
    if video_only:
        return "Video only: no sound is recorded. Choose a recording mode with sound on Options."
    if system_audio:
        return (
            "All system audio is recorded as one source, so there is nothing to set here "
            "for each source. Turn it off on Options to mix sources one by one."
        )
    return (
        "Nothing is chosen to record yet. On What to Record, press Space on an app or "
        "screen reader, or check Include microphone."
    )


#: The Track choice's value for "the mixed track only" (one mixed track mode).
MIXED = 0


@dataclass(frozen=True)
class MixEntry:
    """One source as the Mix and Rehearse list shows it."""

    source_id: str
    label: str
    kind: str
    level_percent: int
    pan: int
    track: int
    effects: SourceEffects = SourceEffects()


def position_words(pan: int) -> str:
    """``center``, ``20 percent left``: the words a reader says clearly."""
    if not pan:
        return "center"
    return f"{abs(pan)} percent {'left' if pan < 0 else 'right'}"


def track_words(entry: MixEntry, tracks: str) -> str:
    """``Mixed track`` with one mixed track, else ``Track 2``."""
    if tracks == "mix" or not 0 < entry.track <= TRACK_MAX:
        return "Mixed track"
    return f"Track {entry.track}"


def row_text(entry: MixEntry, tracks: str) -> str:
    """The row: name, level, position, track, then any effects."""
    name = f"{entry.label}, screen reader" if entry.kind == "screen_reader" else entry.label
    words = [
        name,
        f"level {entry.level_percent} percent",
        position_words(entry.pan),
        track_words(entry, tracks),
    ]
    effects = entry.effects.describe()
    if effects:
        words.append(effects)
    return ", ".join(words)


def track_items(entry: MixEntry, entries: Sequence[MixEntry], tracks: str) -> list[tuple[int, str]]:
    """The Track choice for *entry*: (value, words), in order.

    "Mixed track" comes first and is chosen with one mixed track; a numbered
    track then means "also save track files", and with track files on, "Mixed
    track only" turns them off again. Each numbered track says who
    else is on it, so sharing is never a surprise.
    """
    sharing: dict[int, list[str]] = {}
    for other in entries:
        if other.source_id != entry.source_id and 0 < other.track <= TRACK_MAX:
            sharing.setdefault(other.track, []).append(other.label)
    # Always first, so arrowing never loses the way back. With track files on,
    # it turns them off for every source: the recorder has no per-source
    # "mix only", so the words say what it really does.
    items: list[tuple[int, str]] = [
        (MIXED, "Mixed track" if tracks == "mix" else "Mixed track only, no track files")
    ]
    for number in range(1, TRACK_MAX + 1):
        others = sharing.get(number)
        words = f"Track {number}, " + (
            "shared with " + " and ".join(others) if others else "own track"
        )
        items.append((number, words))
    return items
