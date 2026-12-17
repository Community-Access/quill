"""Whisper that takes names: CTranslate2 Whisper models, hinted per job.

Speaker finding's T12 (``docs/design/speaker-finding-nemotron.md``, issue
#4595). The sherpa-onnx engines that transcribe a recording take no prompt, so
a show's own names ("Habakkuk", "Bryce Dunford") came out as guesses. Whisper
takes a prompt: words before the audio that it continues from. This runs the
CTranslate2 conversions of Whisper (the ``faster-whisper`` models; MIT) through
``ctranslate2`` alone, so the only extra download is that one library
(:mod:`quill.core.speech.ctranslate2_pack`), never PyAV, ``tokenizers``,
Hugging Face's client or torch.

What it does, piece by piece (QUILL's own voice detection and speaker
finding still decide the phrases and their times):

* **Features**: Whisper's log-mel spectrogram, ported from faster-whisper's
  numpy ``FeatureExtractor`` (MIT, SYSTRAN): 400-point FFT, 10 ms hop, Slaney
  mel bands (80 or 128, as the model says), log10 clipped 8 below the peak;
  a phrase under 30 seconds is padded to 3000 frames, as faster-whisper pads it.
* **Prompt**: ``<|startofprev|>``, the hint (the show and the people in it, or
  My Words and Phrases), the last sentence or so already written in this job,
  then ``<|startoftranscript|><|en|><|transcribe|><|notimestamps|>``. The hint
  is kept whole and the context trimmed from the front, inside Whisper's 223
  token limit for a prompt.
* **Decoding** as faster-whisper does: beam search of 5, and where the answer
  repeats itself (zlib ratio over 2.4) or is unsure (mean log probability
  under -1), again with sampling at rising temperatures; a phrase Whisper
  thinks is not speech (probability over 0.6, and unsure) is left empty.

Adapted code, MIT licence (``quill/data/third_party/components.json``,
``whisper-ct2-port``): the features and the decoding loop follow faster-whisper,
Copyright (c) 2023 SYSTRAN; the mel filters and the fallback thresholds follow
OpenAI's Whisper, Copyright (c) 2022 OpenAI. Rewritten here around ctranslate2's
own ``Whisper.generate``, without torch, PyAV or ``tokenizers``.

wx-free. numpy and ``ctranslate2`` are imported when a model is opened.
"""

from __future__ import annotations

import threading
import zlib
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

from quill.core.transcription.whisper_tokens import WhisperTokens

__all__ = ["HintedRun", "HintedWhisper", "features", "mel_filters", "open_whisper"]

RATE = 16_000
_N_FFT, _HOP = 400, 160
_CHUNK = 30 * RATE
_FRAMES = 3000
_MAX_LENGTH = 448
#: Whisper's prompt may use half the context, less the start token.
_PROMPT_TOKENS = _MAX_LENGTH // 2 - 1
_TEMPERATURES = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
_RATIO_LIMIT, _LOGPROB_LIMIT, _NO_SPEECH = 2.4, -1.0, 0.6
#: Characters of earlier text carried into the next phrase's prompt.
_CONTEXT_CHARS = 200


@lru_cache(maxsize=4)
def mel_filters(n_mels: int) -> Any:
    """Slaney-style mel filters, as librosa and faster-whisper build them."""
    import numpy as np

    fftfreqs = np.fft.rfftfreq(n=_N_FFT, d=1.0 / RATE)
    mels = np.linspace(0.0, 45.245640471924965, n_mels + 2)
    f_sp = 200.0 / 3
    freqs = f_sp * mels
    min_log_hz, min_log_mel, logstep = 1000.0, 1000.0 / f_sp, np.log(6.4) / 27.0
    log_t = mels >= min_log_mel
    freqs[log_t] = min_log_hz * np.exp(logstep * (mels[log_t] - min_log_mel))
    fdiff = np.diff(freqs)
    ramps = freqs.reshape(-1, 1) - fftfreqs.reshape(1, -1)
    lower = -ramps[:-2] / fdiff[:-1, None]
    upper = ramps[2:] / fdiff[1:, None]
    weights = np.maximum(0.0, np.minimum(lower, upper))
    weights *= (2.0 / (freqs[2 : n_mels + 2] - freqs[:n_mels]))[:, None]
    return weights.astype(np.float32)


