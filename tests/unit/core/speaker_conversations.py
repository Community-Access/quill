"""Known-answer conversations built from real voices, for speaker finding tests.

Built from ``tests/corpus/dictation``: ten LibriVox readers, each a different
person, each recording cut in two at its quietest point near the middle, and
the halves laid end to end with half a second of quiet between turns (A B A B
for two voices, A B C A B C for three). Studio-quality read speech with no
overlap is the easy case: real meetings are harder.

Shared by ``test_speaker_nemotron_real.py``. It lived in
``test_speaker_models_real.py``, which measured the earlier speaker pair and
went with it on 2026-12-17 (speaker-finding T11).
"""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

import pytest

_CORPUS = Path(__file__).resolve().parents[2] / "corpus" / "dictation"
_RATE = 16_000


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
