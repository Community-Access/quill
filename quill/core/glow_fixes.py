"""GLOW's built-in automatic fixes, kept to what is safe to change unasked.

Moved out of :mod:`quill.core.glow` for #4704 Rows 8 and 9, which found three
ways the old fixes changed meaning:

- the heading-space fix turned a ``#hashtag`` line into a heading, and rewrote
  ``#include`` and shell comments inside fenced code;
- trimming trailing whitespace deleted Markdown hard line breaks (two or more
  spaces at the end of a line that continues the paragraph);
- the HTML alt fix put ``alt=""`` after a self-closing ``/`` (``<img src=x /
  alt="">``) and treated ``data-alt=`` as if it were ``alt=``.

Each fix leaves code untouched and returns plain descriptions, which
``glow.fix_text`` wraps. No ``wx``.
"""

from __future__ import annotations

import re

__all__ = ["HAS_ALT", "fix_markup"]

#: An ``alt`` attribute itself, never ``data-alt`` or ``x-alt``.
HAS_ALT = re.compile(r"(?<![\w:-])alt\s*=", re.IGNORECASE)

_FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
# Two or more tags, or one lowercase or digit-led tag ("#a11y"); "#Title" is
# still a heading that lost its space.
_HASHTAGS_ONLY = re.compile(r"^\s*(?:#[^\s#]+(?:\s+#[^\s#]+)+|#[a-z0-9][^\s#]*)\s*$")
_HEADING_NO_SPACE = re.compile(r"^(#{1,6})([^\s#])")


def _code_lines(lines: list[str]) -> set[int]:
    """Indexes of lines inside (or fencing) a fenced code block."""
    inside: set[int] = set()
    fence = ""
    for index, line in enumerate(lines):
        match = _FENCE.match(line)
        if fence:
            inside.add(index)
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = ""
        elif match:
            fence = match.group(1)
            inside.add(index)
    return inside


def _trim_trailing_whitespace(text: str, *, markdown: bool) -> str:
    lines = text.split("\n")
    code = _code_lines(lines) if markdown else set()
    out: list[str] = []
    for index, line in enumerate(lines):
        ending = "\r" if line.endswith("\r") else ""
        body = line[:-1] if ending else line
        stripped = body.rstrip(" \t")
        following = lines[index + 1].strip() if index + 1 < len(lines) else ""
        hard_break = markdown and body.endswith("  ") and stripped.strip() != "" and following != ""
        if index in code or hard_break:
            out.append(line)
        else:
            out.append(stripped + ending)
    return "\n".join(out)


def _fix_markdown(text: str) -> tuple[str, list[str]]:
    lines = text.split("\n")
    code = _code_lines(lines)
    changed = False
    for index, line in enumerate(lines):
        if index in code or _HASHTAGS_ONLY.match(line):
            continue
        fixed = _HEADING_NO_SPACE.sub(r"\1 \2", line, count=1)
        if fixed != line:
            lines[index] = fixed
            changed = True
    notes = ["Inserted missing spaces after Markdown heading markers"] if changed else []
    return "\n".join(lines), notes


def _add_alt(match: re.Match[str]) -> str:
    attributes = match.group(1).strip()
    closing = ""
    if attributes.endswith("/"):
        attributes, closing = attributes[:-1].rstrip(), " /"
    space = " " if attributes else ""
    return f'<img{space}{attributes} alt=""{closing}>'


def _fix_html(text: str) -> tuple[str, list[str]]:
    notes: list[str] = []
    updated = re.sub(
        r"<html\b(?![^>]*\blang\s*=)([^>]*)>",
        r'<html lang="en"\1>',
        text,
        count=1,
        flags=re.IGNORECASE,
    )
    if updated != text:
        notes.append('Added lang="en" to the html element')
    before = updated
    updated = re.sub(
        r"<img\b([^>]*)>",
        lambda m: m.group(0) if HAS_ALT.search(m.group(1)) else _add_alt(m),
        updated,
        flags=re.IGNORECASE,
    )
    if updated != before:
        notes.append("Added empty alt attributes to img elements missing alt text")
    return updated, notes


def fix_markup(text: str, markup: str) -> tuple[str, list[str]]:
    """``(fixed text, what was done)`` for plain, ``markdown`` or ``html`` text."""
    notes: list[str] = []
    updated = _trim_trailing_whitespace(text, markdown=markup == "markdown")
    if updated != text:
        notes.append("Trimmed trailing whitespace")
    if markup == "markdown":
        updated, more = _fix_markdown(updated)
        notes.extend(more)
    elif markup == "html":
        updated, more = _fix_html(updated)
        notes.extend(more)
    return updated, notes