def features(samples: Any, n_mels: int) -> Any:
    """Up to 30 s of 16 kHz samples as Whisper's (n_mels, 3000) log-mel input."""
    import numpy as np

    wave = np.asarray(samples, dtype=np.float32)[:_CHUNK]
    wave = np.pad(wave, (0, _HOP))
    pad = _N_FFT // 2
    wave = np.pad(wave, (pad, pad), mode="reflect")
    frames = 1 + (len(wave) - _N_FFT) // _HOP
    strided = np.lib.stride_tricks.as_strided(
        wave, (frames, _N_FFT), (_HOP * wave.strides[0], wave.strides[0])
    )
    window = np.hanning(_N_FFT + 1)[:-1].astype(np.float32)
    spectrum = np.fft.rfft(strided * window, n=_N_FFT, axis=-1).astype(np.complex64)
    power = (np.abs(spectrum[:-1]) ** 2).T
    mel = mel_filters(n_mels) @ power
    log = np.log10(np.clip(mel, 1e-10, None))
    log = np.maximum(log, log.max() - 8.0)
    log = (log + 4.0) / 4.0
    log = log[:, :-1]  # faster-whisper leaves out the last frame (content_frames)
    out = np.zeros((n_mels, _FRAMES), dtype=np.float32)
    width = min(_FRAMES, log.shape[1])
    out[:, :width] = log[:, :width]
    return out


def _ratio(text: str) -> float:
    raw = text.encode("utf-8")
    return len(raw) / len(zlib.compress(raw)) if raw else 0.0


class HintedWhisper:
    """One CTranslate2 Whisper model, loaded once, recognising phrases."""

    def __init__(
        self, model: Any, tokens: WhisperTokens, *, language: str = "en", task: str = "transcribe"
    ) -> None:
        self._model = model
        self.tokens = tokens
        self.language = language
        #: "transcribe", or "translate" for English from another language.
        self.task = "translate" if task == "translate" else "transcribe"
        self._lock = threading.Lock()
        special = tokens.special
        drop = [
            special[name]
            for name in (
                "<|transcribe|>",
                "<|translate|>",
                "<|startoftranscript|>",
                "<|startofprev|>",
                "<|startoflm|>",
                "<|nospeech|>",
                "<|nocaptions|>",
            )
            if name in special
        ]
        self._suppress = sorted({*tokens.non_speech(), *drop})

    def prompt(self, hint: str = "", context: str = "") -> list[int]:
        """The token prompt for one phrase: hint whole, then as much context as fits."""
        words = self.tokens.encode(" " + hint.strip()) if hint.strip() else []
        words = words[:_PROMPT_TOKENS]
        if context.strip():
            room = _PROMPT_TOKENS - len(words)
            tail = self.tokens.encode(" " + context.strip())
            words += tail[-room:] if room > 0 else []
        ids = [self.tokens.id("<|startofprev|>"), *words] if words else []
        return [
            *ids,
            self.tokens.id("<|startoftranscript|>"),
            self.tokens.id(f"<|{self.language}|>"),
            self.tokens.id(f"<|{self.task}|>"),
            self.tokens.id("<|notimestamps|>"),
        ]

    def recognise(self, samples: Any, hint: str = "", context: str = "") -> str:
        """One phrase as text; long phrases go 30 seconds at a time."""
        import numpy as np

        wave = np.asarray(samples, dtype=np.float32)
        said: list[str] = []
        for start in range(0, max(1, len(wave)), _CHUNK):
            piece = wave[start : start + _CHUNK]
            if len(piece) < RATE // 10:
                continue
            text = self._one(piece, hint, " ".join([context, *said]).strip())
            if text:
                said.append(text)
        return " ".join(said).strip()

    def _one(self, piece: Any, hint: str, context: str) -> str:
        import ctranslate2
        import numpy as np

        mel = features(piece, self._model.n_mels)[None]
        storage = ctranslate2.StorageView.from_array(np.ascontiguousarray(mel))
        prompt = self.prompt(hint, context)
        best: tuple[float, str] | None = None
        with self._lock:
            encoded = self._model.encode(storage)
            for temperature in _TEMPERATURES:
                options: dict[str, Any] = (
                    {"beam_size": 5, "patience": 1.0}
                    if temperature == 0
                    else {
                        "beam_size": 1,
                        "num_hypotheses": 5,
                        "sampling_topk": 0,
                        "sampling_temperature": temperature,
                    }
                )
                result = self._model.generate(
                    encoded,
                    [prompt],
                    max_length=_MAX_LENGTH,
                    return_scores=True,
                    return_no_speech_prob=True,
                    suppress_blank=True,
                    suppress_tokens=self._suppress,
                    **options,
                )[0]
                ids = result.sequences_ids[0]
                text = self.tokens.decode(ids).strip()
                logprob = result.scores[0] * len(ids) / (len(ids) + 1)
                if result.no_speech_prob > _NO_SPEECH and logprob < _LOGPROB_LIMIT:
                    return ""
                if _ratio(text) <= _RATIO_LIMIT and logprob >= _LOGPROB_LIMIT:
                    return text
                if best is None or logprob > best[0]:
                    best = (logprob, text)
        return best[1] if best is not None else ""


