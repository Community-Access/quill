"""The reader's Speakers List and the turn length Where Am I says.

Speaker finding marks a change of speaker to the 10 ms since 2026-12-16
(docs/design/speaker-finding-nemotron.md), so how long each person talks is
now worth saying. Everything here is arithmetic over the document, kept out
of the window (reviewed by the accessibility lead, 2026-12-16):

* **talk time** is the sum of a speaker's own paragraphs and asides, so music
  and silence never count, and two people talking at once both get the time;
* **share** is a speaker's talk time over everyone's, in whole percent, with
  "under 1 percent" and "over 99 percent" at the edges rather than a 0 or a
  100 that is not true, and never adjusted to make the rows add up;
* the list is in the order people are first heard;
* Enter goes to the chosen speaker's **next** turn after the reader's place,
  wrapping to their first; the caller says so only when it wrapped.

Pure and wx-free.
"""

from __future__ import annotations

from typing import NamedTuple

from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.render_common import duration_words

__all__ = [
    "SpeakerRow",
    "minutes_and_seconds",
    "next_turn_of",
    "share_words",
    "speaker_rows",
    "turn_length",
]

Position = tuple[int, int]


class SpeakerRow(NamedTuple):
    speaker_id: str
    name: str
    turns: int
    speaking_ms: int
    first_ms: int
    #: "52 percent", "under 1 percent"; "" without timings.
    share: str

    def text(self, timed: bool) -> str:
        """One chooser row: "Mike, 41 minutes, 52 percent, 63 turns, first heard at 24 seconds"."""
        turns = f"{self.turns} turn{'' if self.turns == 1 else 's'}"
        if not timed:
            return f"{self.name}, {turns}"
        talk = duration_words(self.speaking_ms) or "under a second"
        first = minutes_and_seconds(self.first_ms)
        return f"{self.name}, {talk}, {self.share}, {turns}, first heard at {first}"


def minutes_and_seconds(ms: int) -> str:
    """ "2 minutes 10 seconds", "24 seconds", "0 seconds" -- the words Where Am I uses."""
    minutes, seconds = divmod(max(0, ms) // 1000, 60)
    parts = [duration_words(minutes * 60_000), duration_words(seconds * 1000)]
    return " ".join(filter(None, parts)) or "0 seconds"


def share_words(part: int, whole: int) -> str:
    """*part* of *whole* in whole percent; never a 0 or 100 that is not true."""
    if whole <= 0 or part <= 0:
        return "0 percent"
    if part >= whole:
        return "100 percent"
    percent = round(100 * part / whole)
    if percent < 1:
        return "under 1 percent"
    if percent > 99:
        return "over 99 percent"
    return f"{percent} percent"


def speaker_rows(doc: TranscriptDocument) -> list[SpeakerRow]:
    """Every identified speaker, in the order first heard."""
    turns: dict[str, int] = {}
    talk: dict[str, int] = {}
    first: dict[str, int] = {}
    for turn in doc.turns:
        who = turn.speaker_id
        if who in doc.speakers:
            turns[who] = turns.get(who, 0) + 1
            first.setdefault(who, turn.start_ms)
        for paragraph in turn.paragraphs:
            if who in doc.speakers:
                talk[who] = talk.get(who, 0) + max(0, paragraph.end_ms - paragraph.start_ms)
            for aside in paragraph.asides:
                if aside.speaker_id in doc.speakers:
                    turns.setdefault(aside.speaker_id, 0)
                    first.setdefault(aside.speaker_id, aside.start_ms)
                    span = max(0, aside.end_ms - aside.start_ms)
                    talk[aside.speaker_id] = talk.get(aside.speaker_id, 0) + span
    whole = sum(talk.values())
    order = sorted(turns, key=lambda who: first[who])
    return [
        SpeakerRow(
            who,
            doc.display_name(who),
            turns[who],
            talk.get(who, 0),
            first[who],
            share_words(talk.get(who, 0), whole),
        )
        for who in order
    ]


def next_turn_of(
    doc: TranscriptDocument, speaker_id: str, after: Position | None
) -> tuple[Position, bool] | None:
    """*speaker_id*'s next turn after *after* (the start when None), and
    whether that meant wrapping round to their first. None if they have none."""
    theirs = [i for i, turn in enumerate(doc.turns) if turn.speaker_id == speaker_id]
    if not theirs:
        return None
    current = after[0] if after is not None else -1
    later = [i for i in theirs if i > current]
    if later:
        return (later[0], 0), False
    return (theirs[0], 0), current >= 0


def turn_length(doc: TranscriptDocument, turn_index: int) -> int:
    """How long the turn runs, from its first paragraph to its last; 0 unknown."""
    if not 0 <= turn_index < doc.turn_count:
        return 0
    paragraphs = doc.turns[turn_index].paragraphs
    if not paragraphs:
        return 0
    end = max(p.end_ms for p in paragraphs)
    return max(0, end - paragraphs[0].start_ms) if end else 0
