"""Find speakers: labelling a transcript from who spoke when.

Transcribe a Recording's **Find speakers** (transcription plan, section 4)
finds the speakers before the words with NVIDIA's Nemotron-3 model
(:mod:`~quill.core.windows_dictation.speakers_first`); this module turns its
voices into the transcript's labels. Each phrase goes to the voice that covers
most of it -- the shared rule in
:func:`quill.core.transcription.speakers.speaker_numbers` -- and a phrase no
voice covers takes the voice before it. Speakers are "Speaker 1", "Speaker 2"...
in the order they are first heard, and a paragraph is split where the speaker
changes, so the visible text can say who speaks.

The words are never at risk: one voice gives no labels at all, and a missing
model leaves the transcript as it was, with one sentence saying how to get it
(:func:`speakers_missing_sentence`).

The earlier pair (pyannote segmentation with TitaNet small, run after the
words) and its cleanup were retired on 2026-12-17 (speaker-finding T11).

Local only: nothing is sent anywhere. wx-free.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

from quill.core.transcription.speakers import VoiceSpan, speaker_numbers
from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase

__all__ = [
    "FINDING_SPEAKERS",
    "ONE_VOICE",
    "Diarize",
    "label_transcript",
    "nemotron_diarizer",
    "speakers_missing_sentence",
]

#: The step's name, for a progress line or a status bar.
FINDING_SPEAKERS = "Finding speakers"
#: Said (as the transcript's notice) when only one voice was heard.
ONE_VOICE = "Find speakers found only one voice, so the transcript has no speaker labels."


def speakers_missing_sentence() -> str:
    """How to get the speaker model, for a person who asked for speakers."""
    from quill.core.windows_dictation.model_catalog_speakers import SPEAKER_FINDING_NEMOTRON
    from quill.core.windows_dictation.model_types import megabytes

    size = megabytes(SPEAKER_FINDING_NEMOTRON.download_bytes)
    return (
        f"Speakers were not found: speaker finding needs its model ({size}), which is not "
        "on this computer. Check Find speakers in Transcribe a Recording to download it, "
        "or download it in Dictation Settings, Speech Models."
    )


#: ``(samples, step(done, total) -> stop?) -> voices``: who spoke when in a
#: 16 kHz mono recording, for a caller that wants spans rather than a transcript
#: (gemini_speaker_match.py, on the short overlaps between Gemini's pieces).
Diarize = Callable[[Any, Callable[[int, int], bool]], list[VoiceSpan]]


def nemotron_diarizer() -> Diarize:
    """The Nemotron-3 speaker model as a :data:`Diarize`, opened once. Raises
    ``RuntimeError`` when it is not on this computer."""
    from quill.core.transcription import sortformer
    from quill.core.windows_dictation.speakers_nemotron import nemotron_folder, nemotron_ready

    if not nemotron_ready():
        raise RuntimeError("Speaker finding (Nemotron) is not on this computer.")
    session = sortformer.open_session(nemotron_folder())

    def diarize(samples: Any, step: Callable[[int, int], bool]) -> list[VoiceSpan]:
        stopped = [False]

        def should_stop() -> bool:
            stopped[0] = stopped[0] or bool(step(0, 1))
            return stopped[0]

        found = sortformer.diarize(samples, session, should_stop=should_stop)
        return [] if found is None else sortformer.voice_spans(found.probs)

    return diarize


def _with_notice(transcript: FileTranscript, sentence: str) -> FileTranscript:
    notice = " ".join(part for part in (transcript.notice, sentence) if part)
    return replace(transcript, notice=notice)


def _filled(numbers: Sequence[int | None]) -> list[int] | None:
    """Each phrase's voice, a phrase no voice covers taking the one before it
    (the one after it, at the very start); None when no voice covers any."""
    first = next((n for n in numbers if n is not None), None)
    if first is None:
        return None
    out: list[int] = []
    last = first
    for number in numbers:
        last = number if number is not None else last
        out.append(last)
    return out


def _capitalised(text: str) -> str:
    return text[:1].upper() + text[1:] if text[:1].islower() else text


def label_transcript(transcript: FileTranscript, voices: Sequence[VoiceSpan]) -> FileTranscript:
    """*transcript* with each phrase given to a speaker, and paragraphs split
    where the speaker changes. Unchanged when fewer than two voices speak.

    *voices* are the speaker model's exact pieces, so nothing is smoothed: the
    earlier pair's cleanup (folding small voices, smoothing short flips) would
    undo a quick reply that Nemotron hears correctly, and it went with that
    pair on 2026-12-17."""
    units: list[tuple[int, Phrase | None]] = []  # (paragraph index, phrase)
    spans: list[tuple[float, float]] = []
    for index, (paragraph, span) in enumerate(
        zip(transcript.paragraphs, transcript.spans(), strict=True)
    ):
        if paragraph.phrases:
            for phrase in paragraph.phrases:
                units.append((index, phrase))
                spans.append((phrase.start, max(phrase.start, phrase.end)))
        else:
            units.append((index, None))
            spans.append(span)
    filled = _filled(speaker_numbers(spans, voices)) if units else None
    if filled is None:
        return transcript
    order: dict[int, str] = {}
    for number in filled:
        order.setdefault(number, f"Speaker {len(order) + 1}")
    if len(order) < 2:
        return transcript
    labels = [order[number] for number in filled]

    by_paragraph: dict[int, list[tuple[Phrase | None, str]]] = {}
    for (index, unit), label in zip(units, labels, strict=True):
        by_paragraph.setdefault(index, []).append((unit, label))
    paragraphs: list[Paragraph] = []
    for index, paragraph in enumerate(transcript.paragraphs):
        mine = by_paragraph[index]
        if not paragraph.phrases:
            paragraphs.append(replace(paragraph, speaker=mine[0][1]))
            continue
        groups: list[tuple[str, list[Phrase]]] = []
        for found, label in mine:
            assert found is not None
            labelled = replace(found, speaker=label)
            if groups and groups[-1][0] == label:
                groups[-1][1].append(labelled)
            else:
                groups.append((label, [labelled]))
        if len(groups) == 1:
            label, phrases = groups[0]
            paragraphs.append(replace(paragraph, phrases=tuple(phrases), speaker=label))
            continue
        for label, phrases in groups:
            text = _capitalised(" ".join(p.text for p in phrases))
            paragraphs.append(Paragraph(phrases[0].start, text, tuple(phrases), label))
    return replace(transcript, paragraphs=tuple(paragraphs))
