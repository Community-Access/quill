"""Who is speaking, every 10 ms: NVIDIA Nemotron-3-Diarization on the processor.

Find speakers' newer model (docs/design/speaker-finding-nemotron-prd.md). It is
NVIDIA's Streaming Sortformer for up to eight speakers, run through Python
onnxruntime with no torch, no graphics card and nothing sent online. For every
10 ms of a recording it gives eight probabilities, one per speaker slot,
meaning "this person is talking now". It writes no words; the speech engine
still does that, on pieces of the recording already cut where the speaker
changes (:func:`speaker_pieces`), so no line of a transcript can hold two
people.

The ONNX graph (onnx-community's conversion, OpenMDW-1.1) holds the network
only. Two things live outside it, and both are here:

* :func:`log_mel`, the audio front end: preemphasis 0.97, a 512-point STFT
  with a 400-sample Hann window centred in it, hop 160, 128 Slaney mel filters,
  ``log(x + 2**-24)``.
* :class:`SpeakerCache`, the speaker memory that keeps "slot 2 is still the
  same person" across a long recording: 264 remembered embeddings plus a
  40-frame queue, compressed by score when full. It is what replaces
  clustering.

**Adapted code.** This module is a numpy port of the offline path of
``Nemotron3DiarizationForAudioFrameClassification`` and
``Nemotron3DiarizationSpeakerCache``
(``transformers/models/nemotron3_diarization/modeling_nemotron3_diarization.py``),
``NemotronAsrStreamingFeatureExtractor``
(``transformers/models/nemotron_asr_streaming/feature_extraction_nemotron_asr_streaming.py``)
and ``mel_filter_bank`` (``transformers/audio_utils.py``), from Hugging Face
Transformers 5.27.1, licensed under the Apache License 2.0:

    Copyright 2026 The HuggingFace Inc. team. All rights reserved.
    Copyright 2023 The HuggingFace Inc. team and the librosa & torchaudio authors.

Changed from the original: torch replaced by numpy; only the offline
(whole-recording) path is kept; features are computed one chunk at a time; a
running voice print per speaker is kept for merging down to a known count.

Proven before it was written: the same code, run as a script on 2026-12-16,
gave 94, 93 and 93 percent of turns right for two, three and four voices on
115 conversations built from the dictation test corpus, and found the two
hosts of an 80-minute podcast with nothing tuned (PRD section 2).

wx-free. numpy and onnxruntime are imported inside functions, so
``quill.core`` imports on a computer without them. Never torch.
"""

from __future__ import annotations

import json
import math
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.transcription.speakers import VoiceSpan

__all__ = [
    "FRAME_SECONDS",
    "MODEL_FILE",
    "MAX_SPEAKERS",
    "Diarization",
    "SortformerFailed",
    "SortformerUnavailable",
    "SpeakerCache",
    "diarize",
    "dominant",
    "log_mel",
    "merge_to_count",
    "open_session",
    "slaney_mel_bank",
    "speaker_pieces",
    "speaker_threads",
    "voice_spans",
]

# -- the model's fixed shape (config.json at the pinned commit; checked on load) --
SAMPLE_RATE = 16000
N_FFT, HOP, WIN, N_MELS = 512, 160, 400, 128
#: Mel frames per encoder frame (the encoder subsamples eight times).
SUBSAMPLING = 8
#: The output's time step: one mel frame.
FRAME_SECONDS = HOP / SAMPLE_RATE
MAX_SPEAKERS = 8
#: Offline sizes, in encoder frames: 340 per chunk (27.2 s) and 40 of look-ahead.
CHUNK, RIGHT_CONTEXT = 340, 40
FIFO_LENGTH, UPDATE_PERIOD = 40, 300
CACHE_LENGTH, SILENCE_FRAMES = 264, 1
SCORE_THRESHOLD, LATEST_BOOST = 0.25, 0.05
_BUDGET = CACHE_LENGTH // MAX_SPEAKERS - SILENCE_FRAMES  # 32
MIN_POSITIVE = math.floor(_BUDGET * 0.5)  # 16
STRONG_BOOST_FRAMES = math.floor(_BUDGET * 0.75)  # 24
WEAK_BOOST_FRAMES = math.floor(_BUDGET * 1.5)  # 48
EMBED_SIZE = 512
_PREEMPHASIS = 0.97
_LOG_GUARD = 2.0**-24

