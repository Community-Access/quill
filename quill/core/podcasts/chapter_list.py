"""What the Chapter List says and does, without a window (Podcast PR 5).

One list of chapters, one row format and one set of verbs, so the window, its
context menu and the tests all agree. The house rule applies throughout: the
**title comes first, then the time** ("Listener mail, 12:34").

A row reads ``Listener mail, 12:34, 6 minutes 30 seconds, 3 of 12`` and then
``, playing`` and/or ``, heard`` when those are true. Words rather than icons
or colour, because a row is read aloud and that is the only form some listeners
will ever get.

Pure and wx-free; chapters are anything with ``title`` and ``start_ms`` (and
optionally ``end_ms``, ``source``, ``url``, ``img`` and ``description``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from quill.core.media.timecode import format_spoken, format_timecode

__all__ = [
    "ChapterRow",
    "ChapterSession",
    "chapter_bounds",
    "chapter_link",
    "copy_text",
    "details_text",
    "find_by_prefix",
    "row_text",
    "source_words",
]

#: Replay-last-N-seconds distance.
REPLAY_MS = 30_000


@dataclass(frozen=True, slots=True)
class ChapterRow:
    """One chapter, with its bounds worked out."""

    index: int
    title: str
    start_ms: int
    end_ms: int
    count: int

    @property
    def length_ms(self) -> int:
        return max(0, self.end_ms - self.start_ms) if self.end_ms > self.start_ms else 0


def chapter_bounds(chapters: Sequence[Any], duration_ms: int = 0) -> list[ChapterRow]:
    """Rows with each chapter ending where the next starts (the last at the length).

    A last chapter with no known length has ``end_ms == start_ms``: its length is
    simply not said, never guessed.
    """
    starts = [int(getattr(c, "start_ms", 0) or 0) for c in chapters]
    rows: list[ChapterRow] = []
    for index, chapter in enumerate(chapters):
        start = starts[index]
        own_end = int(getattr(chapter, "end_ms", 0) or 0)
        if index + 1 < len(chapters):
            end = starts[index + 1]
        elif duration_ms > start:
            end = duration_ms
        else:
            end = own_end if own_end > start else start
        title = " ".join(str(getattr(chapter, "title", "") or "").split()) or "Untitled"
        rows.append(ChapterRow(index, title, start, end, len(chapters)))
    return rows


def row_text(row: ChapterRow, *, playing: bool = False, heard: bool = False) -> str:
    """The list row: title, time, length, place, then the marks."""
    parts = [f"{row.title}, {format_timecode(row.start_ms)}"]
    if row.length_ms:
        parts.append(format_spoken(row.length_ms))
    parts.append(f"{row.index + 1} of {row.count}")
    if playing:
        parts.append("playing")
    if heard:
        parts.append("heard")
    return ", ".join(parts)


def find_by_prefix(rows: Sequence[ChapterRow], typed: str, after: int = -1) -> int:
    """The next row whose title starts with *typed* (case blind), wrapping; -1 if none."""
    needle = typed.strip().lower()
    if not needle or not rows:
        return -1
    order = [*range(after + 1, len(rows)), *range(0, after + 1)]
    for index in order:
        if rows[index].title.lower().startswith(needle):
            return int(index)
    return -1


def source_words(source: str) -> str:
    """A chapter source in the listener's words."""
    return {
        "publisher": "published by the podcast",
        "file": "from the audio file",
        "show_notes": "read from the show notes",
        "inferred": "worked out by QUILL",
        "transcript": "worked out from the transcript",
    }.get(source, source.replace("_", " ") if source else "")


def chapter_link(episode_url: str, row: ChapterRow, chapter: Any = None) -> str:
    """The chapter's own link, else the episode link at this time, else ``""``."""
    own = str(getattr(chapter, "url", "") or "") if chapter is not None else ""
    if own:
        return own
    if not episode_url:
        return ""
    base = episode_url.split("#", 1)[0]
    return f"{base}#t={row.start_ms // 1000}"


def copy_text(row: ChapterRow) -> str:
    """Title and time, title first."""
    return f"{row.title}, {format_timecode(row.start_ms)}"


def details_text(row: ChapterRow, chapter: Any = None) -> str:
    """The Details window's text: start, end, length, source, image description, link."""
    lines = [
        f"Chapter {row.index + 1} of {row.count}: {row.title}",
        f"Start: {format_timecode(row.start_ms)}",
    ]
    if row.length_ms:
        lines.append(f"End: {format_timecode(row.end_ms)}")
        lines.append(f"Length: {format_spoken(row.length_ms)}")
    else:
        lines.append("End and length: not known")
    source = source_words(str(getattr(chapter, "source", "") or ""))
    if source:
        lines.append(f"Source: {source}")
    image = str(getattr(chapter, "img_alt", "") or getattr(chapter, "image_alt", "") or "")
    if image:
        lines.append(f"Image: {image}")
    link = str(getattr(chapter, "url", "") or "")
    if link:
        lines.append(f"Link: {link}")
    return "\n".join(lines)


@dataclass(slots=True)
class ChapterSession:
    """What the list remembers while it is open: heard marks, one bounded play, one loop."""

    heard: set[int] = field(default_factory=set)
    #: ``(start_ms, end_ms)`` of a "this chapter only" or loop play, else None.
    range: tuple[int, int] | None = None
    loop: bool = False

    def mark_heard(self, indexes: Sequence[int], heard: bool = True) -> None:
        for index in indexes:
            (self.heard.add if heard else self.heard.discard)(index)

    def note_position(self, rows: Sequence[ChapterRow], position_ms: int) -> None:
        """A chapter left behind by playing on is heard."""
        for row in rows:
            if row.end_ms > row.start_ms and position_ms >= row.end_ms:
                self.heard.add(row.index)

    def play_only(self, row: ChapterRow, *, loop: bool = False) -> int:
        """Start a bounded play of *row*; returns where to seek."""
        self.range = (row.start_ms, row.end_ms) if row.end_ms > row.start_ms else None
        self.loop = loop and self.range is not None
        return row.start_ms

    def clear_range(self) -> None:
        self.range = None
        self.loop = False

    def tick(self, position_ms: int) -> str:
        """What a bounded play needs now: ``""``, ``"loop"`` (seek to start) or ``"stop"``."""
        if self.range is None or position_ms < self.range[1]:
            return ""
        if self.loop:
            return "loop"
        self.range = None
        return "stop"

    def replay_target(self, position_ms: int) -> int:
        return max(0, position_ms - REPLAY_MS)
