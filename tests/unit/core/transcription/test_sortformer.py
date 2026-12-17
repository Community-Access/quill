"""Nemotron-3 speaker finding's port (quill/core/transcription/sortformer.py).

The pinned values in fixtures/sortformer_reference.json came from the proven
reference script (PRD Appendix A) on 2026-12-16, the code that scored 93
percent on the speaker benchmark. These tests hold the module to it without
the model: the model's own run is tests/unit/core/test_speaker_nemotron_real.py.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from quill.core.transcription import sortformer as sf

_FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures" / "sortformer_reference.json").read_text(encoding="utf-8")
)
_MODULE = Path(sf.__file__)


def _sweep() -> Any:
    t = np.arange(8000) / 16000
    tone = 0.3 * np.sin(2 * np.pi * (200 + 1800 * t) * t)
    return np.concatenate([tone, np.zeros(1600)]).astype(np.float32)


# -- front end ------------------------------------------------------------------ #


def test_mel_bank_matches_the_reference() -> None:
    bank = sf.slaney_mel_bank()
    pinned = _FIXTURE["mel_bank"]
    assert bank.shape == (257, 128)
    assert bank.dtype == np.float32
    assert float(bank.sum()) == pytest.approx(pinned["sum"], rel=1e-6)
    assert int((bank > 0).sum()) == pinned["nonzero"]
    np.testing.assert_allclose(bank[10:13, 3:6], pinned["block_rows_10_13_cols_3_6"], atol=1e-7)


def test_log_mel_matches_the_reference() -> None:
    features = sf.log_mel(_sweep())
    pinned = _FIXTURE["log_mel"]
    assert list(features.shape) == pinned["shape"]
    np.testing.assert_allclose(features[pinned["rows"]], pinned["values"], atol=2e-3)


def test_log_mel_shape_and_zero_tail() -> None:
    samples = np.ones(1000, np.float32) * 0.1
    features = sf.log_mel(samples)
    assert features.shape == (1 + 1000 // 160, 128)
    assert np.all(features[1000 // 160 :] == 0.0)
    assert np.all(features[: 1000 // 160] != 0.0)


@pytest.mark.parametrize(("first", "stop"), [(0, 10), (5, 40), (37, 61), (60, 61), (0, 200)])
def test_log_mel_range_equals_the_whole(first: int, stop: int) -> None:
    samples = _sweep()
    whole = sf.log_mel(samples)
    part = sf.log_mel(samples, first, stop)
    np.testing.assert_allclose(part, whole[first : min(stop, len(whole))], atol=1e-4)


def test_log_mel_of_nothing() -> None:
    features = sf.log_mel(np.zeros(0, np.float32))
    assert features.shape == (1, 128)
    assert np.all(features == 0.0)


# -- the speaker cache ------------------------------------------------------------ #


def test_speaker_cache_keeps_the_frames_the_reference_keeps() -> None:
    pinned = _FIXTURE["cache"]
    rng = np.random.default_rng(pinned["seed"])
    cache = sf.SpeakerCache()
    index = 0
    for expected in pinned["after_each_step"]:
        cached = cache.get_embeds()
        n_chunk = pinned["chunk"]
        new = rng.normal(size=(n_chunk, 512)).astype(np.float32)
        new[:, 0] = np.arange(index, index + n_chunk)
        index += n_chunk
        logits = (rng.normal(size=((len(cached) + n_chunk) * 8, 8)) * pinned["logit_scale"]).astype(
            np.float32
        )
        silence = np.full(512, -1.0, np.float32)
        cache.update(np.concatenate([cached, new], 0), logits, silence, n_chunk)
        assert cache.embeds[:, 0].astype(int).tolist() == expected["cache"]
        assert cache.fifo[:, 0].astype(int).tolist() == expected["fifo"]
        assert cache.compressed is expected["compressed"]
    assert len(cache.embeds) == sf.CACHE_LENGTH


def test_frame_scores_rules() -> None:
    probs = np.full((40, 8), 0.1, np.float32)
    probs[:20, 0] = 0.9  # speaker 0 talks clearly in 20 frames
    probs[20:, 1] = 0.6
    probs[20:25, 2] = 0.55  # two at once: a weaker frame for each
    scores = sf.SpeakerCache._frame_scores(probs)
    assert np.all(np.isneginf(scores[20:, 0]))  # not talking: never chosen
    assert np.all(np.isfinite(scores[:20, 0]))  # talking: a real score
    assert np.all(np.isfinite(scores[20:, 1]))
    assert np.all(np.isneginf(scores[:, 3]))  # silent all through


def test_boost_adds_to_each_speakers_best_frames() -> None:
    scores = np.arange(24, dtype=np.float64).reshape(12, 2)
    boosted = sf.SpeakerCache._boost(scores, 3, 10.0)
    assert (boosted - scores).sum() == pytest.approx(60.0)
    assert np.all(boosted[-3:] - scores[-3:] == 10.0)


# -- the run, with a stand-in for the model ---------------------------------------- #


class _FakeSession:
    """Shapes like the real graph's. Slot 0 leads the first half of the
    recording and slot 1 the second; the embeddings say which."""

    def __init__(self, total_embeds: int) -> None:
        self.total = total_embeds
        self.calls: list[dict[str, Any]] = []
        self.position = 0

    def run(self, _names: Any, feeds: dict[str, Any]) -> list[Any]:
        features = feeds["input_features"]
        cached = feeds["cached_embeds"]
        n_chunk = -(-features.shape[1] // 8)
        n_cached = cached.shape[1]
        self.calls.append({
            "mel": features.shape[1],
            "cached": n_cached,
            "mask": feeds["attention_mask"].shape[1],
            "mask_dtype": feeds["attention_mask"].dtype,
        })
        logits = np.full(((n_cached + n_chunk) * 8, 8), -6.0, np.float32)
        embeds = np.zeros((n_chunk, 512), np.float32)
        for frame in range(n_chunk):
            slot = 0 if self.position + frame < self.total // 2 else 1
            logits[(n_cached + frame) * 8 : (n_cached + frame + 1) * 8, slot] = 6.0
            embeds[frame, slot] = 1.0
        self.position += min(n_chunk, sf.CHUNK)
        return [logits[None], embeds[None], np.zeros(512, np.float32)]


def _samples(seconds: float) -> Any:
    return np.zeros(int(seconds * 16000), np.float32)


@pytest.mark.parametrize("seconds", [0.005, 27.2, 60.0, 95.3])
def test_diarize_chunks_and_trims(seconds: float) -> None:
    samples = _samples(seconds)
    frames = sf.mel_frames(samples)
    embeds = -(-frames // 8)
    session = _FakeSession(embeds)
    reported: list[float] = []
    found = sf.diarize(samples, session, report=reported.append)
    assert found is not None
    assert found.probs.shape == (frames, 8)
    assert len(session.calls) == -(-embeds // sf.CHUNK)
    for number, call in enumerate(session.calls):
        start = number * sf.CHUNK
        stop = min(start + sf.CHUNK + sf.RIGHT_CONTEXT, embeds)
        assert call["mel"] == min(stop * 8, frames) - start * 8
        assert call["mask"] == call["cached"] + (stop - start)
        assert call["mask_dtype"] == np.int64
        assert call["cached"] <= sf.CACHE_LENGTH + sf.FIFO_LENGTH
    assert reported == sorted(reported)
    assert reported[-1] == pytest.approx(1.0)
    leaders = sf.dominant(found.probs)
    assert set(leaders.tolist()) <= {0, 1}


def test_diarize_keeps_a_voice_print_per_speaker() -> None:
    samples = _samples(60.0)
    embeds = -(-sf.mel_frames(samples) // 8)
    found = sf.diarize(samples, _FakeSession(embeds))
    assert found is not None
    assert found.voice_frames[0] > 0 and found.voice_frames[1] > 0
    assert found.voice_frames[2:].sum() == 0
    assert found.voice_prints[0, 0] == pytest.approx(1.0)
    assert found.voice_prints[1, 1] == pytest.approx(1.0)


def test_diarize_stops_between_chunks() -> None:
    samples = _samples(95.0)
    session = _FakeSession(-(-sf.mel_frames(samples) // 8))
    asked = {"n": 0}

    def should_stop() -> bool:
        asked["n"] += 1
        return asked["n"] > 2

    assert sf.diarize(samples, session, should_stop=should_stop) is None
    assert len(session.calls) == 2


# -- turning probabilities into speakers -------------------------------------------- #


def test_dominant_and_voice_spans() -> None:
    probs = np.zeros((300, 8), np.float32)
    probs[10:100, 0] = 0.9
    probs[100:250, 1] = 0.8
    probs[120:130, 0] = 0.95  # talks over speaker 1 briefly, louder
    leaders = sf.dominant(probs)
    assert leaders[5] == -1 and leaders[50] == 0 and leaders[125] == 0 and leaders[200] == 1
    spans = sf.voice_spans(probs)
    assert spans == [(0.1, 1.0, 0), (1.0, 2.5, 1), (1.2, 1.3, 0)]
    assert all(isinstance(v, float) for span in spans for v in span[:2])


def _leaders(*runs: tuple[float, float, int], total: float = 10.0) -> Any:
    out = np.full(int(total * 100), -1, np.int8)
    for start, end, slot in runs:
        out[int(start * 100) : int(end * 100)] = slot
    return out


def test_pieces_one_speaker_is_one_piece() -> None:
    assert sf.speaker_pieces(1.0, 3.0, _leaders((0, 10, 2))) == [(1.0, 3.0, 2)]


def test_pieces_cut_at_a_hand_over() -> None:
    pieces = sf.speaker_pieces(1.0, 5.0, _leaders((0, 3, 0), (3, 10, 1)))
    assert [(round(a, 2), round(b, 2), s) for a, b, s in pieces] == [(1.0, 3.0, 0), (3.0, 5.0, 1)]


def test_pieces_a_short_interjection_joins_the_speaker_before() -> None:
    pieces = sf.speaker_pieces(0.0, 4.0, _leaders((0, 2, 0), (2, 2.3, 1), (2.3, 10, 0)))
    assert pieces == [(0.0, 4.0, 0)]


def test_pieces_a_short_opening_joins_the_next_piece() -> None:
    pieces = sf.speaker_pieces(1.0, 4.0, _leaders((0, 1.2, 1), (1.2, 10, 0)))
    assert pieces == [(1.0, 4.0, 0)]


def test_pieces_silence_takes_the_speaker_before() -> None:
    leaders = _leaders((0, 1.5, 0), (2.5, 10, 1))  # a second of nobody between
    pieces = sf.speaker_pieces(1.0, 4.0, leaders)
    assert [(round(a, 2), round(b, 2), s) for a, b, s in pieces] == [(1.0, 2.5, 0), (2.5, 4.0, 1)]


def test_pieces_nobody_heard() -> None:
    assert sf.speaker_pieces(1.0, 2.0, _leaders()) == [(1.0, 2.0, -1)]
    assert sf.speaker_pieces(2.0, 2.0, _leaders((0, 10, 0))) == [(2.0, 2.0, -1)]


def _found(prints: list[list[float]], frames: list[int]) -> sf.Diarization:
    full = np.zeros((8, 512), np.float32)
    full[: len(prints), : len(prints[0])] = prints
    counts = np.zeros(8, np.int64)
    counts[: len(frames)] = frames
    return sf.Diarization(np.zeros((0, 8), np.float32), full, counts)


def test_merge_to_count_joins_the_closest_voices() -> None:
    leaders = np.array([0, 0, 1, 1, 2, 2, -1, 2], np.int8)
    found = _found([[1, 0, 0], [0, 1, 0], [0.1, 0.95, 0]], [10, 30, 5])
    merged = sf.merge_to_count(leaders, found, 2)
    assert merged.tolist() == [0, 0, 1, 1, 1, 1, -1, 1]


def test_merge_to_count_never_adds_and_zero_means_automatic() -> None:
    leaders = np.array([0, 1, 2], np.int8)
    found = _found([[1, 0], [0, 1], [1, 1]], [1, 1, 1])
    assert sf.merge_to_count(leaders, found, 0).tolist() == [0, 1, 2]
    assert sf.merge_to_count(leaders, found, 5).tolist() == [0, 1, 2]
    assert len(set(sf.merge_to_count(leaders, found, 2).tolist())) == 2


def test_speaker_threads_bounds() -> None:
    assert sf.speaker_threads(1) == 1
    assert sf.speaker_threads(2) == 1
    assert sf.speaker_threads(8) == 4
    assert sf.speaker_threads(64) == 4


# -- loading ------------------------------------------------------------------------ #


def _config() -> dict[str, Any]:
    return {
        "chunk_length": 340,
        "chunk_right_context": 40,
        "fifo_length": 40,
        "speaker_cache_update_period": 300,
        "streaming_config": {
            "speaker_cache_length": 264,
            "num_speakers": 8,
            "speaker_cache_silence_frames_per_speaker": 1,
            "prediction_score_threshold": 0.25,
            "latest_frames_score_boost": 0.05,
            "min_positive_scores_rate": 0.5,
            "strong_boost_rate": 0.75,
            "weak_boost_rate": 1.5,
            "subsampling_factor": 8,
        },
    }


def test_check_config_accepts_the_pinned_settings() -> None:
    sf.check_config(_config())


@pytest.mark.parametrize(
    "change",
    [
        lambda c: c.update(chunk_length=188),
        lambda c: c["streaming_config"].update(speaker_cache_length=188),
        lambda c: c["streaming_config"].pop("weak_boost_rate"),
        lambda c: c.pop("streaming_config"),
    ],
)
def test_check_config_refuses_other_settings(change: Any) -> None:
    config = _config()
    change(config)
    with pytest.raises(sf.SortformerUnavailable):
        sf.check_config(config)


def test_open_session_refuses_missing_files(tmp_path: Path) -> None:
    with pytest.raises(sf.SortformerUnavailable):
        sf.open_session(tmp_path)
    (tmp_path / sf.CONFIG_FILE).write_text(json.dumps(_config()), encoding="utf-8")
    with pytest.raises(sf.SortformerUnavailable):
        sf.open_session(tmp_path)


def test_open_session_without_onnxruntime(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import builtins

    (tmp_path / sf.CONFIG_FILE).write_text(json.dumps(_config()), encoding="utf-8")
    (tmp_path / sf.MODEL_FILE).write_bytes(b"x")
    (tmp_path / f"{sf.MODEL_FILE}_data").write_bytes(b"x")
    real_import = builtins.__import__

    def no_onnxruntime(name: str, *args: Any, **kwargs: Any) -> Any:
        if name == "onnxruntime":
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_onnxruntime)
    with pytest.raises(sf.SortformerUnavailable):
        sf.open_session(tmp_path)


def test_errors_are_coded_and_distinct() -> None:
    assert sf.SortformerUnavailable.code != sf.SortformerFailed.code
    assert sf.SortformerUnavailable.code.startswith("QUILL-")


# -- house rules ---------------------------------------------------------------------- #


def _imports() -> tuple[set[str], set[str]]:
    tree = ast.parse(_MODULE.read_text(encoding="utf-8"))
    top: set[str] = set()
    every: set[str] = set()
    for node in ast.walk(tree):
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module.split(".")[0]]
        every.update(names)
    for node in tree.body:
        if isinstance(node, ast.Import):
            top.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            top.add(node.module.split(".")[0])
    return top, every


def test_never_torch_transformers_or_nemo() -> None:
    _top, every = _imports()
    assert not every & {"torch", "transformers", "nemo", "nemo_toolkit", "wx"}


def test_numpy_and_onnxruntime_only_inside_functions() -> None:
    top, _every = _imports()
    assert not top & {"numpy", "onnxruntime"}
