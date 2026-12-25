"""Foldable-region detection (wx-free domain logic).

Code folding here is deliberately spoken-state, not visual line-hiding: the
document text is never mutated by folding, and fold state only changes what
structural *jump* commands (Quick Nav, Next/Previous Fold, the Fold List
dialog) announce and traverse. Raw character/line/word navigation is never
affected, so a screen reader user arrowing through a folded region reads it
exactly as if it weren't folded -- nothing reachable is ever made silently
unreachable. See x.md's "PRD: Code Folding" for the full accessibility
rationale.

Two kinds of foldable region are detected:

* Markdown/HTML headings -- reusing :func:`quill.core.outline.extract_outline_entries`,
  each heading's region runs to the next heading at the same-or-higher level
  (or end of document).
* Fenced code blocks (``` ``` ```) -- each complete fence is one atomic
  region, ``level=0``. Right-sized for a writing app with embedded code
  blocks, not an IDE needing per-function AST folding.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from quill.core.outline import extract_outline_entries

_FENCE_PATTERN = re.compile(r"^(```|~~~)([^\n]*)\n(.*?)^\1[ \t]*$", re.MULTILINE | re.DOTALL)


@dataclass(frozen=True, slots=True)
class FoldableRegion:
    """A structural span that can be folded: heading section or code fence."""

    start: int
    end: int
    label: str
    level: int  # heading level (1-6), or 0 for a fenced code block


def extract_foldable_regions(text: str, markup_kind: str) -> list[FoldableRegion]:
    """Return every foldable region in *text*, ordered by start position.

    Heading regions and fenced-code-block regions are both detected and
    merged into a single position-ordered list; overlapping regions are
    possible (a fence inside a heading's section) and both remain valid,
    independently foldable, entries -- the smallest region containing the
    cursor is picked at fold-toggle time, not here.
    """
    regions: list[FoldableRegion] = []
    regions.extend(_heading_regions(text, markup_kind))
    regions.extend(_fence_regions(text))
    regions.sort(key=lambda region: (region.start, -region.end))
    return regions


def _heading_regions(text: str, markup_kind: str) -> list[FoldableRegion]:
    entries = extract_outline_entries(text, markup_kind)
    if not entries:
        return []
    regions: list[FoldableRegion] = []
    for index, entry in enumerate(entries):
        end = len(text)
        for later in entries[index + 1 :]:
            if later.level <= entry.level:
                end = later.position
                break
        if end <= entry.position:
            continue
        regions.append(
            FoldableRegion(start=entry.position, end=end, label=entry.title, level=entry.level)
        )
    return regions


def _fence_regions(text: str) -> list[FoldableRegion]:
    regions: list[FoldableRegion] = []
    for match in _FENCE_PATTERN.finditer(text):
        info_string = match.group(2).strip()
        label = f"code block ({info_string})" if info_string else "code block"
        regions.append(FoldableRegion(start=match.start(), end=match.end(), label=label, level=0))
    return regions


@dataclass(frozen=True, slots=True)
class _FoldAnchor:
    """What a fold remembers about its section besides two numbers."""

    level: int
    #: The section's first line: the heading itself, or the fence's opening line.
    head: str
    #: ``hash()`` of the whole section. Process-local, which is all a
    #: session-only fold needs; the text itself is not kept.
    body: int
    #: Which of the sections sharing this head and level it was, and how many
    #: there were: what tells two ``## Notes`` apart when neither has changed.
    ordinal: int
    siblings: int


def _head(text: str, region: FoldableRegion) -> str:
    stop = text.find("\n", region.start, region.end)
    return text[region.start : region.end if stop == -1 else stop]


class FoldSet(set[tuple[int, int]]):
    """The folded regions of one document, which follow their text through an edit.

    A fold used to be nothing but ``(start, end)``. Type one character above a
    folded section and those two numbers named a span no region has any more,
    so the section read as expanded; delete a section of the right length and
    they named a *different* section, which read as folded though nobody had
    folded it (#3223). Both editors kept folds this way.

    Still a set of ``(start, end)`` -- every reader of the old shape works
    unchanged -- but each member also remembers its section's heading line,
    its contents and which of several same-named sections it was.
    :meth:`sync` re-finds each one in the document as it is now and rewrites
    its key. A fold whose section cannot be told apart any longer is dropped:
    an expanded section is the truth about a section nobody is sure they
    folded, and a wrong "folded" is not.

    Call :meth:`sync` with the current text and regions before reading, and
    again after ``add``, which is what records a new member's section.
    """

    def __init__(self, *args: object) -> None:
        super().__init__(*args)  # type: ignore[arg-type]
        self._anchors: dict[tuple[int, int], _FoldAnchor] = {}

    def sync(self, text: str, regions: list[FoldableRegion]) -> int:
        """Re-find every fold in *text*; returns how many could not be found."""
        if not self:
            self._anchors.clear()
            return 0
        by_key = {(region.start, region.end): region for region in regions}
        families: dict[tuple[int, str], list[FoldableRegion]] = {}
        for region in regions:
            families.setdefault((region.level, _head(text, region)), []).append(region)
        kept: set[tuple[int, int]] = set()
        lost = 0
        for key in list(self):
            anchor = self._anchors.get(key)
            if anchor is None:
                # Just added by the caller, from these very regions.
                if key in by_key:
                    kept.add(key)
                else:
                    lost += 1
                continue
            found = self._find(text, anchor, families.get((anchor.level, anchor.head), []))
            if found is None:
                lost += 1
            else:
                kept.add((found.start, found.end))
        anchors: dict[tuple[int, int], _FoldAnchor] = {}
        for key in kept:
            region = by_key[key]
            head = _head(text, region)
            family = families[(region.level, head)]
            anchors[key] = _FoldAnchor(
                level=region.level,
                head=head,
                body=hash(text[region.start : region.end]),
                ordinal=family.index(region),
                siblings=len(family),
            )
        super().clear()
        super().update(kept)
        self._anchors = anchors
        return lost

    @staticmethod
    def _find(
        text: str, anchor: _FoldAnchor, family: list[FoldableRegion]
    ) -> FoldableRegion | None:
        if not family:
            return None  # the heading was retitled or removed
        same = [r for r in family if hash(text[r.start : r.end]) == anchor.body]
        if len(same) == 1:
            return same[0]
        if len(family) == anchor.siblings and anchor.ordinal < len(family):
            # As many same-named sections as before: it is the one in its old
            # place among them, edited inside or not.
            return family[anchor.ordinal]
        return None

    def clear(self) -> None:
        super().clear()
        self._anchors.clear()


def region_line_count(text: str, region: FoldableRegion) -> int:
    """Number of lines spanned by *region* within *text* (for announcements).

    A trailing newline ends the last line rather than starting an empty one,
    matching how a person would count lines when reading the block.
    """
    span = text[region.start : region.end]
    if not span:
        return 0
    return span.count("\n") + (0 if span.endswith("\n") else 1)


def smallest_region_containing(
    regions: list[FoldableRegion], position: int
) -> FoldableRegion | None:
    """The tightest-bound region containing *position*, or None.

    "Tightest" ties resolve to the one with the smallest span, so toggling
    fold on a code fence nested inside a heading section folds the fence
    alone, not the whole section.
    """
    containing = [r for r in regions if r.start <= position < r.end]
    if not containing:
        return None
    return min(containing, key=lambda r: r.end - r.start)


def next_region_boundary(regions: list[FoldableRegion], position: int) -> FoldableRegion | None:
    """The next region whose start is strictly after *position*, or None."""
    candidates = [r for r in regions if r.start > position]
    if not candidates:
        return None
    return min(candidates, key=lambda r: r.start)


def previous_region_boundary(regions: list[FoldableRegion], position: int) -> FoldableRegion | None:
    """The previous region whose start is strictly before *position*, or None."""
    candidates = [r for r in regions if r.start < position]
    if not candidates:
        return None
    return max(candidates, key=lambda r: r.start)
