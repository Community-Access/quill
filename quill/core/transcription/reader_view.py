"""What the transcript reader shows, line by line, and where each line points.

The reader is a read-only text box, so its whole model is lines: the caret's
line is the thing being read. This lays a :class:`TranscriptDocument` out the
way the plain-text renderer does (plan appendix C.4: "a heading is its own
line; each turn one line, ``Dana Lee: ...``"), and remembers for every line
the paragraph it shows, ``(turn, paragraph)``, or the section whose heading it
is. Everything the reader's keys do is a question about those two maps.

* The body is :func:`~quill.core.transcription.render_common.layout`, the
  same grouping every format uses, so the reader cannot disagree with a saved
  file about which section a turn belongs to.
* The front matter is the plain-text renderer's, minus the contents list
  (the Sections List, Ctrl+Shift+H, is the reader's contents).
* **Filtered** to one speaker, the view is that speaker's paragraphs only,
  under one line that says so; there are no headings to land on.
* **Say the speaker's name on every paragraph** is the render option
  ``repeat_speaker_on_continuation``; nothing else changes.

:func:`cue_starts` refines a paragraph's time to the cue the caret is in,
because a paragraph can run ninety seconds and "play from here" should mean
the sentence under the caret, as it did when the reader showed one cue a line.

Pure and wx-free.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import cached_property
from typing import TYPE_CHECKING

from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.navigate import Position
from quill.core.transcription.options import DEFAULT_OPTIONS, TranscriptRenderOptions
from quill.core.transcription.render_common import (
    AUTOMATIC_NOTICE,
    EMPTY_TRANSCRIPT,
    Line,
    layout,
    speaker_entries,
    stamp,
    subtitle,
    summary_paragraphs,
)

if TYPE_CHECKING:
    from quill.core.podcasts.transcripts import TranscriptCue

__all__ = ["ReaderView", "ViewLine", "build_view", "cue_starts", "reader_options"]


@dataclass(frozen=True, slots=True)
class ViewLine:
    """One line of the reader.

    ``position`` is the paragraph shown, ``section`` the index (into
    ``doc.sections``) of the heading shown, and ``body`` where the paragraph's
    own words begin, after any ``Name: `` label or continuation indent.
    """

    text: str
    position: Position | None = None
    section: int | None = None
    body: int = 0


@dataclass(frozen=True)
class ReaderView:
    """The lines, their text and the two maps."""

    doc: TranscriptDocument
    lines: tuple[ViewLine, ...]
    #: The speaker whose turns alone are shown, or None for everybody.
    speaker_filter: str | None = None

    @cached_property
    def text(self) -> str:
        """The whole view, lines joined by ``\\n`` (the text box's own form)."""
        return "\n".join(line.text for line in self.lines)

    @cached_property
    def starts(self) -> tuple[int, ...]:
        return tuple(self.line_starts())

    @cached_property
    def line_numbers(self) -> dict[Position, int]:
        return {row.position: n for n, row in enumerate(self.lines) if row.position is not None}

    def line_starts(self) -> list[int]:
        """The character index each line begins at, in :attr:`text`."""
        starts: list[int] = []
        offset = 0
        for line in self.lines:
            starts.append(offset)
            offset += len(line.text) + 1
        return starts

    def line_at(self, index: int) -> int:
        """The line holding character *index* (clamped to the text)."""
        return max(0, bisect_right(self.starts, index) - 1)

    def line_of(self, position: Position) -> int | None:
        """The line showing *position*, or None when this view does not show it."""
        return self.line_numbers.get(position)

    def position_at(self, line: int) -> Position | None:
        """The paragraph a line stands for.

        A paragraph line is itself; a heading is the first paragraph under it;
        the front matter is nothing (None).
        """
        if not 0 <= line < len(self.lines):
            return None
        here = self.lines[line]
        if here.position is not None:
            return here.position
        if here.section is None:
            return None
        for later in self.lines[line + 1 :]:
            if later.section is not None:
                return None
            if later.position is not None:
                return later.position
        return None

    def first_paragraph_line(self) -> int | None:
        return next((n for n, line in enumerate(self.lines) if line.position is not None), None)

    def heading_lines(self) -> list[int]:
        """Lines that are section headings with something under them."""
        return [
            n
            for n, line in enumerate(self.lines)
            if line.section is not None and self.position_at(n) is not None
        ]

    def line_for_position(self, position: Position) -> int | None:
        """The line for *position*, or the nearest shown line before it.

        In a filtered view the paragraph asked for may belong to somebody
        else; the line to land on is then this speaker's last one before it,
        or their first one when there is none.
        """
        exact = self.line_of(position)
        if exact is not None:
            return exact
        before = [
            n for n, line in enumerate(self.lines) if line.position and line.position < position
        ]
        if before:
            return before[-1]
        return self.first_paragraph_line()


def reader_options(*, repeat_speaker: bool = False) -> TranscriptRenderOptions:
    """The plain-text reading options, with the one setting the reader offers."""
    return replace(DEFAULT_OPTIONS, repeat_speaker_on_continuation=repeat_speaker)


def _written(line: Line) -> tuple[str, int]:
    """The plain-text renderer's line (render_text), and where its words begin."""
    if line.label:
        head = f"{line.label} ({line.time}): " if line.time else f"{line.label}: "
    elif line.time:
        head = f"  ({line.time}) " if line.continuation else f"({line.time}) "
    else:
        head = "  " if line.continuation else ""
    return head + line.text, len(head)


def _front_matter(doc: TranscriptDocument, options: TranscriptRenderOptions) -> list[ViewLine]:
    meta = doc.meta
    out = [ViewLine(meta.title.strip() or "Transcript")]
    if sub := subtitle(doc, plain=True):
        out.append(ViewLine(sub))
    if meta.automatic:
        out.append(ViewLine(AUTOMATIC_NOTICE))
    speakers = speaker_entries(doc, options)
    if speakers:
        out += [ViewLine(""), ViewLine("Section: Speakers"), *(ViewLine(s) for s in speakers)]
    summary = summary_paragraphs(doc, options)
    if summary:
        out += [ViewLine(""), ViewLine("Section: Summary"), *(ViewLine(s) for s in summary)]
    if options.actions and doc.extras.actions:
        out += [ViewLine(""), ViewLine("Section: Actions")]
        out += [ViewLine(" ".join(item.split())) for item in doc.extras.actions if item.strip()]
    return out


def _filtered(
    doc: TranscriptDocument, speaker_id: str, options: TranscriptRenderOptions
) -> list[ViewLine]:
    name = (doc.display_name(speaker_id) if options.show_speakers else "") or "this speaker"
    count = sum(1 for turn in doc.turns if turn.speaker_id == speaker_id)
    turns = "turn" if count == 1 else "turns"
    out = [ViewLine(f"Only {name}'s {count} {turns}. Press F or Escape to show everyone.")]
    one = replace(doc, turns=tuple(t for t in doc.turns if t.speaker_id == speaker_id), sections=())
    indexes = [i for i, t in enumerate(doc.turns) if t.speaker_id == speaker_id]
    positions = [(indexes[i], j) for i, t in enumerate(one.turns) for j in range(len(t.paragraphs))]
    lines = [line for block in layout(one, options) for line in block.lines]
    for position, line in zip(positions, lines, strict=True):
        text, body = _written(line)
        out.append(ViewLine(text, position=position, body=body))
    return out


def build_view(
    doc: TranscriptDocument,
    *,
    repeat_speaker: bool = False,
    speaker_filter: str | None = None,
    options: TranscriptRenderOptions | None = None,
) -> ReaderView:
    """Lay *doc* out for the reader."""
    options = options or reader_options(repeat_speaker=repeat_speaker)
    if speaker_filter is not None:
        return ReaderView(doc, tuple(_filtered(doc, speaker_filter, options)), speaker_filter)
    if (
        doc.turns
        and not doc.speakers
        and not doc.sections
        and not any(t.start_ms or t.end_ms for t in doc.turns)
    ):
        plain = tuple(
            ViewLine(p.text, position=(i, j))
            for i, t in enumerate(doc.turns)
            for j, p in enumerate(t.paragraphs)
        )
        if plain:
            return ReaderView(doc, plain)
    lines = _front_matter(doc, options)
    if not doc.turns:
        lines += [ViewLine(""), ViewLine("Section: Transcript"), ViewLine(EMPTY_TRANSCRIPT)]
        return ReaderView(doc, tuple(lines))
    # The same (start, position) list layout() builds, so each block's lines
    # pair with their positions in order: a turn stays under the section it
    # starts in, exactly as layout() places it.
    starts = [
        (turn.start_ms, (i, j))
        for i, turn in enumerate(doc.turns)
        for j in range(len(turn.paragraphs))
    ]
    sections = doc.sections
    blocks = layout(doc, options)
    section_index = 0
    for block in blocks:
        if block.section is None:
            if not block.lines:
                continue
            lines += [ViewLine(""), ViewLine("Section: Transcript")]
            first = sections[0].start_ms if sections else None
            positions = [p for s, p in starts if first is None or s < first]
        else:
            index = section_index
            section_index += 1
            end = sections[index + 1].start_ms if index + 1 < len(sections) else None
            begin = block.section.start_ms
            suffix = f", {stamp(begin)}" if options.show_heading_times else ""
            title = f"Section: {block.section.title}{suffix}"
            lines += [ViewLine(""), ViewLine(title, section=index)]
            positions = [p for s, p in starts if s >= begin and (end is None or s < end)]
        for position, line in zip(positions, block.lines, strict=True):
            text, body = _written(line)
            lines.append(ViewLine(text, position=position, body=body))
    return ReaderView(doc, tuple(lines))


def cue_starts(
    text: str, cues: Sequence[TranscriptCue], start_ms: int, end_ms: int
) -> list[tuple[int, int]]:
    """``(character index, cue start)`` for each cue whose words open a stretch of *text*.

    *text* is one paragraph's words; *cues* the transcript's cues. A cue
    counts only where its words come next in the paragraph, so a folded
    back-channel ("mm-hmm", which clean verbatim leaves out) is skipped rather
    than matched somewhere later. The first entry is always the paragraph's own
    start, so a caret anywhere has a time.
    """
    found = [(0, start_ms)]
    cursor = 0
    for cue in cues:
        if cue.start_ms < start_ms or (end_ms and cue.start_ms > end_ms):
            continue
        words = " ".join(cue.text.split())
        if not words:
            continue
        at = cursor + 1 if text.startswith(" ", cursor) and cursor else cursor
        if text.startswith(words, at):
            if at:
                found.append((at, cue.start_ms))
            cursor = at + len(words)
    return found
