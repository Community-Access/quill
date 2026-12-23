"""Turn an OCR engine's text boxes into the rows and paragraphs of the page.

PP-OCRv5 (RapidOCR and OpenVINO) does not read a page in lines: it finds
*boxes* of text, and it breaks a printed line into several wherever the words
are spaced wider -- justified type, a tab, a run of dots. Each box became a
line of its own, so the recognized text came back two to five words at a time
and every press of Down Arrow said a fragment (reported 2026-12-09).

Two steps fix it, both from the boxes' own bounds:

* :func:`merge_rows` puts boxes that share a printed line back into one row,
  left to right -- but never across a gap as wide as a column gutter, so a
  two-column page keeps its columns apart for :func:`summary.reading_order`.
* :func:`reflow` joins rows that run on into paragraphs, the way the page
  reads. A row stops a paragraph when it ends well short of the column's right
  edge (the last line of a paragraph, an address, a line of a poem), when the
  next row starts after a gap or indented, or when it is a short heading. So
  prose reads as paragraphs that wrap to the window, and a list or an address
  keeps its lines.

The rows stay the engine's lines (``OcrResult.lines``), so confidence, bounds,
the searchable PDF, Ctrl+F8's lines worth checking and the heading list all still
find each row in the text in order: :func:`reflow` only ever joins rows with a
space, and drops a line-end hyphen only when the row was read confidently.

Pure and wx-free.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from statistics import median
from typing import Protocol

__all__ = ["blocks", "in_reading_order", "merge_rows", "reflow"]


class _Boxed(Protocol):
    @property
    def text(self) -> str: ...

    @property
    def confidence(self) -> float: ...

    @property
    def bounds(self) -> tuple[int, int, int, int] | None: ...


#: Boxes further apart than this many line heights are not one row: wider is a
#: column gutter or a table cell, not a gap between words.
ROW_GAP = 1.6
#: A row that ends more than this many line heights short of the column's right
#: edge ended its paragraph (or is a line meant to stand alone).
SHORT_END = 3.0
#: A vertical gap of more than this many line heights starts a new paragraph.
PARAGRAPH_GAP = 0.75
#: A row starting this many line heights right of the one above is indented.
INDENT = 1.2
#: Rows further apart than this many line heights are not one block.
BLOCK_GAP = 2.5
#: A gap wider than this many line heights is a gutter if the rows below say so.
GUTTER_GAP = 0.8
#: How many other rows must show the same empty gap for it to be a gutter.
GUTTER_ROWS = 2
#: Confidence (0-100) below which a line-end hyphen is kept: it may be a misread,
#: and the row must stay findable for Ctrl+F8.
_SURE = 60.0

_HYPHEN_END = re.compile(r"[A-Za-z]-$")


def _height(bounds: tuple[int, int, int, int]) -> int:
    return max(1, bounds[3] - bounds[1])


def _same_row(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    """Whether two boxes sit on one printed line: their middles overlap."""
    overlap = min(a[3], b[3]) - max(a[1], b[1])
    return overlap >= 0.5 * min(_height(a), _height(b))


def merge_rows[LineT: _Boxed](
    lines: Sequence[LineT],
    make: Callable[[str, float, tuple[int, int, int, int]], LineT],
    *,
    right_to_left: bool = False,
) -> list[LineT]:
    """The boxes of *lines* joined into the rows of the page, top to bottom.

    *make* builds a row of the engine's own line type from its text, its
    confidence (the lowest of its boxes', so one doubtful word still flags the
    row) and its bounds. Lines without bounds come back unchanged: there is
    nothing to place them by.
    """
    kept = [line for line in lines if line.text.strip()]
    if not kept or any(line.bounds is None for line in kept):
        return list(kept)
    ordered = sorted(kept, key=lambda line: (_middle(line), _left(line)))
    rows: list[list[LineT]] = []
    for line in ordered:
        box = _box(line)
        for row in reversed(rows[-3:]):  # a row is near the last few found
            if _same_row(_span(row), box):
                row.append(line)
                break
        else:
            rows.append([line])
    merged: list[LineT] = []
    for row in rows:
        row.sort(key=_left)
    for row in rows:
        height = median(_height(_box(line)) for line in row)
        run: list[LineT] = [row[0]]
        for line in row[1:]:
            gap = (_box(run[-1])[2], _left(line))
            if gap[1] - gap[0] > ROW_GAP * height or (
                gap[1] - gap[0] > GUTTER_GAP * height and _is_gutter(gap, row, rows)
            ):
                merged.append(_join_run(run, make, right_to_left))
                run = [line]
            else:
                run.append(line)
        merged.append(_join_run(run, make, right_to_left))
    merged.sort(key=lambda line: (_box(line)[1], -_left(line) if right_to_left else _left(line)))
    return merged


def _is_gutter(
    gap: tuple[int, int], row: Sequence[_Boxed], rows: Sequence[Sequence[_Boxed]]
) -> bool:
    """Whether the gap between two boxes is a column gutter running down the page.

    A narrow gutter -- a quarter inch between two columns of ten-point type is
    only a line and a half -- looks like a wide word space in one row. Down the
    page it shows: other rows have text on both sides of it and none in it.
    Seen in :data:`GUTTER_ROWS` other rows, it is a gutter and never joined
    across (code review, 2026-12-09).
    """
    middle = (gap[0] + gap[1]) / 2
    seen = 0
    for other in rows:
        if other is row:
            continue
        spans = [_box(line) for line in other]
        if any(box[0] <= middle <= box[2] for box in spans):
            continue
        if any(box[2] < middle for box in spans) and any(box[0] > middle for box in spans):
            seen += 1
            if seen >= GUTTER_ROWS:
                return True
    return False


def reflow(rows: Sequence[_Boxed], *, right_to_left: bool = False) -> str:
    """The text of *rows* (one column, top to bottom) as paragraphs.

    Rows are joined with a space within a paragraph and paragraphs end with a
    newline. Rows without bounds keep a line each, as the engine gave them.
    """
    kept = [row for row in rows if row.text.strip()]
    if not kept:
        return ""
    if any(row.bounds is None for row in kept):
        return "\n".join(row.text.strip() for row in kept)
    # Each block by its own line height: a label's small print beside a
    # notice's large print is measured against itself (2026-12-09).
    return "\n".join(
        _reflow_block(block, right_to_left) for block in blocks(kept, right_to_left=right_to_left)
    )


def blocks[LineT: _Boxed](
    rows: Sequence[LineT], *, right_to_left: bool = False
) -> list[list[LineT]]:
    """*rows* grouped into the blocks of the page, each read top to bottom.

    Two things side by side -- a notice beside a shipping label, two columns --
    are two blocks, so a paragraph never runs from one into the other (the
    first real page tried, 2026-12-09, read "0001 CALIFORNIA BUREAU OF"). A row
    joins the block above it when they share most of their width and nothing
    wide separates them vertically. Blocks come in the order they start down
    the page. Rows without bounds are one block, as given.
    """
    kept = [row for row in rows if row.text.strip()]
    if any(row.bounds is None for row in kept):
        return [kept] if kept else []
    if not kept:
        return []
    height = median(_height(_box(row)) for row in kept)
    found: list[list[LineT]] = []
    for row in sorted(
        kept, key=lambda line: (_box(line)[1], -_left(line) if right_to_left else _left(line))
    ):
        box = _box(row)
        home = None
        for block in reversed(found):
            last = _box(block[-1])
            if box[1] - last[3] > BLOCK_GAP * height:
                continue
            overlap = min(last[2], box[2]) - max(last[0], box[0])
            if overlap >= 0.5 * min(last[2] - last[0], box[2] - box[0]):
                home = block
                break
        if home is None:
            found.append([row])
        else:
            home.append(row)
    return found


def in_reading_order[LineT: _Boxed](
    rows: Sequence[LineT], *, right_to_left: bool = False
) -> list[LineT]:
    """*rows* in the order :func:`reflow` reads them, block by block.

    An engine keeps its lines in this order, so Ctrl+F8's lines worth checking and
    the heading list, which look for each line in the text one after another,
    find them all.
    """
    return [row for block in blocks(rows, right_to_left=right_to_left) for row in block]


def _reflow_block(kept: Sequence[_Boxed], right_to_left: bool = False) -> str:
    height = median(_height(_box(row)) for row in kept)
    # The block's right margin, from its body: a full-width title above one
    # column of two belongs to the left column's block, and measuring that
    # column's rows against the title's edge called every one of them short
    # (code review, 2026-12-09).
    body = kept[1:] if len(kept) > 2 else kept
    widths = sorted(_box(row)[2] - _box(row)[0] for row in body)
    if _box(kept[0])[2] - _box(kept[0])[0] <= 1.5 * widths[len(widths) // 2]:
        body = kept
    edge = min(_box(row)[0] for row in body) if right_to_left else max(_box(row)[2] for row in body)
    paragraphs: list[str] = []
    current = kept[0].text.strip()
    for before, row in zip(kept, kept[1:], strict=False):
        if _continues(before, row, height, edge, right_to_left):
            text = row.text.strip()
            if _HYPHEN_END.search(current) and before.confidence >= _SURE and text[:1].islower():
                current = current[:-1] + text
            else:
                current = f"{current} {text}"
        else:
            paragraphs.append(current)
            current = row.text.strip()
    paragraphs.append(current)
    return "\n".join(paragraphs)


def _continues(
    before: _Boxed, row: _Boxed, height: float, edge: int, right_to_left: bool = False
) -> bool:
    """Whether *row* carries on the paragraph *before* is in."""
    above, below = _box(before), _box(row)
    if below[1] - above[3] > PARAGRAPH_GAP * height:
        return False  # a gap: a new paragraph
    short_end = above[0] - edge if right_to_left else edge - above[2]
    if short_end > SHORT_END * height:
        return False  # the row above stopped short: it ended its paragraph
    indent = above[2] - below[2] if right_to_left else below[0] - above[0]
    if indent > INDENT * height:
        return False  # indented: a new paragraph
    if _height(above) > 1.3 * height and _height(below) <= 1.1 * height:
        return False  # a larger heading above body text
    return not before.text.rstrip().endswith(":")


def _join_run[LineT: _Boxed](
    run: list[LineT],
    make: Callable[[str, float, tuple[int, int, int, int]], LineT],
    right_to_left: bool = False,
) -> LineT:
    if len(run) == 1:
        return run[0]
    boxes = [_box(line) for line in run]
    bounds = (
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes),
    )
    rated = [line.confidence for line in run if line.confidence >= 0]
    confidence = min(rated) if rated else -1.0
    ordered = reversed(run) if right_to_left else iter(run)
    return make(" ".join(line.text.strip() for line in ordered), confidence, bounds)


def _box(line: _Boxed) -> tuple[int, int, int, int]:
    assert line.bounds is not None
    return line.bounds


def _span(row: Sequence[_Boxed]) -> tuple[int, int, int, int]:
    boxes = [_box(line) for line in row]
    return (
        min(box[0] for box in boxes),
        int(median(box[1] for box in boxes)),
        max(box[2] for box in boxes),
        int(median(box[3] for box in boxes)),
    )


def _middle(line: _Boxed) -> float:
    box = _box(line)
    return (box[1] + box[3]) / 2


def _left(line: _Boxed) -> int:
    return _box(line)[0]
