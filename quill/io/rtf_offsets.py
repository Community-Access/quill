"""Markdown offset and formatting queries that do not re-read the document.

Split from :mod:`quill.io.rtf_model` (GATE-11) for #4713 row 40. That module
still exports the three public functions; they delegate here.

Both editors ask these questions while somebody is typing or arrowing: "what
is the formatting here?" on every caret move when caret formatting is
announced, and the markup-to-visible mapping for Reveal Codes and highlights.
Each answer used to run :func:`~quill.io.rtf_model.analyze_markdown` over the
whole document, which builds one object per visible character -- several times
per keystroke, for the same text.

Two changes:

* **One parse per revision.** :func:`analysis_for` keeps the last analysis and
  hands it back while the text is the same, so every query between two edits
  shares one parse. Documents past :data:`CACHE_LIMIT` characters are analysed
  as before and not kept, because their map is too large to hold on to.
* **The formatting at the caret reads one line.** :func:`format_at` classifies
  the document's lines (the ``:::`` blocks a line sits in) and then walks only
  the line the caret is on. The line classification is kept per revision too.

It also corrects two answers that were wrong on any document with more than
one line, because the old lookups indexed the per-character list by visible
offset although that list has no entry for a line break:

* the formatting reported at the caret drifted one character later for every
  line above it, so on line three the word before a bold run read as bold;
* a visible offset that is a line break mapped to the end of the document.

wx-free and strict-typed.
"""

from __future__ import annotations

import bisect
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quill.io.rtf_model import InlineFormat, MarkdownAnalysis

__all__ = [
    "CACHE_LIMIT",
    "analysis_for",
    "format_at",
    "forget",
    "markdown_to_plain",
    "plain_to_markdown",
    "segment_index_at_plain",
]

#: The longest document whose analysis is kept between queries. Its map holds
#: one entry per character, so a very large document is not worth holding.
CACHE_LIMIT = 2_000_000

# One entry each: the editors ask about the document in front, again and again.
# A tuple swapped in one assignment, so a reader on another thread sees either
# the old pair or the new one, never half of each.
_analysis: tuple[str, Any] | None = None
_lines: tuple[str, list[int], list[tuple[str, dict[str, object]]]] | None = None


def forget() -> None:
    """Drop what is kept (tests, and a host that wants the memory back)."""
    global _analysis, _lines
    _analysis = None
    _lines = None


def analysis_for(markdown: str, build: Callable[[str], MarkdownAnalysis]) -> MarkdownAnalysis:
    """The analysis of *markdown*: the kept one while the text is the same."""
    global _analysis
    kept = _analysis
    if kept is not None and (kept[0] is markdown or kept[0] == markdown):
        found: MarkdownAnalysis = kept[1]
        return found
    analysis = build(markdown)
    _analysis = (markdown, analysis) if len(markdown) <= CACHE_LIMIT else None
    return analysis


def segment_index_at_plain(segments: list[Any], plain_offset: int) -> int:
    """The index of the segment at *plain_offset*, or of the nearest before it.

    The list has one entry per visible character and none for a line break, so
    a visible offset is not an index into it; the offsets are in order, so the
    entry is found by bisection. ``-1`` when there are no segments.
    """
    if not segments:
        return -1
    index = bisect.bisect_right(segments, plain_offset, key=lambda s: s.plain_offset) - 1
    return max(index, 0)


def markdown_to_plain(markdown: str, offset: int) -> int:
    """Map a caret offset in the markup string to the visible-text offset."""
    from quill.io.rtf_model import analyze_markdown

    analysis = analyze_markdown(markdown)
    return analysis.md_to_plain[min(max(offset, 0), len(markdown))]


def plain_to_markdown(markdown: str, plain_offset: int) -> int:
    """Map a visible-text caret offset back to the markup string.

    A visible character maps to itself in the markup; a line break to the
    line break; the end of the visible text to the end of the markup.
    """
    from quill.io.rtf_model import analyze_markdown

    analysis = analyze_markdown(markdown)
    target = min(max(plain_offset, 0), len(analysis.plain_text))
    if target >= len(analysis.plain_text):
        return len(markdown)
    segments = analysis.segments
    index = segment_index_at_plain(segments, target)
    if index >= 0 and segments[index].plain_offset == target:
        return int(segments[index].md_offset)
    # A line break: the last markup position that maps to it is the break
    # itself (markup after a line's last visible character maps to it too,
    # and comes before it).
    return max(bisect.bisect_right(analysis.md_to_plain, target) - 1, 0)


def _line_table(markdown: str) -> tuple[list[int], list[tuple[str, dict[str, object]]]]:
    """Where each line starts, and what kind of line it is with its block."""
    global _lines
    kept = _lines
    if kept is not None and (kept[0] is markdown or kept[0] == markdown):
        return kept[1], kept[2]
    from quill.io.rtf_model import _classify_lines

    lines = markdown.split("\n")
    starts: list[int] = []
    position = 0
    for line in lines:
        starts.append(position)
        position += len(line) + 1
    kinds = list(_classify_lines(lines))
    _lines = (markdown, starts, kinds) if len(markdown) <= CACHE_LIMIT else None
    return starts, kinds


def format_at(markdown: str, offset: int) -> InlineFormat:
    """The :class:`~quill.io.rtf_model.InlineFormat` in effect at a markup caret offset.

    The caret reports the formatting of the character to its left on its own
    line (the run it is extending). At the start of a line, where there is
    none, it reports the line's first character, so the start of a heading
    says heading rather than whatever ended the paragraph above. A line with
    no visible text reports what the line itself is (a heading, a list item,
    its block's alignment); a ``:::`` line reports nothing.
    """
    from quill.io.rtf_model import InlineFormat, _Attrs, _line_prefix, _walk_inline

    if not markdown:
        return InlineFormat()
    offset = min(max(offset, 0), len(markdown))
    starts, kinds = _line_table(markdown)
    row = bisect.bisect_right(starts, offset) - 1
    kind, block = kinds[row]
    if kind != "content":
        return InlineFormat()
    start = starts[row]
    end = starts[row + 1] - 1 if row + 1 < len(starts) else len(markdown)
    style, level, bullet, content_offset, content = _line_prefix(markdown[start:end])
    chars: list[str] = []
    rel_md: list[int] = []
    attrs: list[Any] = []
    _walk_inline(content, 0, _Attrs(), chars, rel_md, attrs)
    caret = offset - start - content_offset
    # The last visible character that starts before the caret; the first one
    # when the caret is at or before it.
    index = max(bisect.bisect_left(rel_md, caret) - 1, 0)
    attr = attrs[index] if attrs else _Attrs()
    return InlineFormat(
        bold=attr.bold,
        italic=attr.italic,
        href=attr.href,
        heading_level=level if style == "heading" else 0,
        bullet=bullet,
        underline=attr.underline,
        strike=attr.strike,
        superscript=attr.superscript,
        subscript=attr.subscript,
        font_family=attr.font_family,
        font_size_pt=attr.font_size_pt,
        color=attr.color,
        highlight=attr.highlight,
        align=block["align"],  # type: ignore[arg-type]
        named_style=block["named_style"],  # type: ignore[arg-type]
        line_spacing=block["line_spacing"],  # type: ignore[arg-type]
        space_before=block["space_before"],  # type: ignore[arg-type]
        space_after=block["space_after"],  # type: ignore[arg-type]
        indent=block["indent"],  # type: ignore[arg-type]
        first_line_indent=block["first_line_indent"],  # type: ignore[arg-type]
    )
