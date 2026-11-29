"""Chapter headers inside show notes (Podcast PR 4, item 7).

Many descriptions carry the running order as rows of time and title::

    12:34 Listener mail
    31:05 The interview

and a listener reading them by line meets each chapter twice: once as the
publisher's row, once in the chapter list. This module turns a row that names a
real chapter into a header line above that part of the notes, in the house
order (title first, then time: ``Listener mail, 12:34``), and drops the row.

A row that says more than the chapter's title keeps what it said, under the
header. A row that carries a link is kept whole, so no link is ever lost to
tidying. Rows that match no chapter are left alone.

Pure and wx-free; the Notes reader applies it when the player knows the
episode's chapters and the setting ``chapters_notes_headers`` is on.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from quill.core.media.timecode import format_timecode
from quill.core.podcasts.notes_render import (
    HEADING,
    PARAGRAPH,
    Block,
    NotesDocument,
    assemble_blocks,
    parse_timestamp_ms,
)

__all__ = ["apply_chapter_headers", "chapter_header", "chapter_signature"]

#: How far a row's time may sit from the chapter's own start and still be it.
_TOLERANCE_MS = 2000

_ROW = re.compile(
    r"^\s*[\[(]?\s*((?:\d{1,2}:)?\d{1,2}:\d{2})\s*[\])]?\s*[-–—:.)]*\s*(.*)$",
    re.DOTALL,
)


def chapter_header(title: str, start_ms: int) -> str:
    """The header line: title first, then the time."""
    name = " ".join(str(title).split()) or "Untitled"
    return f"{name}, {format_timecode(start_ms)}"


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _pairs(chapters: Iterable[Any]) -> list[tuple[int, str]]:
    seen: set[int] = set()
    pairs: list[tuple[int, str]] = []
    for chapter in chapters:
        try:
            start = int(getattr(chapter, "start_ms", 0))
        except (TypeError, ValueError):
            continue
        if start in seen:
            continue
        seen.add(start)
        pairs.append((start, str(getattr(chapter, "title", "") or "")))
    return sorted(pairs)


def chapter_signature(chapters: Iterable[Any]) -> tuple[tuple[int, str], ...]:
    """A comparable summary of *chapters*, so a reader redraws only on a change."""
    return tuple(_pairs(chapters))


def _nearest(pairs: list[tuple[int, str]], ms: int, used: set[int]) -> tuple[int, str] | None:
    best: tuple[int, str] | None = None
    for start, title in pairs:
        if start in used or abs(start - ms) > _TOLERANCE_MS:
            continue
        if best is None or abs(start - ms) < abs(best[0] - ms):
            best = (start, title)
    return best


def apply_chapter_headers(doc: NotesDocument, chapters: Iterable[Any]) -> NotesDocument:
    """*doc* with its time-and-title rows replaced by chapter headers.

    Returns *doc* itself when nothing matched, so a caller can compare by
    identity to know whether anything changed.
    """
    pairs = _pairs(chapters)
    if not pairs or doc.is_empty:
        return doc
    used: set[int] = set()
    rebuilt: list[Block] = []
    changed = False
    for block in doc.blocks:
        row = _ROW.match(block.text) if block.kind != HEADING else None
        found = None
        rest = ""
        if row is not None:
            ms = parse_timestamp_ms(row.group(1))
            if ms >= 0:
                found = _nearest(pairs, ms, used)
                rest = row.group(2).strip()
        if found is None:
            rebuilt.append(Block(block.kind, block.text, block.level, block.links))
            continue
        used.add(found[0])
        changed = True
        rebuilt.append(Block(HEADING, chapter_header(found[1], found[0]), 2))
        if block.links:
            # Keep the row as the publisher wrote it so its link survives.
            rebuilt.append(Block(block.kind, block.text, block.level, block.links))
            continue
        said, title = _norm(rest), _norm(found[1])
        if said and said != title and said not in title:
            rebuilt.append(Block(PARAGRAPH, rest))
    if not changed:
        return doc
    return assemble_blocks(rebuilt, doc.had_media)
