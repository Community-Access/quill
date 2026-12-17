"""Find speakers: who spoke when in a recording, after its words are written.

Transcribe a Recording's **Find speakers** step (transcription plan, section 4
and appendix A.3). Once :class:`~quill.core.windows_dictation.file_transcribe.FileTranscriber`
has written every phrase, the decoded recording goes through sherpa-onnx's
offline speaker diarization (:func:`~quill.core.windows_dictation.post_passes.build_diarizer`,
the two models in :mod:`~quill.core.windows_dictation.model_catalog_speakers`)
and each phrase goes to the voice that covers most of it -- the shared rule in
:func:`quill.core.transcription.speakers.speaker_numbers`. Speakers are
"Speaker 1", "Speaker 2"... in the order they are first heard, and a paragraph
is split where the speaker changes, so the visible text can say who speaks.

The words are never at risk: one voice gives no labels at all, and models that
are missing or will not load leave the transcript exactly as it was, with one
sentence saying why and how to get them. A stop request is checked again
after the native call, even when the engine ignores the callback result.

Local only: nothing is sent anywhere. wx-free; sherpa-onnx is imported only
by :func:`real_diarizer`, so the tests run with a fake.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.transcription.speakers import (
    VoiceSpan,
    fold_small_voices,
    smooth_short_flips,
    speaker_numbers,
)
from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase

__all__ = [
    "FINDING_SPEAKERS",
    "ONE_VOICE",
    "SPEAKERS_FROM",
    "STOPPED_WITH_ERROR",
    "Diarize",
    "SpeakerFindingError",
    "VoicePrint",
    "find_speakers",
    "label_transcript",
    "real_diarizer",
    "real_voice_printer",
    "speaker_step",
    "speakers_missing_sentence",
]

#: The step's name, for a progress line or a status bar.
FINDING_SPEAKERS = "Finding speakers"
#: With Find speakers, the share of the progress the words take; speaker
#: finding takes the rest.
SPEAKERS_FROM = 0.5
#: Said (as the transcript's notice) when only one voice was heard.
ONE_VOICE = "Find speakers found only one voice, so the transcript has no speaker labels."

#: ``(samples, step) -> voices``: *step(done, total)* reports progress and
#: returns True to stop.
Diarize = Callable[[Any, Callable[[int, int], bool]], list[VoiceSpan]]
#: ``(start_s, end_s) -> voice print`` for a stretch of the recording, or None
#: when that stretch is too short or the print could not be made.
VoicePrint = Callable[[float, float], "Sequence[float] | None"]
#: The shortest stretch worth a voice print (a shorter one says too little).
_SHORTEST_PRINT_SECONDS = 0.5
#: Said when the diarizer fails; the error itself goes to the log, never the notice.
STOPPED_WITH_ERROR = (
    "Speakers were not found: speaker finding stopped with an error. The words are kept."
)

_log = logging.getLogger(__name__)


class SpeakerFindingError(CodedError):
    """Speakers could not be found. The message is a sentence."""

    code = "QUILL-DICTATION-SPEAKERS-FAILED"


def speakers_missing_sentence() -> str:
    """How to get the two models, for a person who asked for speakers."""
    from quill.core.windows_dictation.model_catalog_speakers import SPEAKER_FINDING
    from quill.core.windows_dictation.model_types import megabytes

    size = megabytes(SPEAKER_FINDING.download_bytes)
    return (
        "Speakers were not found: speaker finding needs its two models "
        f"({size} together), which are not on this computer. Check "
        "Find speakers in Transcribe a Recording to download them, or download them in "
        "Dictation Settings, Speech Models."
    )


def real_diarizer(speakers: int = 0) -> Diarize:
    """sherpa-onnx speaker finding with the downloaded models. *speakers* is
    how many took part, or 0 when not known (the clustering decides).

    Raises :class:`SpeakerFindingError` with a sentence when the models are
    missing or will not load."""
    from quill.core.windows_dictation.post_passes import (
        build_diarizer,
        speaker_model_paths,
        speaker_turns,
    )

    paths = speaker_model_paths()
    if paths is None:
        raise SpeakerFindingError(speakers_missing_sentence())
    try:
        from quill.core.windows_dictation.local_recognizer import _import_sherpa

        diarizer = build_diarizer(
            _import_sherpa(), paths[0], paths[1], speakers=speakers if speakers > 1 else -1
        )
    except Exception as error:  # noqa: BLE001 - said as a sentence; the words are kept
        _log.warning("speaker finding models did not load: %s", type(error).__name__)
        raise SpeakerFindingError(
            "Speakers were not found: the speaker finding models could not be loaded. "
            "Remove them in Dictation Settings, Speech Models, and download them again."
        ) from error

    def run(samples: Any, step: Callable[[int, int], bool]) -> list[VoiceSpan]:
        return [(t.start, t.end, t.speaker) for t in speaker_turns(diarizer, samples, step)]

    return run


def real_voice_printer(samples: Any) -> VoicePrint | None:
    """Voice prints for stretches of *samples*, from the downloaded TitaNet
    small model through sherpa-onnx, for the cleanup's fold
    (:func:`~quill.core.transcription.speakers.fold_small_voices`). None when
    the model is not here or will not load: the fold then goes by talk time."""
    from quill.core.windows_dictation.post_passes import speaker_model_paths

    paths = speaker_model_paths()
    if paths is None:
        return None
    try:
        from quill.core.windows_dictation.local_recognizer import _import_sherpa

        sherpa = _import_sherpa()
        extractor = sherpa.SpeakerEmbeddingExtractor(
            sherpa.SpeakerEmbeddingExtractorConfig(model=str(paths[1]), num_threads=2)
        )
    except Exception as error:  # noqa: BLE001 - the fold falls back to talk time
        _log.warning("voice prints unavailable: %s", type(error).__name__)
        return None

    def voice_print(start: float, end: float) -> Sequence[float] | None:
        if end - start < _SHORTEST_PRINT_SECONDS:
            return None
        try:
            stream = extractor.create_stream()
            stream.accept_waveform(16000, samples[int(start * 16000) : int(end * 16000)])
            stream.input_finished()
            return [float(v) for v in extractor.compute(stream)]
        except Exception:  # noqa: BLE001 - one missing print only weakens the fold
            return None

    return voice_print


def _with_notice(transcript: FileTranscript, sentence: str) -> FileTranscript:
    notice = " ".join(part for part in (transcript.notice, sentence) if part)
    return replace(transcript, notice=notice)


def find_speakers(
    transcript: FileTranscript,
    blocks: list[Any],
    *,
    speakers: int = 0,
    diarizer: Callable[[int], Diarize] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
    check: Callable[[], None] = lambda: None,
    report: Callable[[float], None] = lambda _fraction: None,
    printer: Callable[[Any], VoicePrint | None] | None = None,
) -> FileTranscript:
    """The step itself: *blocks* (the decoded 16 kHz recording, emptied here
    to free the memory) through the diarizer, then :func:`label_transcript`.

    *report(fraction)* follows the diarizer through the recording; *check()*
    raises the caller's own "stopped" once *cancelled()* says so. Missing or
    broken models, and a single voice, return *transcript* with a sentence in
    its notice -- never an error that would lose the words."""
    if not transcript.paragraphs:
        blocks.clear()
        return transcript

    stopped = False

    def step(done: int, total: int) -> bool:
        nonlocal stopped
        stopped = stopped or cancelled()
        if total > 0 and not stopped:
            report(min(1.0, done / total))
        return stopped

    check()
    try:
        diarize = (diarizer or real_diarizer)(speakers)
        import numpy as np

        samples = np.concatenate(blocks) if blocks else np.zeros(0, dtype=np.float32)
        blocks.clear()
        voices = diarize(samples, step)
        if stopped:
            # This engine may run to completion after Stop. Do not label
            # words or pass its result back to the writer.
            voices = []
        if voices:
            make_prints = printer or (real_voice_printer if diarizer is None else None)
            prints = make_prints(samples) if make_prints is not None else None
            labelled = label_transcript(
                transcript, voices, keep_at_least=speakers, voice_print=prints
            )
        else:
            labelled = transcript
    except SpeakerFindingError as error:
        check()
        return _with_notice(transcript, str(error.args[0]) if error.args else str(error))
    except Exception as error:  # noqa: BLE001 - a failed optional step never loses the words
        check()
        # The type identifies the failure without leaking paths or transcribed text.
        _log.warning("speaker finding failed: %s", type(error).__name__)
        return _with_notice(transcript, STOPPED_WITH_ERROR)
    finally:
        blocks.clear()
    check()
    return labelled if labelled.speakers else _with_notice(transcript, ONE_VOICE)


def speaker_step(
    transcript: FileTranscript,
    kept: list[Any],
    speakers: int = 0,
    diarizer: Callable[[int], Diarize] | None = None,
    *,
    progress: Callable[[float | None, float], None] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
    check: Callable[[], None] = lambda: None,
    stage: Callable[[str], None] | None = None,
) -> FileTranscript:
    """Transcribe a Recording's last step: *stage* hears :data:`FINDING_SPEAKERS`,
    and *progress(fraction, seconds)* moves on from :data:`SPEAKERS_FROM` to the
    end as the diarizer works through the recording."""
    if stage is not None:
        stage(FINDING_SPEAKERS)
    heard = transcript.audio_seconds
    last = [-1]

    def report(fraction: float) -> None:
        overall = min(0.99, SPEAKERS_FROM + (1.0 - SPEAKERS_FROM) * fraction)
        if progress is not None and int(overall * 100) != last[0]:
            last[0] = int(overall * 100)
            progress(overall, heard)

    report(0.0)
    return find_speakers(
        transcript,
        kept,
        speakers=speakers,
        diarizer=diarizer,
        cancelled=cancelled,
        check=check,
        report=report,
    )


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


def label_transcript(
    transcript: FileTranscript,
    voices: Sequence[VoiceSpan],
    *,
    keep_at_least: int = 0,
    voice_print: VoicePrint | None = None,
    cleanup: bool = True,
) -> FileTranscript:
    """*transcript* with each phrase given to a speaker, and paragraphs split
    where the speaker changes. Unchanged when fewer than two voices speak.

    Before numbering, the cleanup runs (PRD 5.6): a voice with under 4 percent
    of the talk time joins the voice closest to it by *voice_print* (by talk
    time without one), never below *keep_at_least* voices, and a phrase under
    two seconds between two phrases of one other voice takes theirs. The
    newer model's exact pieces skip it (*cleanup* False): it would undo a
    quick reply that model hears correctly."""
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
    durations = [max(0.0, end - start) for start, end in spans]
    span_print = None
    if voice_print is not None:
        printer = voice_print

        def span_print(index: int) -> Sequence[float] | None:
            return printer(*spans[index])

    if cleanup:
        filled = fold_small_voices(filled, durations, span_print, keep_at_least=keep_at_least)
        filled = smooth_short_flips(filled, durations)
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
