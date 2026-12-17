"""Find speakers with the real models, on real voices from the test corpus.

Skipped unless sherpa-onnx is installed and speaker finding's two models are
downloaded (Dictation Settings, Speech Models; or ``QUILL_DICTATION_DOWNLOADS``
naming a folder that holds ``speaker-finding``). Never downloads anything.

**The conversations** are built from ``tests/corpus/dictation``: ten LibriVox
readers, each a different person, each recording cut in two at its quietest
point near the middle, and the halves laid end to end with half a second of
quiet between turns (A B A B for two voices, A B C A B C for three). The
measurement behind the catalogue's figures ran every pair and every triple of
the ten readers (2026-12-15); this test runs every pair of the six English
readers and a sample of their triples (about half a minute), enough to show the
pinned files load and decode on the installed sherpa-onnx and still tell
voices apart. Studio-quality read speech with no overlap is the easy case: real
meetings are harder.
"""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation import model_store
from quill.core.windows_dictation.model_catalog_speakers import SPEAKER_FINDING

_CORPUS = Path(__file__).resolve().parents[2] / "corpus" / "dictation"
_RATE = 16_000

pytestmark = pytest.mark.skipif(
    not model_store.installed(SPEAKER_FINDING),
    reason="speaker finding's models are not downloaded on this computer",
)


def _read(path: Path) -> Any:
    np = pytest.importorskip("numpy")
    with wave.open(str(path), "rb") as audio:
        frames = audio.readframes(audio.getnframes())
    return np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0


def _halves(clip: Any) -> list[Any]:
    np = pytest.importorskip("numpy")
    window, best, cut = 800, float("inf"), len(clip) // 2
    for at in range(int(len(clip) * 0.35), int(len(clip) * 0.65) - window, 160):
        energy = float(np.mean(clip[at : at + window] ** 2))
        if energy < best:
            best, cut = energy, at + window // 2
    return [clip[:cut], clip[cut:]]


def _conversation(names: list[str]) -> tuple[Any, list[tuple[float, float]], list[str]]:
    np = pytest.importorskip("numpy")
    clips = {name: _halves(_read(_CORPUS / name)) for name in names}
    pieces, spans, truth, at = [], [], [], 0.0
    for half in (0, 1):
        for name in names:
            clip = clips[name][half]
            spans.append((at, at + len(clip) / _RATE))
            truth.append(name)
            pieces += [clip, np.zeros(_RATE // 2, dtype=np.float32)]
            at += len(clip) / _RATE + 0.5
    return np.concatenate(pieces), spans, truth


def _labelled(names: list[str]) -> tuple[list[str], list[str]]:
    pytest.importorskip("sherpa_onnx")
    from quill.core.windows_dictation.file_speakers import label_transcript, real_diarizer
    from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase

    audio, spans, truth = _conversation(names)
    voices = real_diarizer()(audio, lambda _done, _total: False)
    paragraphs = tuple(
        Paragraph(start, f"Turn {n}.", (Phrase(start, end, f"Turn {n}."),))
        for n, (start, end) in enumerate(spans)
    )
    labelled = label_transcript(FileTranscript(paragraphs, len(audio) / _RATE, 0.0), voices)
    return truth, [p.speaker for p in labelled.paragraphs]


def _accuracy(truth: list[str], labels: list[str]) -> float:
    """Share of turns whose label maps to their reader, under the best one-to-one
    mapping (scripts/bench_post_passes.py's measure)."""
    from collections import Counter

    used_truth: set[str] = set()
    used_label: set[str] = set()
    right = 0
    for (who, label), count in Counter(zip(truth, labels, strict=True)).most_common():
        if who in used_truth or label in used_label or not label:
            continue
        used_truth.add(who)
        used_label.add(label)
        right += count
    return right / len(truth)


_ENGLISH = sorted(path.relative_to(_CORPUS).as_posix() for path in (_CORPUS / "en").glob("*.wav"))


def test_two_real_voices_are_told_apart() -> None:
    from itertools import combinations

    scores = [_accuracy(*_labelled(list(pair))) for pair in combinations(_ENGLISH, 2)]
    # Measured 2026-12-15 over all 45 pairs of the ten readers: 0.889.
    assert sum(scores) / len(scores) >= 0.8, scores


def test_three_real_voices_are_told_apart() -> None:
    from itertools import combinations

    triples = list(combinations(_ENGLISH, 3))[::4]
    scores = [_accuracy(*_labelled(list(triple))) for triple in triples]
    # Measured 2026-12-15 over all 120 triples of the ten readers: 0.738.
    assert sum(scores) / len(scores) >= 0.6, scores
