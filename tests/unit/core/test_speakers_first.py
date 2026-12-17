"""Find speakers, speakers first (speakers_first.py): the newer model runs
before the words, each phrase is cut where the speaker changes, and a failure
keeps the words. Every heavy piece is a fake."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation.audio_file import RATE, AudioSource
from quill.core.windows_dictation.file_segments import Segment
from quill.core.windows_dictation.file_speakers import FINDING_SPEAKERS
from quill.core.windows_dictation.file_transcribe import (
    FileJob,
    FileTranscriber,
    FileTranscript,
    TranscriptionCancelled,
)
from quill.core.windows_dictation.speakers_first import (
    FIRST_SHARE,
    NEWER_MODEL_FAILED,
    TRANSCRIBING,
    begin_speakers_first,
)

np = pytest.importorskip("numpy")


def _source(seconds: float) -> AudioSource:
    def blocks() -> Any:
        whole = int(seconds * RATE)
        for start in range(0, whole, RATE):
            yield np.zeros(min(RATE, whole - start), dtype=np.float32)

    return AudioSource(Path("talk.mp3"), seconds, "fake", blocks)


class _Phrases:
    """Fixed phrases ``(start, length, word)``; each sample carries a marker
    for its word, so a cut piece still says its own word back."""

    def __init__(self, phrases: list[tuple[float, float, list[str]]]) -> None:
        self._phrases = list(phrases)
        self.heard = 0
        self.words: dict[int, str] = {}

    def _due(self, final: bool) -> list[Segment]:
        out = []
        while self._phrases:
            start, length, words = self._phrases[0]
            if not final and (start + length) * RATE > self.heard:
                break
            self._phrases.pop(0)
            samples = np.zeros(int(length * RATE), dtype=np.float32)
            step = len(samples) // len(words)
            for i, word in enumerate(words):  # one word per equal slice
                marker = len(self.words) + 1
                self.words[marker] = word
                samples[i * step : (i + 1) * step] = marker
            out.append(Segment(int(start * RATE), samples))
        return out

    def accept(self, samples: Any) -> list[Segment]:
        self.heard += len(samples)
        return self._due(False)

    def finish(self) -> list[Segment]:
        return self._due(True)


class _Found:
    """A diarization: *turns* ``(start, end, slot)`` in seconds."""

    def __init__(self, seconds: float, turns: list[tuple[float, float, int]]) -> None:
        frames = int(seconds * 100)
        self.probs = np.zeros((frames, 8), np.float32)
        for start, end, slot in turns:
            self.probs[int(start * 100) : int(end * 100), slot] = 0.9
        self.voice_prints = np.eye(8, 512, dtype=np.float32)
        self.voice_frames = np.ones(8)


def _transcribe(
    phrases: list[tuple[float, float, list[str]]],
    turns: list[tuple[float, float, int]] | Exception,
    *,
    seconds: float = 20.0,
    model: str = "moonshine",
    stop_in_speakers: bool = False,
    count: int = 0,
) -> tuple[FileTranscript, dict[str, Any]]:
    detector = _Phrases(phrases)
    seen: dict[str, Any] = {"stages": [], "progress": [], "sent": 0}

    def engine(_job: FileJob) -> tuple[Any, str]:
        def recognise(samples: Any) -> str:
            seen["sent"] += 1
            markers = [int(v) for v in dict.fromkeys(np.asarray(samples)) if v]
            return " ".join(detector.words[m] for m in markers) + "."

        return recognise, ""

    def run(samples: Any, session: Any, *, should_stop: Any, report: Any) -> Any:
        assert session == "session" and len(samples) == int(seconds * RATE)
        report(0.5)
        if should_stop():
            return None
        if isinstance(turns, Exception):
            raise turns
        report(1.0)
        return _Found(seconds, turns)

    def first(*args: Any) -> Any:
        return begin_speakers_first(*args, ready=lambda: True, opener=lambda: "session", run=run)

    transcriber = FileTranscriber(
        FileJob(Path("talk.mp3"), model, find_speakers=True, speaker_count=count),
        opener=lambda _path: _source(seconds),
        segmenter=lambda: detector,
        engine=engine,
        speakers_first=first,
    )

    def cancelled() -> bool:  # Stop once the model has reported half way
        return stop_in_speakers and 0.0 < max(seen["progress"] or [0.0]) <= FIRST_SHARE

    transcript = transcriber.run(
        lambda fraction, _heard: seen["progress"].append(fraction),
        cancelled,
        seen["stages"].append,
    )
    return transcript, seen


def _who(transcript: FileTranscript) -> list[tuple[str, str]]:
    return [(p.speaker, p.text) for p in transcript.paragraphs]


def test_a_speaker_change_mid_phrase_is_cut_where_it_was_said() -> None:
    phrases = [(1.0, 4.0, ["Hello", "there"]), (6.0, 4.0, ["fine", "thanks"])]
    # The second person cuts in at 8 s, half way through the second phrase.
    transcript, seen = _transcribe(phrases, [(1.0, 5.0, 0), (6.0, 8.0, 0), (8.0, 10.0, 3)])
    assert _who(transcript) == [
        ("Speaker 1", "Hello there. Fine."),
        ("Speaker 2", "Thanks."),
    ]
    assert seen["stages"] == [FINDING_SPEAKERS, TRANSCRIBING]
    assert not transcript.notice


def test_the_speakers_take_the_first_part_of_the_progress() -> None:
    _transcript, seen = _transcribe([(1.0, 2.0, ["One"])], [(1.0, 3.0, 0)])
    fractions = [f for f in seen["progress"] if f is not None]
    assert fractions[0] == 0.0
    speakers = [f for f in fractions if f <= FIRST_SHARE]
    words = fractions[len(speakers) :]
    assert speakers and max(speakers) == pytest.approx(FIRST_SHARE)
    assert words and all(FIRST_SHARE < f < 1.0 for f in words)
    assert fractions == sorted(fractions)


def test_one_voice_gives_no_labels_and_says_so() -> None:
    transcript, _seen = _transcribe([(1.0, 2.0, ["Alone"])], [(0.0, 20.0, 2)])
    assert _who(transcript) == [("", "Alone.")]
    assert "only one voice" in transcript.notice


def test_a_failed_model_keeps_the_words_and_says_why() -> None:
    transcript, seen = _transcribe([(1.0, 2.0, ["Kept"])], RuntimeError("broken graph"))
    assert _who(transcript) == [("", "Kept.")]
    assert transcript.notice == NEWER_MODEL_FAILED
    assert "broken graph" not in transcript.notice
    assert seen["stages"] == [FINDING_SPEAKERS, TRANSCRIBING]


def test_stop_during_the_speakers_is_a_stop() -> None:
    with pytest.raises(TranscriptionCancelled):
        _transcribe([(1.0, 2.0, ["x"])], [(0.0, 20.0, 0)], stop_in_speakers=True)


def test_a_cloud_request_never_spans_two_speakers() -> None:
    phrases = [(1.0, 2.0, ["A"]), (3.2, 2.0, ["B"]), (5.4, 2.0, ["C"])]
    transcript, seen = _transcribe(
        phrases, [(1.0, 5.2, 0), (5.2, 8.0, 1)], model="openai:gpt-4o-transcribe"
    )
    assert seen["sent"] == 2  # "A B" together, then "C" alone
    assert [p.speaker for p in transcript.paragraphs] == ["Speaker 1", "Speaker 2"]


def test_the_count_merges_the_closest_voices() -> None:
    phrases = [(1.0, 2.0, ["One"]), (4.0, 2.0, ["Two"]), (7.0, 2.0, ["Three"])]
    turns = [(1.0, 3.0, 0), (4.0, 6.0, 1), (7.0, 9.0, 2)]
    many, _ = _transcribe(phrases, turns)
    assert len({p.speaker for p in many.paragraphs}) == 3
    two, _ = _transcribe(phrases, turns, count=2)
    assert len({p.speaker for p in two.paragraphs}) == 2


def test_it_steps_aside_when_not_wanted_or_not_ready() -> None:
    job = FileJob(Path("a.mp3"), "moonshine", find_speakers=True)
    source = _source(1.0)
    assert begin_speakers_first(job, None, source, ready=lambda: False) is None
    assert begin_speakers_first(job, lambda _n: None, source, ready=lambda: True) is None
    off = FileJob(Path("a.mp3"), "moonshine")
    assert begin_speakers_first(off, None, source, ready=lambda: True) is None


def test_speakers_ready_with_either_model() -> None:
    from quill.core.windows_dictation.post_passes import speakers_ready

    assert speakers_ready(lambda *_a: None, newer=lambda: True)
    assert not speakers_ready(lambda *_a: None, newer=lambda: False)
