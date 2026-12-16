"""One read-only transcript session, independent of wx and any media player."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import cached_property
from typing import NamedTuple

from quill.core.podcasts.transcripts import (
    TranscriptCue,
    cue_at,
    cues_to_podcast_json,
    cues_to_srt,
    cues_to_vtt,
)
from quill.core.transcription import edit, navigate, reader_store
from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.export import normalise_format, render
from quill.core.transcription.navigate import Position
from quill.core.transcription.options import TranscriptRenderOptions
from quill.core.transcription.reader_view import ReaderView, build_view, cue_starts


def _has_time(doc: TranscriptDocument) -> bool:
    return any(t.start_ms or t.end_ms for t in doc.turns)


class Anchor(NamedTuple):
    """A place relative to the words, independent of labels and line endings."""

    position: Position | None
    section: int | None
    body_offset: int
    original_offset: int


@dataclass
class ReaderSession:
    view: ReaderView
    options: TranscriptRenderOptions
    store: reader_store.TranscriptStore | None
    cues: tuple[TranscriptCue, ...]
    previous_mode: str = "headings"

    @classmethod
    def open(
        cls,
        doc: TranscriptDocument,
        *,
        store: reader_store.TranscriptStore | None = None,
        cues: Sequence[TranscriptCue] = (),
        options: TranscriptRenderOptions | None = None,
        legacy: str = "",
    ) -> ReaderSession:
        saved, stored_cues = store.load_source() if store else (None, ())
        cues = cues or stored_cues
        doc = saved or doc
        chosen = options or reader_store.load_options(legacy)
        previous = (
            chosen.timestamps if chosen.timestamps != "none" else reader_store.visible_timestamps()
        )
        shown = chosen if _has_time(doc) else replace(chosen, timestamps="none")
        return cls(build_view(doc, options=shown), chosen, store, tuple(cues), previous)

    @property
    def doc(self) -> TranscriptDocument:
        return self.view.doc

    def anchor(self, offset: int) -> Anchor:
        line = self.view.line_at(offset)
        row = self.view.lines[line]
        body = max(0, offset - self.view.starts[line] - row.body)
        return Anchor(row.position, row.section, body, offset)

    def restore(self, anchor: Anchor) -> int:
        if anchor.section is not None:
            for index, row in enumerate(self.view.lines):
                if row.section == anchor.section:
                    return self.view.starts[index] + min(len(row.text), anchor.body_offset)
        if anchor.position is not None:
            number = self.view.line_for_position(anchor.position)
            if number is not None:
                row = self.view.lines[number]
                return self.view.starts[number] + min(len(row.text), row.body + anchor.body_offset)
        return min(len(self.view.text), anchor.original_offset)

    def position(self, offset: int) -> Position | None:
        return self.view.position_at(self.view.line_at(offset))

    def speaker(self, offset: int) -> str:
        position = self.position(offset)
        return self.doc.turns[position[0]].speaker_id if position is not None else ""

    @cached_property
    def timed(self) -> bool:
        return _has_time(self.doc)

    @property
    def shown_options(self) -> TranscriptRenderOptions:
        return self.options if self.timed else replace(self.options, timestamps="none")

    @cached_property
    def _groups(self) -> dict[Position, range]:
        """Match phrases in source order. Two voices can start at the same time."""
        result: dict[Position, range] = {}
        index = 0
        for i, turn in enumerate(self.doc.turns):
            for j, para in enumerate(turn.paragraphs):
                first = index
                cursor = 0
                while index < len(self.cues) and cursor < len(para.text):
                    cue = self.cues[index]
                    if cue.start_ms > para.end_ms:
                        break
                    words = " ".join(cue.text.split())
                    if words and para.text.startswith(words, cursor):
                        cursor += len(words) + 1
                    index += 1
                result[(i, j)] = range(first, index)
        return result

    def _times(self, position: Position) -> list[tuple[int, int]]:
        turn, part = position
        p = self.doc.turns[turn].paragraphs[part]
        return cue_starts(
            p.text, [self.cues[i] for i in self._groups[position]], p.start_ms, p.end_ms
        )

    def time_at(self, offset: int) -> int | None:
        if not self.timed:
            return None
        anchor = self.anchor(offset)
        if anchor.section is not None:
            return self.doc.sections[anchor.section].start_ms
        if anchor.position is None:
            return None
        return next(
            start
            for char, start in reversed(self._times(anchor.position))
            if char <= anchor.body_offset
        )

    def cue_index(self, offset: int) -> int:
        ms = self.time_at(offset)
        if ms is None:
            return -1
        pos = self.anchor(offset).position
        if pos is not None:
            rows = self._groups[pos]
            if rows:
                return next((i for i in reversed(rows) if self.cues[i].start_ms <= ms), rows.start)
        return cue_at(self.cues, ms)

    def offset_for_time(self, ms: int) -> int | None:
        if not self.timed:
            return None
        pos = navigate.position_for_time(self.doc, max(0, ms))
        if pos is None:
            return None
        line = self.view.line_for_position(pos)
        if line is None:
            return None
        if self.view.lines[line].position != pos:
            return self.view.starts[line]
        times = self._times(pos)
        i = max(0, bisect_right([t for _, t in times], ms) - 1)
        if times[i][0] == 0:
            return self.view.starts[line]
        return self.view.starts[line] + self.view.lines[line].body + times[i][0]

    def move(self, offset: int, command: str) -> int | None:
        """A line to read (including its label), with no focus or playback side effect."""
        forward = command.startswith("next")
        line = self.view.line_at(offset)
        if command in ("previous_section", "next_section"):
            headings = self.view.heading_lines()
            if forward:
                choices = (n for n in headings if n > line)
            else:
                choices = (n for n in reversed(headings) if n < line)
            return next((self.view.starts[n] for n in choices), None)
        position = self.view.position_at(line)
        if position is None:
            rows = self.view.lines
            search = range(line + 1, len(rows)) if forward else range(line - 1, -1, -1)
            return next((self.view.starts[n] for n in search if rows[n].position), None)
        step = {
            "next_speaker_change": navigate.next_speaker_change,
            "previous_speaker_change": navigate.previous_speaker_change,
            "next_same_speaker": navigate.next_turn_by_same_speaker,
            "previous_same_speaker": navigate.previous_turn_by_same_speaker,
        }[command]
        target = step(self.doc, position)
        index = self.view.line_of(target) if target is not None else None
        return self.view.starts[index] if index is not None else None

    def where(self, offset: int) -> str:
        pos = self.position(offset)
        if pos is None:
            return self.view.lines[self.view.line_at(offset)].text or "Between sections."
        return navigate.where_am_i(self.doc, pos, at_ms=self.time_at(offset), timed=self.timed)

    def apply_options(self, chosen: TranscriptRenderOptions) -> None:
        """Keep this view usable even if saving the default fails."""
        if chosen.timestamps != "none":
            self.previous_mode = chosen.timestamps
        self.options = chosen
        self.view = build_view(
            self.doc, options=self.shown_options, speaker_filter=self.view.speaker_filter
        )
        reader_store.save_options(chosen)

    def filter_to(self, speaker: str | None) -> None:
        self.view = build_view(self.doc, options=self.shown_options, speaker_filter=speaker)

    def rename(self, speaker: str, name: str, *, merge: str = "") -> None:
        """Persist first, so a failed save never announces an edit that did not stick."""
        if any(ord(ch) < 32 or ch in "\u2028\u2029" for ch in name) or len(name) > 160:
            raise edit.SpeakerEditError("Enter a single name up to 160 characters.")
        changed = (
            edit.merge_speakers(self.doc, merge, speaker)
            if merge
            else edit.rename_speaker(self.doc, speaker, name)
        )
        visible = self.view.speaker_filter
        if visible == speaker and merge:
            visible = merge
        self._keep_document(changed, visible)

    def apply_outline(self, changed: TranscriptDocument) -> None:
        """Preserve timings, original text and the current filter after approval."""
        if changed.turns != self.doc.turns or changed.meta != self.doc.meta:
            raise ValueError("An outline cannot change the recording or its words.")
        self._keep_document(changed, self.view.speaker_filter)

    def _keep_document(self, changed: TranscriptDocument, visible: str | None) -> None:
        updated = build_view(changed, options=self.shown_options, speaker_filter=visible)
        if self.store is not None:
            saved = self.store.load()
            if saved is not None and saved != self.doc:
                raise OSError("This transcript changed. Reopen it before making another edit.")
            self.store.save(changed, cues=self.cues)
        self.view = updated
        self.__dict__.pop("_groups", None)

    def labelled_cues(self, options: TranscriptRenderOptions | None = None) -> list[TranscriptCue]:
        """Keep supplied timings exactly, even when text and timestamps are hidden."""
        chosen = options or self.options
        out: list[TranscriptCue] = []
        if not self.cues:
            for turn in self.doc.turns:
                label = self.doc.display_name(turn.speaker_id) if chosen.show_speakers else ""
                for para in turn.paragraphs:
                    out.append(TranscriptCue(para.start_ms, para.end_ms, para.text, label))
            return out
        names = {
            i: self.doc.display_name(self.doc.turns[t].speaker_id)
            for (t, _), rows in self._groups.items()
            for i in rows
        }
        for i, cue in enumerate(self.cues):
            who = names.get(i, cue.speaker) if chosen.show_speakers else ""
            out.append(replace(cue, speaker=who))
        return out

    def export(self, fmt: str, options: TranscriptRenderOptions | None = None) -> str | bytes:
        """Export every turn. A temporary filter never truncates an export."""
        kind = normalise_format(fmt)
        chosen = options or self.options
        if not self.timed:
            if kind == "txt" and not self.doc.sections and not self.doc.speakers:
                return build_view(self.doc, options=self.shown_options).text
            if kind in ("vtt", "srt", "json"):
                raise ValueError("This transcript has no caption timings.")
            chosen = replace(chosen, timestamps="none")
        if self.cues and kind in ("vtt", "srt", "json"):
            write = {"vtt": cues_to_vtt, "srt": cues_to_srt, "json": cues_to_podcast_json}[kind]
            return write(self.labelled_cues(chosen))
        return render(self.doc, kind, chosen)
