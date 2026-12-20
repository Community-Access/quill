"""Deterministic Markdown structure tools (issue #257).

QUILL's only table-of-contents generator used to be the AI agent profile in
``assistant_agents.py`` (``agent_id="toc"``), which sends the document to a
language model. That is useful, but it means a screen-reader user with AI
disabled — or simply working offline, or wanting a result that is guaranteed
to match the headings exactly — had no way to get a table of contents at all.

This module is the non-AI alternative: ``generate_toc`` builds a table of
contents purely by parsing ATX (``#``) headings, with no network call and no
model in the loop. It is deterministic, so the same document always produces
the same TOC, and it is wired into the ``core.markdown_profiles`` feature
(category ``"markdown"``), not ``future.ai``.

The slug algorithm mirrors :func:`quill.core.browser_preview._slugify` so a
generated TOC's links match the heading ``id`` attributes the preview
renderer already produces.

No ``wx`` imports; pure data and string processing, fully unit-tested.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from quill.core.markdown_breaks import add_hard_break
from quill.core.markdown_fences import fenced_lines

_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.*?)\s*$")
_SLUG_RE = re.compile(r"[^a-zA-Z0-9]+")


def slugify(value: str) -> str:
    """Slugify a heading title the same way the preview renderer does."""
    normalized = _SLUG_RE.sub("-", value.strip().lower()).strip("-")
    return normalized or "section"


@dataclass(frozen=True, slots=True)
class Heading:
    line: int  # 1-based
    level: int  # 1-6
    title: str
    slug: str  # de-duplicated, stable within one document


def extract_headings(text: str) -> list[Heading]:
    """Return every ATX heading in *text*, in document order, with unique slugs.

    Lines inside fenced code are not headings (#3056): a ``# comment`` in a
    bash block used to become a TOC link and a "level skipped" warning.
    """
    seen: dict[str, int] = {}
    headings: list[Heading] = []
    lines = text.splitlines()
    for line_no, (line, fenced) in enumerate(zip(lines, fenced_lines(lines), strict=True), start=1):
        match = None if fenced else _HEADING_RE.match(line)
        if not match:
            continue
        level = len(match.group(1))
        title = match.group(2).strip()
        base_slug = slugify(title)
        count = seen.get(base_slug, 0)
        seen[base_slug] = count + 1
        slug = base_slug if count == 0 else f"{base_slug}-{count + 1}"
        headings.append(Heading(line=line_no, level=level, title=title, slug=slug))
    return headings


@dataclass(frozen=True, slots=True)
class MarkdownDiagnostic:
    severity: str  # "info" | "warning"
    message: str
    line: int = 0


def check_heading_structure(text: str) -> list[MarkdownDiagnostic]:
    """Phase-1 accessibility checks for heading structure (PRD #257 section 14.3)."""
    headings = extract_headings(text)
    diagnostics: list[MarkdownDiagnostic] = []
    if not headings:
        return diagnostics
    if headings[0].level != 1:
        diagnostics.append(
            MarkdownDiagnostic(
                "warning",
                f"Document starts with a level {headings[0].level} heading "
                "instead of a level 1 heading.",
                headings[0].line,
            )
        )
    previous_level = headings[0].level
    for heading in headings[1:]:
        if heading.level > previous_level + 1:
            diagnostics.append(
                MarkdownDiagnostic(
                    "warning",
                    f"Heading level skipped from {previous_level} to {heading.level} "
                    f'at "{heading.title}".',
                    heading.line,
                )
            )
        if not heading.title:
            diagnostics.append(MarkdownDiagnostic("warning", "Empty heading found.", heading.line))
        previous_level = heading.level
    return diagnostics


TOC_MARKER = "[TOC]"


def generate_toc(text: str, *, min_level: int = 1, max_level: int = 6) -> str:
    """Build a nested Markdown bullet list of links from *text*'s headings.

    Only headings within ``[min_level, max_level]`` are included. Returns an
    empty string when no headings are found.
    """
    headings = [h for h in extract_headings(text) if min_level <= h.level <= max_level]
    if not headings:
        return ""
    base_level = min(h.level for h in headings)
    lines = []
    for heading in headings:
        indent = "  " * (heading.level - base_level)
        safe_title = (
            heading.title
            .replace("[", "\\[")
            .replace("]", "\\]")
            .replace("(", "\\(")
            .replace(")", "\\)")
        )
        lines.append(f"{indent}- [{safe_title}](#{heading.slug})")
    return "\n".join(lines)


def _split_terminated(text: str) -> tuple[list[str], list[str], str]:
    """Split *text* into line bodies and each line's own terminator (#3058).

    ``splitlines()`` and ``"\\n".join`` dropped the final newline and turned
    every CRLF into LF; keeping each terminator lets a rewrite put back exactly
    what was there. Also returns the newline for new lines: the document's
    first terminator, or LF when it has none.
    """
    bodies: list[str] = []
    endings: list[str] = []
    for raw in text.splitlines(keepends=True):
        body = raw.rstrip("\r\n")
        bodies.append(body)
        endings.append(raw[len(body) :])
    newline = next((ending for ending in endings if ending), "\n")
    return bodies, endings, newline


def _join_terminated(bodies: list[str], endings: list[str]) -> str:
    return "".join(body + ending for body, ending in zip(bodies, endings, strict=True))


def insert_toc(text: str) -> tuple[str, int]:
    """Return *text* with a TOC inserted, plus how many headings it contains.

    If the document contains a ``[TOC]`` marker on its own line, the TOC
    replaces that marker. Otherwise the TOC is inserted after the first
    heading (or at the top of the document if there is none). The final
    newline and the document's line endings are kept (#3058).
    """
    headings = extract_headings(text)
    toc = generate_toc(text)
    if not toc:
        return text, 0
    lines, endings, newline = _split_terminated(text)
    toc = toc.replace("\n", newline)
    for index, (line, fenced) in enumerate(zip(lines, fenced_lines(lines), strict=True)):
        if not fenced and line.strip() == TOC_MARKER:
            lines[index] = toc
            return _join_terminated(lines, endings), len(headings)
    if headings:
        insert_after = headings[0].line  # 1-based; insert after this line
        heading_ending = endings[insert_after - 1]
        endings[insert_after - 1] = heading_ending or newline
        lines[insert_after:insert_after] = ["", toc, ""]
        endings[insert_after:insert_after] = [newline, newline, heading_ending]
    else:
        # The early return above already handles the "no headings, no TOC"
        # case (#343); this branch is unreachable through generate_toc, but
        # keep it for any future caller that synthesises a non-empty toc for
        # a heading-less document.
        lines[0:0] = ["", toc, ""]
        endings[0:0] = [newline, newline, newline]
    return _join_terminated(lines, endings), len(headings)


#: A line that opens a block of its own (heading, list item, quote, table
#: row) or ends the one above it (setext underline, thematic break).
_BLOCK_START_RE = re.compile(
    r"^ {0,3}(?:#{1,6}(?:[ \t]|$)|[-+*][ \t]|\d{1,9}[.)][ \t]|>|\|"
    r"|=+[ \t]*$|-+[ \t]*$|\*{3,}[ \t]*$|_{3,}[ \t]*$)"
)


def apply_nl2br(text: str, style: object = "backslash") -> str:
    """Preserve single line breaks by converting them to Markdown hard breaks.

    Within each paragraph (a run of non-blank lines), every line except the
    last gets a hard break written in *style* -- the
    ``markdown_hard_break_style`` setting, backslash by default; see
    :mod:`quill.core.markdown_breaks` for why (#3058). A line that already
    ends in either spelling is converted, never doubled. Left untouched:
    blank lines, fenced code (the shared
    :func:`~quill.core.markdown_fences.fenced_lines` tracker), heading and
    table lines, and a line followed by a new block (heading, list item,
    quote or table row) -- a break there would print a stray backslash.
    Each line's own terminator and the final newline are kept.
    """
    lines, endings, _newline = _split_terminated(text)
    fenced = fenced_lines(lines)
    for index, line in enumerate(lines[:-1]):
        next_line = lines[index + 1]
        if fenced[index] or fenced[index + 1] or not line.strip() or not next_line.strip():
            continue
        if _HEADING_RE.match(line) or line.lstrip().startswith("|"):
            continue
        if _BLOCK_START_RE.match(next_line):
            continue
        lines[index] = add_hard_break(line, style)
    return _join_terminated(lines, endings)


def describe_processing_status(profile_name: str, extension_names: list[str]) -> str:
    """Screen-reader-friendly summary line (PRD #257 section 13.4)."""
    if not extension_names:
        return f"Markdown profile: {profile_name}. No extensions enabled."
    count = len(extension_names)
    noun = "extension" if count == 1 else "extensions"
    names = ", ".join(extension_names)
    return f"Markdown profile: {profile_name}. {count} {noun} enabled: {names}."