#: The 8-bit graph Speech Models downloads; it reads ``MODEL_FILE + "_data"``
#: beside it by that exact name.
MODEL_FILE = "model_quantized.onnx"
CONFIG_FILE = "config.json"

#: What config.json must say for this port to be right (PRD 5.3). A future
#: re-conversion with other settings fails safe instead of mis-running.
_EXPECTED_CONFIG: dict[str, float] = {
    "chunk_length": CHUNK,
    "chunk_right_context": RIGHT_CONTEXT,
    "fifo_length": FIFO_LENGTH,
    "speaker_cache_update_period": UPDATE_PERIOD,
}
_EXPECTED_STREAMING: dict[str, float] = {
    "speaker_cache_length": CACHE_LENGTH,
    "num_speakers": MAX_SPEAKERS,
    "speaker_cache_silence_frames_per_speaker": SILENCE_FRAMES,
    "prediction_score_threshold": SCORE_THRESHOLD,
    "latest_frames_score_boost": LATEST_BOOST,
    "min_positive_scores_rate": 0.5,
    "strong_boost_rate": 0.75,
    "weak_boost_rate": 1.5,
    "subsampling_factor": SUBSAMPLING,
}


class SortformerUnavailable(CodedError):
    """The model or onnxruntime is missing or will not load: use the older path."""

    code = "QUILL-TRANSCRIPTION-SPEAKERS-SORTFORMER-UNAVAILABLE"


class SortformerFailed(CodedError):
    """The model loaded but failed while running: keep the words, no labels."""

    code = "QUILL-TRANSCRIPTION-SPEAKERS-SORTFORMER-FAILED"


