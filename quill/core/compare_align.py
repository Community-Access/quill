"""Align compared documents by content, not by line number (#4540).

Compare Open Documents and Compare with File used to walk the documents with
one shared line index, so a single line inserted at the top shifted every line
below it and the whole rest of the document became one long "difference". This
module aligns each document against the first one with :mod:`difflib` and
returns only the stretches that genuinely differ, so an insertion or removal
is its own hunk and the unchanged lines around it stay unchanged.

A *hunk* is one ``(start, end)`` half-open, zero-based line range per document,
in the order the documents were given. A range with ``start == end`` is empty:
that document has no lines there (the others added them, or it removed them),
and ``start`` is where the gap sits, so a caret can still be put at the spot.

No ``wx``; strings in, ranges out.
"""

from __future__ import annotations

from collections.abc import Sequence
from difflib import SequenceMatcher
from itertools import pairwise

__all__ = ["align_line_hunks"]

LineRange = tuple[int, int]


def align_line_hunks(documents: Sequence[Sequence[str]]) -> list[list[LineRange]]:
    """Every differing stretch across *documents*, as one line range per document.

    *documents* are already-normalised lines (the caller applies its compare
    options: ignore trailing spaces, line endings, case). A line of the first
    document is an anchor when every other document matched it; between two
    consecutive anchors each document's lines form one hunk, unless all of
    them are empty there.
    """
    if len(documents) < 2:
        return []
    base = list(documents[0])
    others = [list(document) for document in documents[1:]]
    maps: list[dict[int, int]] = []
    for other in others:
        mapping: dict[int, int] = {}
        for base_start, other_start, size in SequenceMatcher(
            None, base, other
        ).get_matching_blocks():
            for offset in range(size):
                mapping[base_start + offset] = other_start + offset
        maps.append(mapping)
    anchors: list[list[int]] = [[-1] * len(documents)]
    for index in range(len(base)):
        if all(index in mapping for mapping in maps):
            anchors.append([index, *(mapping[index] for mapping in maps)])
    anchors.append([len(base), *(len(other) for other in others)])
    hunks: list[list[LineRange]] = []
    for before, after in pairwise(anchors):
        ranges = [(low + 1, high) for low, high in zip(before, after, strict=True)]
        if any(start != end for start, end in ranges):
            hunks.append(ranges)
    return hunks
