"""Transcript navigation by (turn, paragraph), independent of a window or player."""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Iterator
from typing import NamedTuple

from quill.core.error_codes import CodedError
from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.render_common import duration_words

Position = tuple[int, int]


class TranscriptTimeError(CodedError):
    """A time that cannot be used to position the reader."""

    code = "QUILL-TRANSCRIPTION-READER-TIME"


class Hit(NamedTuple):
    position: Position
    start_ms: int
    speaker: str


class SectionTarget(NamedTuple):
    title: str
    start_ms: int
    position: Position


def _positions(doc: TranscriptDocument) -> Iterator[Position]:
    for i, turn in enumerate(doc.turns):
        for j in range(len(turn.paragraphs)):
            yield i, j


def _start(doc: TranscriptDocument, pos: Position) -> int:
    return doc.turns[pos[0]].paragraphs[pos[1]].start_ms


def _first(index: int | None) -> Position | None:
    return None if index is None else (index, 0)


def next_turn(doc: TranscriptDocument, pos: Position) -> Position | None:
    return _first(pos[0] + 1) if 0 <= pos[0] < doc.turn_count - 1 else None


def previous_turn(doc: TranscriptDocument, pos: Position) -> Position | None:
    return _first(pos[0] - 1) if 0 < pos[0] < doc.turn_count else None


def next_paragraph(doc: TranscriptDocument, pos: Position) -> Position | None:
    i, j = pos
    if 0 <= i < doc.turn_count and j + 1 < len(doc.turns[i].paragraphs):
        return i, j + 1
    return next_turn(doc, pos)


def previous_paragraph(doc: TranscriptDocument, pos: Position) -> Position | None:
    i, j = pos
    if not 0 <= i < doc.turn_count:
        return None
    if j > 0:
        return i, j - 1
    return (i - 1, len(doc.turns[i - 1].paragraphs) - 1) if i else None


def next_speaker_change(doc: TranscriptDocument, pos: Position) -> Position | None:
    return _first(doc.next_speaker_change(pos[0]))


def previous_speaker_change(doc: TranscriptDocument, pos: Position) -> Position | None:
    return _first(doc.previous_speaker_change(pos[0]))


def next_turn_by_same_speaker(doc: TranscriptDocument, pos: Position) -> Position | None:
    return _first(doc.next_turn_by_same_speaker(pos[0]))


def previous_turn_by_same_speaker(doc: TranscriptDocument, pos: Position) -> Position | None:
    return _first(doc.previous_turn_by_same_speaker(pos[0]))


def filter_by_speaker(doc: TranscriptDocument, speaker_id: str) -> list[Position]:
    return [(i, 0) for i, t in enumerate(doc.turns) if t.speaker_id == speaker_id]


def sections(doc: TranscriptDocument) -> list[SectionTarget]:
    """Choose the first paragraph starting in each section. Skip empty sections."""
    positions = list(_positions(doc))
    starts = [_start(doc, p) for p in positions]
    targets = []
    for i, s in enumerate(doc.sections):
        index = bisect_left(starts, s.start_ms)
        if index == len(starts):
            break
        if i + 1 < len(doc.sections) and starts[index] >= doc.sections[i + 1].start_ms:
            continue
        targets.append(SectionTarget(s.title, s.start_ms, positions[index]))
    return targets


def next_section(doc: TranscriptDocument, pos: Position) -> Position | None:
    return next((s.position for s in sections(doc) if s.position > pos), None)


def previous_section(doc: TranscriptDocument, pos: Position) -> Position | None:
    """The nearest section start before *pos*, as Shift+H finds the heading above.

    From inside a section that is that section's own start, not the one before
    it: a listener partway through "Pricing" who goes back lands on "Pricing".
    """
    return next((s.position for s in reversed(sections(doc)) if s.position < pos), None)


def position_for_time(doc: TranscriptDocument, ms: int) -> Position | None:
    """Match the model in gaps. Keep the last start, or the first before speech."""
    i = doc.turn_index_at(ms)
    if i is None:
        return None
    paragraphs = doc.turns[i].paragraphs
    if not paragraphs:
        return None
    return i, max((j for j, p in enumerate(paragraphs) if p.start_ms <= ms), default=0)


def parse_time(value: str) -> int:
    """Minutes, m:ss or h:mm:ss, as milliseconds."""
    value = value.strip()
    if not re.fullmatch(r"[0-9]{1,9}(?::[0-5][0-9]){0,2}", value):
        raise TranscriptTimeError(
            "Enter minutes, minutes and seconds like 10:00, or a time like 1:02:30."
        )
    fields = [int(s) for s in value.split(":")]
    if len(fields) == 1:
        return fields[0] * 60_000
    total = 0
    for field in fields:
        total = 60 * total + field
    return total * 1000


def go_to_time(doc: TranscriptDocument, value: str) -> Position | None:
    return position_for_time(doc, parse_time(value))


def where_am_i(
    doc: TranscriptDocument, pos: Position, *, at_ms: int | None = None, timed: bool = True
) -> str:
    ms = _start(doc, pos) if at_ms is None else at_ms
    section = doc.section_at(ms)
    minutes, seconds = divmod(ms // 1000, 60)
    time = " ".join(
        filter(None, [duration_words(minutes * 60_000), duration_words(seconds * 1000)])
    )
    parts = [
        doc.display_name(doc.turns[pos[0]].speaker_id),
        f"section {section.title}" if section and section.title else "",
        (time or "0 seconds") if timed else "",
        f"turn {pos[0] + 1} of {doc.turn_count}",
    ]
    if timed:
        from quill.core.transcription.speaker_list import minutes_and_seconds, turn_length

        length = turn_length(doc, pos[0])
        parts.append(f"{minutes_and_seconds(length)} long" if length >= 1000 else "")
    return ", ".join(filter(None, parts))


def _search(doc: TranscriptDocument, pos: Position | None, query: str, step: int) -> Hit | None:
    query = query.strip().casefold()
    if not query:
        return None
    positions = list(_positions(doc))
    if not positions:
        return None
    index = positions.index(pos) if pos is not None else -1
    for distance in range(1, len(positions) + 1):
        i, j = positions[(index + step * distance) % len(positions)]
        turn = doc.turns[i]
        paragraph = turn.paragraphs[j]
        if query in paragraph.text.casefold():
            return Hit((i, j), paragraph.start_ms, doc.display_name(turn.speaker_id))
    return None


def find(doc: TranscriptDocument, query: str) -> Hit | None:
    return _search(doc, None, query, 1)


def find_next(doc: TranscriptDocument, pos: Position, query: str) -> Hit | None:
    return _search(doc, pos, query, 1)


def find_previous(doc: TranscriptDocument, pos: Position, query: str) -> Hit | None:
    return _search(doc, pos, query, -1)
