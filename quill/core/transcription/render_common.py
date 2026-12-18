"""What every transcript renderer agrees on, before any markup.

The Markdown and plain-text renderers (and Word and HTML) differ only
in how they *write* a line. Which paragraphs carry a speaker label, which
carry a time, which are continuations, what the subtitle says and where the
summary goes are decided here once, so the formats cannot drift apart.

Pure and wx-free.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass, field

from quill.core.counted import plural
from quill.core.podcasts.transcript_export import timestamp
from quill.core.radio.audio_tracks import language_name
from quill.core.transcription.document import Section, TranscriptDocument
from quill.core.transcription.options import TranscriptRenderOptions

__all__ = [
    "AUTOMATIC_NOTICE",
    "EMPTY_TRANSCRIPT",
    "Block",
    "Line",
    "duration_words",
    "extras_position",
    "language_words",
    "layout",
    "recorded_date",
    "speaker_entries",
    "stamp",
    "subtitle",
    "summary_paragraphs",
]

AUTOMATIC_NOTICE = "This transcript was made automatically from the audio, so expect mistakes."
EMPTY_TRANSCRIPT = "Nothing was transcribed."

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def stamp(ms: int) -> str:
    """``3:42`` or ``1:02:03``: the one written time form (``timestamp()``)."""
    return timestamp(ms)


@dataclass(frozen=True, slots=True)
class Line:
    """One paragraph as written: a label (or ""), a time (or ""), the words."""

    label: str
    time: str
    text: str
    continuation: bool
    #: Source turn and paragraph, even when the preceding section was empty.
    position: tuple[int, int] | None = field(default=None, compare=False, repr=False)


@dataclass(frozen=True, slots=True)
class Block:
    """A section heading (None for turns before any section) and its lines."""

    section: Section | None
    lines: tuple[Line, ...]


def duration_words(ms: int | None) -> str:
    """``58 minutes``, ``1 hour 5 minutes``, ``45 seconds``; "" when unknown."""
    if not ms or ms <= 0:
        return ""
    if ms < 60_000:
        return plural(max(1, round(ms / 1000)), "second")
    hours, minutes = divmod(round(ms / 60_000), 60)
    parts = []
    if hours:
        parts.append(plural(hours, "hour"))
    if minutes or not hours:
        parts.append(plural(minutes, "minute"))
    return " ".join(parts)


def recorded_date(created: str) -> str:
    """The date part of an ISO ``created`` stamp, or the stamp as given."""
    text = created.strip()
    match = _DATE.match(text)
    return match.group(0) if match else text


def language_words(tag: str) -> str:
    return language_name(tag) if tag.strip() else ""


def speaker_entries(doc: TranscriptDocument, options: TranscriptRenderOptions) -> list[str]:
    """The speakers list (``Dana Lee, host``), or [] when it is not written.

    Written only with speakers shown and two or more of them (C.5.6).
    """
    if not options.show_speakers or len(doc.speakers) < 2:
        return []
    return [speaker.described for speaker in doc.speakers_in_order()]


def summary_paragraphs(doc: TranscriptDocument, options: TranscriptRenderOptions) -> list[str]:
    if options.summary == "off":
        return []
    text = doc.extras.summary.strip()
    if not text:
        return []
    return [" ".join(part.split()) for part in re.split(r"\n\s*\n", text) if part.strip()]


def extras_position(options: TranscriptRenderOptions) -> str:
    """Where the summary group goes: "top" or "bottom" (actions go with it)."""
    return "bottom" if options.summary == "bottom" else "top"


def subtitle(doc: TranscriptDocument, *, markdown: bool = False, plain: bool = False) -> str:
    """Share metadata and ordering while preserving the plain-text C.5.5 style."""
    meta = doc.meta
    show = meta.show.strip()
    parts = (
        f"*{show}*" if markdown and show else show,
        duration_words(meta.duration_ms),
        f"recorded {recorded_date(meta.created)}" if meta.created.strip() else "",
        "" if plain else language_words(meta.language),
    )
    line = (", " if plain else " · ").join(part for part in parts if part)
    return line + "." if plain and line else line


def extra_groups(
    doc: TranscriptDocument, options: TranscriptRenderOptions
) -> list[tuple[str, list[str], bool]]:
    """Heading, nonempty items, and whether the items form a list."""
    groups = []
    summary = summary_paragraphs(doc, options)
    if summary:
        groups.append(("Summary", summary, False))
    for heading, values, enabled in (
        ("Actions", doc.extras.actions, options.actions),
        ("Highlights", doc.extras.highlights, options.highlights),
    ):
        items = [" ".join(item.split()) for item in values if item.strip()]
        if enabled and items:
            groups.append((heading, items, True))
    if options.keywords and doc.extras.keywords:
        groups.append(("Keywords", [", ".join(doc.extras.keywords)], False))
    return groups


def _paragraph_text(paragraph_text: str, asides: list[str]) -> str:
    words = " ".join(paragraph_text.split())
    return " ".join([words, *asides]) if asides else words


def layout(doc: TranscriptDocument, options: TranscriptRenderOptions) -> list[Block]:
    """The transcript body, grouped by section, with labels and times decided."""
    interval_ms = options.interval_minutes * 60_000
    next_due = 0
    starts = [section.start_ms for section in doc.sections]
    # Slot zero is the introduction. Keep a slot for every heading, including
    # empty headings and those with the same start as the following one.
    groups: list[list[Line]] = [[] for _ in range(len(starts) + 1)]
    for turn_index, turn in enumerate(doc.turns):
        # A turn stays whole, even when the next section begins mid-sentence.
        group = groups[bisect_right(starts, turn.start_ms)]
        name = doc.display_name(turn.speaker_id) if options.show_speakers else ""
        for position, paragraph in enumerate(turn.paragraphs):
            continuation = position > 0
            if options.timestamps == "turn":
                timed = not continuation
            elif options.timestamps == "paragraph":
                timed = True
            elif options.timestamps == "interval":
                timed = paragraph.start_ms >= next_due
                if timed:
                    next_due = (paragraph.start_ms // interval_ms + 1) * interval_ms
            else:
                timed = False
            asides: list[str] = []
            if options.verbatim == "full":
                for aside in paragraph.asides:
                    who = doc.display_name(aside.speaker_id) if options.show_speakers else ""
                    asides.append(f"[{who}: {aside.text}]" if who else f"[{aside.text}]")
            show_label = bool(name) and (not continuation or options.repeat_speaker_on_continuation)
            line = Line(
                label=name if show_label else "",
                time=stamp(paragraph.start_ms) if timed else "",
                text=_paragraph_text(paragraph.text, asides),
                continuation=continuation,
                position=(turn_index, position),
            )
            group.append(line)

    blocks: list[Block] = []
    if groups[0] or not doc.sections:
        blocks.append(Block(None, tuple(groups[0])))
    for index, section in enumerate(doc.sections, start=1):
        blocks.append(Block(section, tuple(groups[index])))
    return blocks