def open_whisper(
    folder: Path, *, threads: int, language: str = "en", task: str = "transcribe"
) -> HintedWhisper:
    """The model in *folder* (8-bit, on the processor), for one recording.

    Not kept between recordings: the larger models hold close to a gigabyte,
    and a few seconds to load is nothing beside a recording's minutes."""
    import ctranslate2

    model = ctranslate2.models.Whisper(
        str(folder), device="cpu", compute_type="int8", intra_threads=threads
    )
    return HintedWhisper(model, WhisperTokens.from_folder(folder), language=language, task=task)


class HintedRun:
    """One recording's recogniser: the hint stays, the context follows the words."""

    def __init__(self, whisper: HintedWhisper, hint: str = "") -> None:
        self._whisper = whisper
        self.hint = " ".join(hint.split())
        self._said = ""

    def __call__(self, samples: Any) -> str:
        text = self._hear(samples, self._context(), _HALVINGS)
        if text:
            self._said = f"{self._said} {text}".strip()[-2 * _CONTEXT_CHARS :]
        return text

    def _hear(self, samples: Any, context: str, halvings: int) -> str:
        text = self._whisper.recognise(samples, self.hint, context)
        if halvings and _cut_short(text, samples):
            # Whisper sometimes ends early on a long piece, most often at a
            # quotation ("he says,"), and leaves the rest of it unwritten
            # (measured on the 80-minute podcast, issue #4614). Two halves,
            # cut at the quietest joint, usually write it all.
            first, second = _halves(samples)
            head = self._hear(first, context, halvings - 1)
            tail = self._hear(second, f"{context} {head}".strip(), halvings - 1)
            again = f"{head} {tail}".strip()
            if len(again.split()) > len(text.split()):
                text = again
        return text

    def _context(self) -> str:
        tail = self._said[-_CONTEXT_CHARS:]
        cut = tail.find(" ")
        return tail[cut + 1 :] if len(self._said) > _CONTEXT_CHARS and cut >= 0 else tail


#: How many times a piece cut short may be halved again (28 s down to 7).
_HALVINGS = 2
#: A piece at least this long (seconds) is checked for an early end.
_CHECK_SECONDS = 8.0
#: Fewer words a second than this, on such a piece, is taken as an early end.
#: Talk runs near three a second; the pieces Whisper cut short had 0.3 to 1.1.
_FEWEST_WORDS_A_SECOND = 1.2
#: Quiet this long (all zeros: the joints between phrases) is where to halve.
_JOINT = RATE // 10


def _cut_short(text: str, samples: Any) -> bool:
    seconds = len(samples) / RATE
    return seconds >= _CHECK_SECONDS and len(text.split()) < _FEWEST_WORDS_A_SECOND * seconds


def _halves(samples: Any) -> tuple[Any, Any]:
    """*samples* in two, at the run of silence nearest the middle (the joints
    ``file_transcribe._joined`` leaves between phrases), else at the middle."""
    import numpy as np

    wave = np.asarray(samples, dtype=np.float32)
    middle = len(wave) // 2
    quiet = np.concatenate(([False], wave == 0.0, [False]))
    edges = np.flatnonzero(np.diff(quiet.astype(np.int8)))
    runs = [
        (int(a), int(b)) for a, b in zip(edges[::2], edges[1::2], strict=True) if b - a >= _JOINT
    ]
    inside = [(a + b) // 2 for a, b in runs if 0 < a and b < len(wave)]
    cut = min(inside, key=lambda at: abs(at - middle)) if inside else middle
    return wave[:cut], wave[cut:]


Recognise = Callable[[Any], str]
