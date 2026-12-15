"""Speaker finding's last step: give each stretch of words to a voice.

A diarizer says *when* each voice spoke, as ``(start_s, end_s, speaker_index)``
spans; recognition says *what* was said, as timed paragraphs, cues or phrases.
This module joins the two by overlap: each stretch of words goes to the voice
that covers most of it, and voices are numbered in the order they are first
heard, so "Speaker 1" is whoever spoke first.

This is the one copy of that rule. It started life as
``quill.core.windows_dictation.post_passes.label_spans``, which now delegates
here and keeps its name and behaviour. (``quill.core.ai.diarization.
align_transcript_with_speakers`` solves the opposite problem -- it buckets
Whisper *words* into a cloud service's turns by word midpoint -- and is left
as it is.)

Pure; no wx, no sherpa-onnx.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Protocol

from quill.core.transcription.document import (
    UNKNOWN_SPEAKER_ID,
    Paragraph,
    Speaker,
    TranscriptDocument,
    Turn,
)

if TYPE_CHECKING:
    from quill.core.podcasts.transcripts import TranscriptCue

__all__ = [
    "VoiceSpan",
    "as_voice_spans",
    "assign_speakers",
    "cues_with_speakers",
    "speaker_numbers",
]

#: ``(start_s, end_s, speaker_index)``: one stretch of one voice, in seconds.
VoiceSpan = tuple[float, float, int]


class _TurnLike(Protocol):
    @property
    def start(self) -> float: ...
    @property
    def end(self) -> float: ...
    @property
    def speaker(self) -> int: ...


def as_voice_spans(turns: Sequence[_TurnLike]) -> list[VoiceSpan]:
    """``post_passes.Turn`` objects (or anything with start/end/speaker) as spans."""
    return [(float(t.start), float(t.end), int(t.speaker)) for t in turns]


def speaker_numbers(
    spans: Sequence[tuple[float, float]], voices: Sequence[VoiceSpan]
) -> list[int | None]:
    """For each ``(start_s, end_s)`` span, the 1-based number of the voice
    that overlaps it most, numbered in order of first appearance; None where
    no voice covers it. Ties go to the voice heard first."""
    numbers: dict[int, int] = {}
    for _start, _end, speaker in sorted(voices, key=lambda voice: voice[0]):
        numbers.setdefault(speaker, len(numbers) + 1)
    result: list[int | None] = []
    for start, end in spans:
        overlap: dict[int, float] = {}
        for voice_start, voice_end, speaker in voices:
            shared = min(end, voice_end) - max(start, voice_start)
            if shared > 0:
                overlap[speaker] = overlap.get(speaker, 0.0) + shared
        if not overlap:
            result.append(None)
            continue
        best = max(overlap, key=lambda key: (overlap[key], -numbers[key]))
        result.append(numbers[best])
    return result


def cues_with_speakers(
    cues: Sequence[TranscriptCue], voices: Sequence[VoiceSpan]
) -> list[TranscriptCue]:
    """*cues* (or phrases) relabelled "Speaker N" by overlap, ready for
    :func:`quill.core.transcription.build.from_cues`. A cue no voice covers
    keeps whatever speaker it had."""
    spans = [(cue.start_ms / 1000.0, max(cue.end_ms, cue.start_ms) / 1000.0) for cue in cues]
    labelled: list[TranscriptCue] = []
    for cue, number in zip(cues, speaker_numbers(spans, voices), strict=True):
        labelled.append(cue if number is None else replace(cue, speaker=f"Speaker {number}"))
    return labelled


def _paragraph_span(paragraph: Paragraph, following: int | None) -> tuple[float, float]:
    end = paragraph.end_ms
    if end <= paragraph.start_ms:
        end = following if following is not None and following > paragraph.start_ms else end
    return paragraph.start_ms / 1000.0, max(end, paragraph.start_ms) / 1000.0


def assign_speakers(doc: TranscriptDocument, voices: Sequence[VoiceSpan]) -> TranscriptDocument:
    """*doc* with every paragraph given to the voice it overlaps most.

    Paragraphs are regrouped into turns (consecutive paragraphs of one voice
    make one turn) and the speakers become "Speaker 1", "Speaker 2"... in
    order of first appearance. A paragraph no voice covers stays with the
    speaker before it (or after it, at the very start): an unlabelled
    paragraph mid-transcript would read as the previous speaker's anyway, so
    saying so is the honest reading. With no voices, *doc* is returned as is.
    """
    paragraphs = [p for turn in doc.turns for p in turn.paragraphs]
    if not voices or not paragraphs:
        return doc
    starts = [p.start_ms for p in paragraphs]
    spans = [
        _paragraph_span(p, starts[i + 1] if i + 1 < len(starts) else doc.meta.duration_ms)
        for i, p in enumerate(paragraphs)
    ]
    numbers = speaker_numbers(spans, voices)
    if all(number is None for number in numbers):
        return doc
    filled: list[int] = []
    last: int | None = None
    for number in numbers:
        last = number if number is not None else last
        filled.append(last if last is not None else 0)
    first_known = next(n for n in numbers if n is not None)
    filled = [n if n else first_known for n in filled]

    # Renumber by first appearance in the transcript, not in the voice list.
    order: dict[int, str] = {}
    for number in filled:
        order.setdefault(number, f"s{len(order) + 1}")
    speakers = {
        sid: Speaker(id=sid, label=f"Speaker {position}")
        for position, sid in enumerate(order.values(), start=1)
    }
    turns: list[Turn] = []
    group: list[Paragraph] = []
    group_speaker = UNKNOWN_SPEAKER_ID
    for paragraph, number in zip(paragraphs, filled, strict=True):
        sid = order[number]
        if group and sid != group_speaker:
            turns.append(_turn(group_speaker, group))
            group = []
        group_speaker = sid
        group.append(paragraph)
    if group:
        turns.append(_turn(group_speaker, group))
    return replace(doc, speakers=speakers, turns=tuple(turns))


def _turn(speaker_id: str, paragraphs: list[Paragraph]) -> Turn:
    end = max((p.end_ms for p in paragraphs), default=0)
    return Turn(
        speaker_id=speaker_id,
        start_ms=paragraphs[0].start_ms,
        end_ms=max(end, paragraphs[-1].start_ms),
        paragraphs=tuple(paragraphs),
    )
