"""A transcript as plain text: UTF-8, CRLF (plan appendix C.5.5).

::

    Episode 212: Screen Readers at Work
    The Accessible Desk, 58 minutes, recorded 2026-12-10.
    This transcript was made automatically from the audio, so expect mistakes.

    Section: Speakers
    Dana Lee, host

    Section: Long documents, 3:42
    Dana Lee: Let's start with...
    Sam Ortiz: Headings, every time...
      The second thing is paragraphs...

One turn per line, so Down arrow is the next turn. A blank line comes only
before a section, so on a braille display a blank line means "new section".
No ``#``, ``*`` or ``>``; the "Section:" prefix avoids all-caps headings.
Continuations are indented two spaces with no repeated label (BANA's play
format). Turns before the first section, or a transcript with no sections at
all, sit under "Section: Transcript", so they never run on from the header.

Pure and wx-free. The text is rendered from the model, never by stripping
the Markdown, so a heading cannot end up looking like any other line.
"""

from __future__ import annotations

from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.options import DEFAULT_OPTIONS, TranscriptRenderOptions
from quill.core.transcription.render_common import (
    AUTOMATIC_NOTICE,
    EMPTY_TRANSCRIPT,
    Line,
    duration_words,
    extras_position,
    layout,
    recorded_date,
    speaker_entries,
    stamp,
    summary_paragraphs,
)

__all__ = ["CRLF", "render_text"]

CRLF = "\r\n"


def _line(line: Line) -> str:
    if line.label:
        if line.time:
            return f"{line.label} ({line.time}): {line.text}"
        return f"{line.label}: {line.text}"
    body = f"({line.time}) {line.text}" if line.time else line.text
    return f"  {body}" if line.continuation else body


def _heading(title: str, start_ms: int, options: TranscriptRenderOptions) -> str:
    if options.show_heading_times:
        return f"Section: {title}, {stamp(start_ms)}"
    return f"Section: {title}"


def _extras(doc: TranscriptDocument, options: TranscriptRenderOptions) -> list[str]:
    out: list[str] = []
    summary = summary_paragraphs(doc, options)
    if summary:
        out += ["", "Section: Summary", *summary]
    groups = (
        ("Actions", doc.extras.actions, options.actions),
        ("Highlights", doc.extras.highlights, options.highlights),
    )
    for title, items, wanted in groups:
        if wanted and items:
            out += ["", f"Section: {title}"]
            out += [" ".join(item.split()) for item in items]
    if options.keywords and doc.extras.keywords:
        out += ["", "Section: Keywords", ", ".join(doc.extras.keywords)]
    return out


def render_text(doc: TranscriptDocument, options: TranscriptRenderOptions = DEFAULT_OPTIONS) -> str:
    """*doc* as plain text with CRLF line endings, ending in one CRLF."""
    meta = doc.meta
    out: list[str] = [meta.title.strip() or "Transcript"]
    subtitle = [
        part
        for part in (
            meta.show.strip(),
            duration_words(meta.duration_ms),
            f"recorded {recorded_date(meta.created)}" if meta.created.strip() else "",
        )
        if part
    ]
    if subtitle:
        out.append(", ".join(subtitle) + ".")
    if meta.automatic:
        out.append(AUTOMATIC_NOTICE)

    speakers = speaker_entries(doc, options)
    if speakers:
        out += ["", "Section: Speakers", *speakers]
    at_bottom = extras_position(options) == "bottom"
    if not at_bottom:
        out += _extras(doc, options)
    if options.wants_contents(len(doc.sections)):
        out += ["", "Section: Contents"]
        for section in doc.sections:
            if options.show_heading_times:
                out.append(f"{section.title}, {stamp(section.start_ms)}")
            else:
                out.append(section.title)

    if not doc.turns:
        out += ["", "Section: Transcript", EMPTY_TRANSCRIPT]
    for block in layout(doc, options):
        if block.section is None:
            if not block.lines:
                continue
            out += ["", "Section: Transcript"]
        else:
            out += ["", _heading(block.section.title, block.section.start_ms, options)]
        out += [_line(line) for line in block.lines]
    if at_bottom:
        out += _extras(doc, options)
    return CRLF.join(_one_line(line) for line in out) + CRLF


def _one_line(line: str) -> str:
    """*line* with any stray line break or run of spaces collapsed; the
    two-space continuation indent is kept."""
    indent = "  " if line.startswith("  ") else ""
    return indent + " ".join(line.split())
