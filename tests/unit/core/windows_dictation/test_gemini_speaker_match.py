"""An optional local speaker join on generated silence with stubbed voice turns."""

from __future__ import annotations

import pytest

from quill.core.speech.gemini_transcribe_words import GeminiWord, SeamEvidence
from quill.core.windows_dictation import file_speakers
from quill.core.windows_dictation.cloud_files_run import _silence_wav
from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled
from quill.core.windows_dictation.gemini_speaker_match import OverlapMatcher


def _example(tmp_path, same=False):
    path = tmp_path / "synthetic.wav"
    path.write_bytes(_silence_wav())
    data = (("cat", "cut"), ("here", "hear"))

    def half(which):
        return tuple(
            GeminiWord(
                1000 + i * 1000,
                1600 + i * 1000,
                words[0 if same else which],
                "",
                f"Speaker {i + 1}" if which == 0 else f"new {1 - i}",
            )
            for i, words in enumerate(data)
        )

    return SeamEvidence(
        1000, 3000, half(0), half(1), ("Speaker 1", "Speaker 2"), ("new 0", "new 1"), path
    )


def test_local_turns_match_changed_words_once_per_recording(monkeypatch, tmp_path):
    called = []

    def model():
        called.append(1)

        def run(samples, stop):
            assert len(samples) == 32000 and not samples.any() and not stop(1, 1)
            return [(0.0, 0.9, 8), (1.0, 2.0, 5)]

        return run

    monkeypatch.setattr(file_speakers, "nemotron_diarizer", model)
    match = OverlapMatcher(lambda: False)
    evidence = _example(tmp_path)
    for _ in range(2):
        assert match(evidence) == {"new 1": "Speaker 1", "new 0": "Speaker 2"}
    assert called == [1]


def test_no_download_and_no_unnecessary_model_load(monkeypatch, tmp_path):
    def missing():
        raise RuntimeError("no model")

    monkeypatch.setattr(file_speakers, "nemotron_diarizer", missing)
    match = OverlapMatcher(lambda: False)
    assert match(_example(tmp_path, same=True)) == {"new 1": "Speaker 1", "new 0": "Speaker 2"}
    assert not match.unavailable
    assert match(_example(tmp_path)) == {} and match.unavailable


def test_unclear_voice_never_merges_labels_and_stop_discards_answer(tmp_path):
    match = OverlapMatcher(lambda: False, diarize=lambda *_: [(0.0, 2.0, 1)])
    assert match(_example(tmp_path)) == {}
    match.cancelled = lambda: True
    with pytest.raises(TranscriptionCancelled):
        match(_example(tmp_path))
