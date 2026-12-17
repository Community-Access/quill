"""Use the installed Find speakers model on the short overlaps of Gemini pieces.

A shared word with matching timing is already good evidence. For unmatched
voices, run the local Nemotron-3 speaker model on just the overlap and join labels only where
the same voice maps to exactly one label on each side. No model download,
saved voice profile or additional service call. When recognition is uncertain
leave the labels separate so a reviewer can correct them.
"""

from __future__ import annotations

import wave
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from quill.core.speech.gemini_transcribe_words import GeminiWord, SeamEvidence, match_by_words
from quill.core.transcription.speakers import VoiceSpan, speaker_numbers
from quill.core.windows_dictation.file_speakers import Diarize


def _unambiguous(
    words: tuple[GeminiWord, ...], start_ms: int, voices: list[VoiceSpan]
) -> dict[int, str]:
    spans = [((word.start_ms - start_ms) / 1000, (word.end_ms - start_ms) / 1000) for word in words]
    labels: dict[int, set[str]] = defaultdict(set)
    ids: dict[str, set[int]] = defaultdict(set)
    for word, number in zip(words, speaker_numbers(spans, voices), strict=True):
        if number is not None and word.speaker:
            labels[number].add(word.speaker)
            ids[word.speaker].add(number)
    return {
        number: label
        for number, names in labels.items()
        if len(names) == 1
        for label in names
        if len(ids[label]) == 1
    }


@dataclass
class OverlapMatcher:
    """One local model instance per recording, loaded only for ambiguous joins."""

    cancelled: Callable[[], bool]
    diarize: Diarize | None = None
    unavailable: bool = False

    def __call__(self, evidence: SeamEvidence) -> dict[str, str]:
        from quill.core.windows_dictation.file_speakers import nemotron_diarizer
        from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled

        result = match_by_words(evidence)
        if self.cancelled():
            raise TranscriptionCancelled("Transcription stopped.")
        path = evidence.audio_path
        if (
            path is None
            or self.unavailable
            or not evidence.before
            or not evidence.after
            or not (0 < evidence.end_ms - evidence.start_ms <= 10_000)
            or all(word.speaker in result for word in evidence.after if word.speaker)
        ):
            return result
        try:
            import numpy as np

            if self.diarize is None:
                self.diarize = nemotron_diarizer()
            with wave.open(str(path), "rb") as wav:
                if (wav.getframerate(), wav.getsampwidth(), wav.getnchannels()) != (16000, 2, 1):
                    return result
                wav.setpos(evidence.start_ms * 16)
                raw = wav.readframes((evidence.end_ms - evidence.start_ms) * 16)
            samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
            voices = self.diarize(samples, lambda *_: self.cancelled())
        except Exception:  # noqa: BLE001 - labels must never cost the person their transcript
            self.unavailable = True
            voices = []
        if self.cancelled():
            raise TranscriptionCancelled("Transcription stopped.")
        earlier = _unambiguous(evidence.before, evidence.start_ms, voices)
        later = _unambiguous(evidence.after, evidence.start_ms, voices)
        for number, label in later.items():
            known = earlier.get(number)
            if known and label not in result and known not in result.values():
                result[label] = known
        return result
