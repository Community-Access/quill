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


def insert_toc(text: str) -> tuple[str, int]:
    """Return *text* with a TOC inserted, plus how many headings it contains.

    If the document contains a ``[TOC]`` marker on its own line, the TOC
    replaces that marker. Otherwise the TOC is inserted after the first
    heading (or at the top of the document if there is none).
    """
    headings = extract_headings(text)
    toc = generate_toc(text)
    if not toc:
        return text, 0
    lines = text.splitlines()
    for index, (line, fenced) in enumerate(zip(lines, fenced_lines(lines), strict=True)):
        if not fenced and line.strip() == TOC_MARKER:
            lines[index] = toc
            return "\n".join(lines), len(headings)
    if headings:
        insert_after = headings[0].line  # 1-based; insert after this line
        lines = lines[:insert_after] + ["", toc, ""] + lines[insert_after:]
    else:
        # The early return on line 139 already handles the
        # "no headings, no TOC" case (#343); this branch is unreachable
        # through generate_toc, but keep it for any future caller that
        # synthesises a non-empty toc for a heading-less document.
        lines = ["", toc, "", *lines]
    return "\n".join(lines), len(headings)


def apply_nl2br(text: str) -> str:
    """Preserve single line breaks by converting them to Markdown hard breaks.

    Within each paragraph (a run of non-blank lines), every line except the
    last gets a trailing Markdown hard-break (two spaces). Blank lines that
    separate paragraphs, and fenced code blocks (CommonMark ````` `` and
    ``~~~`` fences with three or more characters), are left untouched.
    """
    lines = text.splitlines(keepends=False)
    out: list[str] = []
    in_code = False
    open_fence_char: str | None = None
    open_fence_len = 0
    for index, line in enumerate(lines):
        fence = _match_fence(line)
        if fence is not None:
            char, length = fence
            if not in_code:
                in_code = True
                open_fence_char = char
                open_fence_len = length
            elif char == open_fence_char and length >= open_fence_len:
                in_code = False
                open_fence_char = None
                open_fence_len = 0
            out.append(line)
            continue
        if in_code or not line.strip():
            out.append(line)
            continue
        next_line = lines[index + 1] if index + 1 < len(lines) else ""
        if next_line.strip() and _match_fence(next_line) is None:
            out.append(line.rstrip() + "  ")
        else:
            out.append(line)
    return "\n".join(out)


def _match_fence(line: str) -> tuple[str, int] | None:
    """Return ``(char, length)`` for a CommonMark fence line, else None.

    Recognises 3+ backticks or tildes after up to three spaces of indent.
    """
    stripped = line.lstrip(" ")
    if not stripped:
        return None
    first = stripped[0]
    if first not in ("`", "~"):
        return None
    count = 0
    for char in stripped:
        if char == first:
            count += 1
        else:
            break
    if count < 3:
        return None
    return first, count


def describe_processing_status(profile_name: str, extension_names: list[str]) -> str:
    """Screen-reader-friendly summary line (PRD #257 section 13.4)."""
    if not extension_names:
        return f"Markdown profile: {profile_name}. No extensions enabled."
    count = len(extension_names)
    noun = "extension" if count == 1 else "extensions"
    names = ", ".join(extension_names)
    return f"Markdown profile: {profile_name}. {count} {noun} enabled: {names}."
