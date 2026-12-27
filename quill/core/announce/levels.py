"""The family's three verbosity levels, as one vocabulary.

QUILL's ``announcement_verbosity``, Quill Beacon's announcer and QUILL Player's
``media_verbosity`` all choose between the same three words. They used to spell
them out three times; this is the one place the words, their order and their
labels live, so a fourth app cannot fork them by accident.

The rule every level keeps (CLAUDE.md, GATE-13): **Normal is already the
minimal-correct output.** Minimal says less of what the app alone knows, and
Verbose adds more of it. No level ever says what the screen reader already
says, and no level silences a failure or a readout somebody asked for.
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "DEFAULT_LEVEL",
    "LEVELS",
    "LEVEL_LABELS",
    "MINIMAL",
    "NORMAL",
    "VERBOSE",
    "level_index",
    "normalize_level",
    "rank",
]

MINIMAL: Final = "minimal"
NORMAL: Final = "normal"
VERBOSE: Final = "verbose"

#: Quietest first; a level's position is its rank.
LEVELS: Final[tuple[str, ...]] = (MINIMAL, NORMAL, VERBOSE)
DEFAULT_LEVEL: Final = NORMAL

#: How a chooser shows them, in :data:`LEVELS` order.
LEVEL_LABELS: Final[tuple[str, ...]] = ("Minimal", "Normal", "Verbose")


def normalize_level(value: object) -> str:
    """A saved value as one of :data:`LEVELS`; anything else is Normal."""
    text = str(value or "").strip().lower()
    return text if text in LEVELS else DEFAULT_LEVEL


def rank(value: object) -> int:
    """0 for Minimal, 1 for Normal, 2 for Verbose."""
    return LEVELS.index(normalize_level(value))


def level_index(value: object) -> int:
    """The row a chooser selects for *value* (the same as :func:`rank`)."""
    return rank(value)
