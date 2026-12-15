"""A transcript as Markdown, the canonical form (plan appendix C.5.3).

::

    # Episode 212: Screen Readers at Work

    *The Accessible Desk* · 58 minutes · recorded 2026-12-10 · English

    > This transcript was made automatically from the audio, so expect mistakes.

    ## Speakers / ## Summary / ## Contents ([TOC]) / ## Transcript

    ### Welcome (0:00)

    **Dana Lee:** Welcome back...

    The second thing is paragraphs...      <- a continuation: no repeated label

One paragraph per turn (P in NVDA and JAWS), headings for sections only, the
section time in its heading, and a per-turn time *after* the name
(``**Sam Ortiz** (4:10): ...``). ``[TOC]`` is the existing marker from
:mod:`quill.core.markdown_extensions`, written at four or more sections.

Pure and wx-free.
"""

from __future__ import annotations

import re

from quill.core.markdown_extensions import TOC_MARKER
from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.options import DEFAULT_OPTIONS, TranscriptRenderOptions
from quill.core.transcription.render_common import (
    AUTOMATIC_NOTICE,
    EMPTY_TRANSCRIPT,
    Line,
    duration_words,
    extras_position,
    language_words,
    layout,
    recorded_date,
    speaker_entries,
    stamp,
    summary_paragraphs,
)

__all__ = ["render_markdown"]

_SEPARATOR = " · "  # a middle dot, as in C.5.3
#: A line starting with one of these would become a heading, quote or list.
_BLOCK_START = re.compile(r"^(#|>|[-+*]\s|\d+[.)]\s)")


def _escape(text: str) -> str:
    return "\\" + text if _BLOCK_START.match(text) else text


def _line(line: Line, options: TranscriptRenderOptions) -> str:
    bold = options.label_style == "bold"
    if line.label:
        if line.time:
            name = f"**{line.label}**" if bold else line.label
            return f"{name} ({line.time}): {line.text}"
        return f"**{line.label}:** {line.text}" if bold else f"{line.label}: {line.text}"
    if line.time:
        return f"({line.time}) {line.text}"
    return _escape(line.text)


def _heading(title: str, start_ms: int, options: TranscriptRenderOptions) -> str:
    if options.show_heading_times:
        return f"{title} ({stamp(start_ms)})"
    return title


def _extras(doc: TranscriptDocument, options: TranscriptRenderOptions) -> list[str]:
    out: list[str] = []
    summary = summary_paragraphs(doc, options)
    if summary:
        out += ["## Summary", ""]
        for paragraph in summary:
            out += [paragraph, ""]
    groups = (
        ("Actions", doc.extras.actions, options.actions),
        ("Highlights", doc.extras.highlights, options.highlights),
    )
    for title, items, wanted in groups:
        if wanted and items:
            out += [f"## {title}", ""]
            out += [f"- {' '.join(item.split())}" for item in items]
            out.append("")
    if options.keywords and doc.extras.keywords:
        out += ["## Keywords", "", ", ".join(doc.extras.keywords), ""]
    return out


def render_markdown(
    doc: TranscriptDocument, options: TranscriptRenderOptions = DEFAULT_OPTIONS
) -> str:
    """*doc* as a Markdown document, ending in one newline."""
    meta = doc.meta
    out: list[str] = [f"# {meta.title.strip() or 'Transcript'}", ""]
    subtitle = [
        part
        for part in (
            f"*{meta.show.strip()}*" if meta.show.strip() else "",
            duration_words(meta.duration_ms),
            f"recorded {recorded_date(meta.created)}" if meta.created.strip() else "",
            language_words(meta.language),
        )
        if part
    ]
    if subtitle:
        out += [_SEPARATOR.join(subtitle), ""]
    if meta.automatic:
        out += [f"> {AUTOMATIC_NOTICE}", ""]

    speakers = speaker_entries(doc, options)
    if speakers:
        out += ["## Speakers", ""]
        out += [f"- {entry}" for entry in speakers]
        out.append("")
    at_bottom = extras_position(options) == "bottom"
    if not at_bottom:
        out += _extras(doc, options)
    if options.wants_contents(len(doc.sections)):
        out += ["## Contents", "", TOC_MARKER, ""]

    out += ["## Transcript", ""]
    if not doc.turns:
        out += [EMPTY_TRANSCRIPT, ""]
    for block in layout(doc, options):
        if block.section is not None:
            out += [f"### {_heading(block.section.title, block.section.start_ms, options)}", ""]
        for line in block.lines:
            out += [_line(line, options), ""]
    if at_bottom:
        out += _extras(doc, options)
    return "\n".join(out).rstrip("\n") + "\n"
