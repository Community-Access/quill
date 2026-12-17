"""The cleanup for the older speaker finder (speaker-finding-nemotron-prd.md 5.6).

Measured on 2026-12-16: on an 80-minute podcast with two hosts, the older
pipeline found six voices, four of them slivers under 2 percent of the talk;
folding voices under 4 percent gave the two hosts, and changed nothing on the
known-answer conversations (whose voices are never that small).
"""

from __future__ import annotations

from collections.abc import Sequence

from quill.core.transcription.speakers import fold_small_voices, smooth_short_flips
from quill.core.windows_dictation.file_speakers import label_transcript
from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase


def test_a_sliver_folds_into_the_voice_with_the_most_talk_without_prints() -> None:
    labels = [1, 2, 1, 3, 2, 1]
    durations = [30.0, 20.0, 30.0, 1.0, 20.0, 30.0]
    assert fold_small_voices(labels, durations) == [1, 2, 1, 1, 2, 1]


def test_a_sliver_folds_into_the_closest_voice_print() -> None:
    labels = [1, 2, 1, 3, 2]
    durations = [30.0, 20.0, 30.0, 1.0, 20.0]
    prints: dict[int, Sequence[float]] = {
        0: [1.0, 0.0],
        1: [0.0, 1.0],
        2: [1.0, 0.0],
        3: [0.1, 0.9],  # sounds like voice 2, though voice 1 talks more
        4: [0.0, 1.0],
    }
    assert fold_small_voices(labels, durations, prints.get) == [1, 2, 1, 2, 2]


def test_several_slivers_all_fold_smallest_first() -> None:
    labels = [1, 2, 3, 4, 1, 2]
    durations = [40.0, 40.0, 0.5, 1.0, 40.0, 40.0]
    assert set(fold_small_voices(labels, durations)) == {1, 2}


def test_never_folds_below_the_count_the_person_gave() -> None:
    labels = [1, 2, 3]
    durations = [50.0, 50.0, 1.0]
    assert fold_small_voices(labels, durations, keep_at_least=3) == [1, 2, 3]
    assert fold_small_voices(labels, durations, keep_at_least=2) == [1, 2, 1]


def test_voices_above_the_share_are_kept() -> None:
    labels = [1, 2, 3]
    durations = [50.0, 50.0, 5.0]  # about 4.8 percent
    assert fold_small_voices(labels, durations) == [1, 2, 3]


def test_a_voice_without_prints_falls_back_to_talk_time() -> None:
    labels = [1, 2, 1, 3]
    durations = [30.0, 20.0, 30.0, 1.0]
    prints = {0: [1.0, 0.0], 1: [0.0, 1.0], 2: [1.0, 0.0]}  # the sliver has none
    assert fold_small_voices(labels, durations, prints.get) == [1, 2, 1, 1]


def test_nothing_to_fold() -> None:
    assert fold_small_voices([], []) == []
    assert fold_small_voices([1, 1], [0.0, 0.0]) == [1, 1]


def test_a_short_flicker_between_one_voice_takes_theirs() -> None:
    labels = [1, 2, 1, 2, 2]
    durations = [5.0, 1.0, 5.0, 3.0, 4.0]
    assert smooth_short_flips(labels, durations) == [1, 1, 1, 2, 2]


def test_a_long_reply_is_not_a_flicker() -> None:
    labels = [1, 2, 1]
    assert smooth_short_flips(labels, [5.0, 2.5, 5.0]) == [1, 2, 1]


def _transcript(spans: list[tuple[float, float]]) -> FileTranscript:
    phrases = tuple(Phrase(a, b, f"words {i}") for i, (a, b) in enumerate(spans))
    return FileTranscript((Paragraph(spans[0][0], "x", phrases),), spans[-1][1], 0.0)


def test_label_transcript_folds_a_phantom_voice() -> None:
    spans = [(0.0, 30.0), (30.0, 60.0), (60.0, 61.0), (61.0, 90.0)]
    voices = [(0.0, 30.0, 0), (30.0, 60.0, 1), (60.0, 61.0, 2), (61.0, 90.0, 0)]
    labelled = label_transcript(_transcript(spans), voices)
    assert {p.speaker for p in labelled.paragraphs} == {"Speaker 1", "Speaker 2"}


def test_label_transcript_keeps_a_phantom_when_the_count_says_so() -> None:
    spans = [(0.0, 30.0), (30.0, 60.0), (60.0, 63.0), (63.0, 90.0)]
    voices = [(0.0, 30.0, 0), (30.0, 60.0, 1), (60.0, 63.0, 2), (63.0, 90.0, 0)]
    labelled = label_transcript(_transcript(spans), voices, keep_at_least=3)
    assert {p.speaker for p in labelled.paragraphs} == {"Speaker 1", "Speaker 2", "Speaker 3"}


def test_label_transcript_uses_voice_prints_by_time() -> None:
    spans = [(0.0, 30.0), (30.0, 50.0), (50.0, 51.0), (51.0, 80.0)]
    voices = [(0.0, 30.0, 0), (30.0, 50.0, 1), (50.0, 51.0, 2), (51.0, 80.0, 0)]
    asked: list[tuple[float, float]] = []

    def voice_print(start: float, end: float) -> Sequence[float]:
        asked.append((start, end))
        return [0.0, 1.0] if 30.0 <= start < 51.0 else [1.0, 0.0]

    labelled = label_transcript(_transcript(spans), voices, voice_print=voice_print)
    speakers = [phrase.speaker for p in labelled.paragraphs for phrase in p.phrases]
    assert speakers == ["Speaker 1", "Speaker 2", "Speaker 2", "Speaker 1"]
    assert (50.0, 51.0) in asked