def speaker_threads(cores: int | None = None) -> int:
    """Half the cores, between one and four (as for Kokoro, ``onnx_threads``),
    so speaker finding never starves the screen reader."""
    count = cores if cores is not None else (os.cpu_count() or 2)
    return max(1, min(4, count // 2))


# -- the audio front end ------------------------------------------------------- #


def slaney_mel_bank(n_freqs: int = N_FFT // 2 + 1, n_mels: int = N_MELS) -> Any:
    """128 triangular filters on the Slaney mel scale, Slaney area-normalised:
    ``(257, 128)`` float32. Equals transformers' ``mel_filter_bank(...,
    norm="slaney", mel_scale="slaney")`` to within 4e-9 (checked 2026-12-16)."""
    import numpy as np

    lin_end, log_step = 1000.0 / (200.0 / 3), math.log(6.4) / 27.0

    def hz_to_mel(f: Any) -> Any:
        f = np.asarray(f, dtype=np.float64)
        return np.where(
            f >= 1000.0,
            lin_end + np.log(np.maximum(f, 1e-10) / 1000.0) / log_step,
            f / (200.0 / 3),
        )

    def mel_to_hz(m: Any) -> Any:
        m = np.asarray(m, dtype=np.float64)
        return np.where(m >= lin_end, 1000.0 * np.exp(log_step * (m - lin_end)), m * (200.0 / 3))

    fft_f = np.linspace(0, SAMPLE_RATE / 2, n_freqs)
    mel_f = mel_to_hz(np.linspace(hz_to_mel(0.0), hz_to_mel(SAMPLE_RATE / 2), n_mels + 2))
    f_diff = np.diff(mel_f)
    slopes = mel_f[None, :] - fft_f[:, None]
    bank = np.maximum(0, np.minimum(-slopes[:, :-2] / f_diff[:-1], slopes[:, 2:] / f_diff[1:]))
    bank *= (2.0 / (mel_f[2 : n_mels + 2] - mel_f[:n_mels]))[None, :]
    return bank.astype(np.float32)


_MEL: Any = None
_WINDOW: Any = None


def _front_end() -> tuple[Any, Any]:
    """The mel bank and the window, built once."""
    global _MEL, _WINDOW
    if _MEL is None:
        import numpy as np

        n = np.arange(WIN)
        hann = (0.5 - 0.5 * np.cos(2 * np.pi * n / (WIN - 1))).astype(np.float32)
        window = np.zeros(N_FFT, np.float32)
        left = (N_FFT - WIN) // 2
        window[left : left + WIN] = hann  # torch.stft centres a short window
        _WINDOW = window
        _MEL = slaney_mel_bank()
    return _MEL, _WINDOW


def mel_frames(samples: Any) -> int:
    """How many mel frames a recording of *samples* has (centred framing)."""
    return 1 + len(samples) // HOP


def _emphasised(samples: Any, begin: int, end: int) -> Any:
    """The preemphasised signal from sample *begin* to *end* (either may lie
    outside the recording, where it is zero, as the centre padding is)."""
    import numpy as np

    n = len(samples)
    out = np.zeros(max(0, end - begin), np.float32)
    lo, hi = max(begin, 0), min(end, n)
    if lo >= hi:
        return out
    piece = samples[lo:hi].astype(np.float32)
    previous = samples[lo - 1 : hi - 1].astype(np.float32) if lo > 0 else None
    if previous is None:
        emphasised = np.concatenate([piece[:1], piece[1:] - _PREEMPHASIS * piece[:-1]])
    else:
        emphasised = piece - _PREEMPHASIS * previous
    out[lo - begin : hi - begin] = emphasised
    return out


def log_mel(samples: Any, first: int = 0, stop: int | None = None) -> Any:
    """Log-mel features ``(frames, 128)`` for mel frames *first* to *stop* of
    the recording *samples* (16 kHz mono float32); the whole recording by
    default. Frames at or past ``len(samples) // 160`` are zero, as the
    original's feature lengths make them. Computed in blocks, so any range
    gives exactly the rows the whole recording would."""
    import numpy as np

    mel, window = _front_end()
    total = mel_frames(samples)
    stop = total if stop is None else min(stop, total)
    first = max(0, min(first, stop))
    valid = len(samples) // HOP
    out = np.zeros((stop - first, N_MELS), np.float32)
    block = 20000
    for at in range(first, stop, block):
        upto = min(at + block, stop)
        signal = _emphasised(samples, at * HOP - N_FFT // 2, (upto - 1) * HOP + N_FFT // 2)
        index = np.arange(upto - at)[:, None] * HOP + np.arange(N_FFT)[None, :]
        spectrum = np.fft.rfft(signal[index] * window, axis=1)
        power = (spectrum.real**2 + spectrum.imag**2).astype(np.float32)
        out[at - first : upto - first] = np.log(power @ mel + _LOG_GUARD)
    if valid < stop:
        out[max(0, valid - first) :] = 0.0
    return out


# -- the speaker cache (AOSC) -------------------------------------------------- #


def _sigmoid(values: Any) -> Any:
    import numpy as np

    return 1.0 / (1.0 + np.exp(-values))


class SpeakerCache:
    """The offline speaker memory: an exact port of transformers'
    ``Nemotron3DiarizationSpeakerCache`` at the offline sizes."""

    def __init__(self) -> None:
        import numpy as np

        self.embeds: Any = np.zeros((0, EMBED_SIZE), np.float32)
        self.probs: Any = np.zeros((0, MAX_SPEAKERS), np.float32)
        self.fifo: Any = np.zeros((0, EMBED_SIZE), np.float32)
        self.compressed = False

    def get_embeds(self) -> Any:
        """The cache, then the queue: what the next chunk is shown."""
        import numpy as np

        return np.concatenate([self.embeds, self.fifo], 0)

    @staticmethod
    def _pool(logits: Any) -> Any:
        """10 ms probabilities averaged to the encoder's 80 ms frames."""
        probs = _sigmoid(logits)
        frames = probs.shape[0] // SUBSAMPLING
        return probs[: frames * SUBSAMPLING].reshape(frames, SUBSAMPLING, MAX_SPEAKERS).mean(1)

    def update(self, input_embeds: Any, logits: Any, silence: Any, n_chunk: int) -> None:
        """After one chunk: queue its embeddings, and move the oldest into the
        cache (compressing it when it overflows)."""
        import numpy as np

        n_cache, n_fifo = len(self.embeds), len(self.fifo)
        probs = self._pool(logits)
        start = n_cache + n_fifo
        chunk = input_embeds[start : start + n_chunk]
        fifo = np.concatenate([self.fifo, chunk], 0)
        n = len(fifo)
        popped = 0 if n <= FIFO_LENGTH else min(max(UPDATE_PERIOD, n - FIFO_LENGTH), n)
        if popped:
            fifo_probs = np.concatenate(
                [probs[n_cache : n_cache + n_fifo], probs[start : start + n_chunk]], 0
            )
            stored = self.probs if self.compressed else probs[:n_cache]
            cache_embeds = np.concatenate([self.embeds, fifo[:popped]], 0)
            cache_probs = np.concatenate([stored, fifo_probs[:popped]], 0)
            fifo = fifo[popped:]
            if len(cache_embeds) > CACHE_LENGTH:
                cache_embeds, cache_probs = self._compress(cache_embeds, cache_probs, silence)
                self.compressed = True
            self.embeds, self.probs = cache_embeds, cache_probs
        self.fifo = fifo

    @staticmethod
    def _frame_scores(probs: Any) -> Any:
        import numpy as np

        log_p = np.log(np.maximum(probs, SCORE_THRESHOLD))
        log_q = np.log(np.maximum(1.0 - probs, SCORE_THRESHOLD))
        scores = log_p - log_q + log_q.sum(-1, keepdims=True) - math.log(0.5)
        speech = probs > 0.5
        scores = np.where(speech, scores, -np.inf)
        positive = scores > 0
        enough = positive.sum(0, keepdims=True) >= MIN_POSITIVE
        return np.where(~positive & speech & enough, -np.inf, scores)

    @staticmethod
    def _boost(scores: Any, k: int, boost: float) -> Any:
        """*boost* added to each speaker's *k* best frames."""
        import numpy as np

        k = min(k, scores.shape[0])
        best = np.argpartition(-scores, k - 1, axis=0)[:k]
        out = scores.copy()
        for speaker in range(scores.shape[1]):
            out[best[:, speaker], speaker] += boost
        return out

    def _compress(self, embeds: Any, probs: Any, silence: Any) -> tuple[Any, Any]:
        """Keep the :data:`CACHE_LENGTH` most useful frames, in time order."""
        import numpy as np

        n, speakers = probs.shape
        scores = self._frame_scores(probs)
        scores[CACHE_LENGTH:] += LATEST_BOOST
        scores = self._boost(scores, STRONG_BOOST_FRAMES, -2.0 * math.log(0.5))
        scores = self._boost(scores, WEAK_BOOST_FRAMES, -math.log(0.5))
        scores = np.concatenate([scores, np.full((SILENCE_FRAMES, speakers), np.inf)], 0)
        embeds = np.concatenate([embeds, silence[None]], 0)
        probs = np.concatenate([probs, np.zeros((1, speakers), probs.dtype)], 0)
        n_scored = n + SILENCE_FRAMES
        sentinel = n_scored * speakers
        flat = scores.T.reshape(-1)
        top = np.argpartition(-flat, CACHE_LENGTH - 1)[:CACHE_LENGTH]
        top = np.where(flat[top] == -np.inf, sentinel, top)
        top = np.sort(top)
        frames = np.where(top == sentinel, n, np.minimum(top % n_scored, n))
        return embeds[frames], probs[frames]


# -- the offline run ----------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Diarization:
    """What one run found."""

    #: ``(frames, 8)`` probabilities at 10 ms: who is talking in each frame.
    probs: Any
    #: ``(8, 512)`` each slot's mean voice embedding over the 80 ms frames it
    #: led, and ``(8,)`` how many such frames, for :func:`merge_to_count`.
    voice_prints: Any
    voice_frames: Any


def diarize(
    samples: Any,
    session: Any,
    *,
    should_stop: Callable[[], bool] = lambda: False,
    report: Callable[[float], None] = lambda _fraction: None,
) -> Diarization | None:
    """The whole recording through the model, a chunk (27.2 s) at a time.
    ``None`` when *should_stop* says so between chunks; *report* hears the
    fraction done after each chunk."""
    import numpy as np

    total_frames = mel_frames(samples)
    n_embeds = -(-total_frames // SUBSAMPLING)
    cache = SpeakerCache()
    logits_out: list[Any] = []
    print_sums = np.zeros((MAX_SPEAKERS, EMBED_SIZE), np.float64)
    print_counts = np.zeros(MAX_SPEAKERS, np.int64)
    for start in range(0, n_embeds, CHUNK):
        if should_stop():
            return None
        end = min(start + CHUNK, n_embeds)
        stop = min(end + RIGHT_CONTEXT, n_embeds)
        features = log_mel(samples, start * SUBSAMPLING, stop * SUBSAMPLING)[None]
        cached = cache.get_embeds()
        n_in = len(cached) + (stop - start)
        logits, chunk_embeds, silence = session.run(
            None,
            {
                "input_features": features,
                "cached_embeds": cached[None].astype(np.float32),
                "attention_mask": np.ones((1, n_in), np.int64),
            },
        )
        logits, chunk_embeds = logits[0], chunk_embeds[0]
        cache.update(np.concatenate([cached, chunk_embeds], 0), logits, silence, end - start)
        offset = len(cached) * SUBSAMPLING
        mine = logits[offset : offset + (end - start) * SUBSAMPLING]
        logits_out.append(mine)
        # Each 80 ms frame's embedding goes to the slot that led it.
        pooled = SpeakerCache._pool(mine)
        leaders = np.where(pooled.max(1) > 0.5, pooled.argmax(1), -1)
        for frame, slot in enumerate(leaders[: end - start]):
            if slot >= 0:
                print_sums[slot] += chunk_embeds[frame]
                print_counts[slot] += 1
        report(end / n_embeds if n_embeds else 1.0)
    if not logits_out:
        probs = np.zeros((total_frames, MAX_SPEAKERS), np.float32)
    else:
        probs = _sigmoid(np.concatenate(logits_out, 0)[:total_frames]).astype(np.float32)
    prints = print_sums / np.maximum(print_counts, 1)[:, None]
    return Diarization(probs, prints.astype(np.float32), print_counts)


def dominant(probs: Any, threshold: float = 0.5) -> Any:
    """The slot talking loudest in each 10 ms frame, or -1 for nobody."""
    import numpy as np

    if len(probs) == 0:
        return np.zeros(0, np.int8)
    return np.where(probs.max(1) > threshold, probs.argmax(1), -1).astype(np.int8)


def voice_spans(probs: Any, threshold: float = 0.5) -> list[VoiceSpan]:
    """Each slot's stretches above *threshold*, in time order, in seconds."""
    import numpy as np

    active = (np.asarray(probs).reshape(-1, MAX_SPEAKERS) > threshold).astype(np.int8)
    pad = np.zeros((1, MAX_SPEAKERS), np.int8)
    edges = np.diff(np.concatenate([pad, active, pad], 0), axis=0)
    spans: list[VoiceSpan] = []
    for slot in range(MAX_SPEAKERS):
        starts = np.where(edges[:, slot] == 1)[0]
        ends = np.where(edges[:, slot] == -1)[0]
        for a, b in zip(starts, ends, strict=True):
            spans.append((
                round(float(a) * FRAME_SECONDS, 2),
                round(float(b) * FRAME_SECONDS, 2),
                slot,
            ))
    return sorted(spans)


#: A piece shorter than this joins its neighbour (a quick "yeah" under
#: somebody else's talk stays with them rather than becoming a line).
MIN_PIECE_SECONDS = 0.4


def speaker_pieces(
    start: float, end: float, leaders: Any, min_piece: float = MIN_PIECE_SECONDS
) -> list[tuple[float, float, int]]:
    """A phrase from *start* to *end* (seconds) cut wherever the speaker in
    *leaders* (:func:`dominant`) changes: ``[(start, end, slot), ...]``.
    Silence takes the speaker before it (after it, at the start); pieces
    shorter than *min_piece* join the previous piece (the next, at the
    start). A phrase nobody covers is one piece with slot -1."""
    a = max(0, int(round(start / FRAME_SECONDS)))
    b = max(a, int(round(end / FRAME_SECONDS)))
    seg = [int(v) for v in leaders[a:b]]
    if not seg or all(v < 0 for v in seg):
        return [(start, end, -1)]
    last = -1
    for i, v in enumerate(seg):
        if v < 0:
            seg[i] = last
        else:
            last = v
    first_heard = next(v for v in seg if v >= 0)
    seg = [first_heard if v < 0 else v for v in seg]
    runs: list[list[int]] = []
    begin = 0
    for i in range(1, len(seg) + 1):
        if i == len(seg) or seg[i] != seg[begin]:
            runs.append([begin, i, seg[begin]])
            begin = i
    merged: list[list[int]] = []
    for run in runs:
        if merged and (run[1] - run[0]) * FRAME_SECONDS < min_piece:
            merged[-1][1] = run[1]
        else:
            merged.append(run)
    if len(merged) > 1 and (merged[0][1] - merged[0][0]) * FRAME_SECONDS < min_piece:
        merged[1][0] = merged[0][0]
        merged.pop(0)
    joined: list[list[int]] = []
    for run in merged:
        if joined and joined[-1][2] == run[2]:
            joined[-1][1] = run[1]
        else:
            joined.append(run)
    pieces = [((a + s) * FRAME_SECONDS, (a + e) * FRAME_SECONDS, slot) for s, e, slot in joined]
    # The phrase's own edges, not the frame grid's.
    pieces[0] = (start, pieces[0][1], pieces[0][2])
    pieces[-1] = (pieces[-1][0], end, pieces[-1][2])
    return pieces


def merge_to_count(leaders: Any, found: Diarization, count: int) -> Any:
    """*leaders* with slots merged, closest voice prints first, until at most
    *count* speakers remain. Never adds a speaker; *count* 0 or 1 changes
    nothing (automatic, or nothing to merge to)."""
    import numpy as np

    out = np.array(leaders, copy=True)
    if count < 2:
        return out
    prints = np.array(found.voice_prints, dtype=np.float64, copy=True)
    weights = np.array(found.voice_frames, dtype=np.float64, copy=True)
    while True:
        present = [int(s) for s in np.unique(out) if s >= 0]
        if len(present) <= count:
            return out
        best: tuple[float, int, int] | None = None
        for i, a in enumerate(present):
            for b in present[i + 1 :]:
                na, nb = np.linalg.norm(prints[a]), np.linalg.norm(prints[b])
                similarity = float(prints[a] @ prints[b] / (na * nb)) if na and nb else -1.0
                if best is None or similarity > best[0]:
                    best = (similarity, a, b)
        assert best is not None
        _sim, keep, gone = best
        # The one heard more keeps its slot (and its place in the numbering).
        if weights[gone] > weights[keep]:
            keep, gone = gone, keep
        total = weights[keep] + weights[gone]
        if total > 0:
            prints[keep] = (prints[keep] * weights[keep] + prints[gone] * weights[gone]) / total
        weights[keep] = total
        out[out == gone] = keep


# -- loading ------------------------------------------------------------------- #


def check_config(config: dict[str, Any]) -> None:
    """Raise :class:`SortformerUnavailable` unless *config* (the model's
    config.json) has the settings this port is written for."""
    streaming = config.get("streaming_config") or {}
    for key, want in _EXPECTED_CONFIG.items():
        if config.get(key) != want:
            raise SortformerUnavailable(f"Speaker model setting {key} is not {want}.")
    for key, want in _EXPECTED_STREAMING.items():
        got = streaming.get(key)
        if not isinstance(got, (int, float)) or not math.isclose(float(got), float(want)):
            raise SortformerUnavailable(f"Speaker model setting {key} is not {want}.")


def open_session(model_dir: Path, *, threads: int | None = None) -> Any:
    """An onnxruntime session for the model in *model_dir*, on the processor.

    Raises :class:`SortformerUnavailable` when onnxruntime is missing, a file
    is missing, the settings differ, or the graph will not load."""
    try:
        config = json.loads((model_dir / CONFIG_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SortformerUnavailable("The speaker model's settings could not be read.") from error
    check_config(config)
    # As downloaded, the graph sits in onnx/ beside config.json (the repository's layout).
    folder = model_dir / "onnx" if (model_dir / "onnx" / MODEL_FILE).is_file() else model_dir
    model = folder / MODEL_FILE
    if not model.is_file() or not (folder / f"{MODEL_FILE}_data").is_file():
        raise SortformerUnavailable("The speaker model's files are not all there.")
    try:
        import onnxruntime  # type: ignore[import-not-found,import-untyped,unused-ignore]
    except ImportError as error:
        raise SortformerUnavailable("onnxruntime is not available.") from error
    from quill.core.onnx_threads import session_options

    try:
        return onnxruntime.InferenceSession(
            str(model),
            sess_options=session_options(onnxruntime, threads or speaker_threads()),
            providers=["CPUExecutionProvider"],
        )
    except Exception as error:  # noqa: BLE001 - any load failure means "use the older path"
        raise SortformerUnavailable(type(error).__name__) from error
