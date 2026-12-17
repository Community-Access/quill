"""Punctuation and speaker labels on the shared sherpa-onnx layer (dict.md D-29).

Two passes that run *after* recognition, on any engine's text or a recording's
audio, through the same sherpa-onnx runtime every local model already uses:

* **Punctuation** -- sherpa-onnx's ``OfflinePunctuation`` (a CT-Transformer),
  for engines that write no marks of their own: Windows speech recognition
  optionally, and Zipformer transducers if they join the catalogue. Every model
  dictation offers today punctuates by itself, so nothing needs it yet.
* **Speaker labels** -- sherpa-onnx's ``OfflineSpeakerDiarization`` (pyannote
  segmentation plus a speaker-embedding model, clustered), for Transcribe a
  Recording's "Speaker 1:" labels in QUILL, QUILL Lite and QUILL Transcribe,
  replacing whisper.cpp's tinydiarize and, for local use, the gated pyannote
  Quillin.

**Punctuation is built, not switched on**: its model's English quality is
unverified (gate it on the real-voice benchmark, B-1), so
:data:`PUNCTUATION_ADOPTED` is ``False`` and :func:`punctuation_ready` stays
``False``.

**Speaker labels are on** (transcription plan, phase 1, 2026-12-15): the two
models are pinned in :mod:`~quill.core.windows_dictation.model_catalog_speakers`
and downloaded in Speech Models, and Transcribe a Recording's Find speakers
runs them (:mod:`~quill.core.windows_dictation.file_speakers`).
:func:`speakers_ready` is ``True`` once both are on this computer.

**Measured 2026-10-17 (dictation design record section 41).** Punctuation:
not adopted. The CT-Transformer writes Chinese full-width marks into English
text, and neither it nor the English cased model came near the engines' own
marks. Speaker labels: pyannote 3.0 with NeMo TitaNet small at threshold 0.8
labelled 92 and 89 percent of turns right (two and three voices) at about a
fifth of one thread and under 400 MB. Measured again on 2026-12-15 with the
pinned files, before switching it on (``model_catalog_speakers``).

wx-free. sherpa-onnx is passed in, never imported here.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.transcription.speakers import as_voice_spans, speaker_numbers
from quill.core.windows_dictation.model_catalog_speakers import (
    EMBEDDING_FILE,
    SEGMENTATION_FILE,
    SPEAKER_FINDING,
)

__all__ = [
    "PUNCTUATION_ADOPTED",
    "SPEAKERS_ADOPTED",
    "SPEAKERS_UNAVAILABLE",
    "Turn",
    "build_diarizer",
    "build_punctuator",
    "label_spans",
    "punctuate",
    "punctuation_ready",
    "speaker_model_paths",
    "speaker_turns",
    "speakers_ready",
]

#: Switched on only after B-1 shows the English punctuation model helps.
PUNCTUATION_ADOPTED = False
#: Switched on 2026-12-15: both models pinned, measured and wired in.
SPEAKERS_ADOPTED = True

#: Folders under the shared model store a pinned model will use.
PUNCTUATION_FOLDER = "punctuation-ct-transformer"
SPEAKERS_FOLDER = SPEAKER_FINDING.folder

#: Said (as a transcription warning) when somebody asks for speaker labels and
#: the two models are not on this computer.
SPEAKERS_UNAVAILABLE = (
    "Speaker labels need the two speaker finding models, which are not on this computer, "
    "so the transcript has none. Download them in Dictation Settings, Speech Models, "
    "or check Find speakers in Transcribe a Recording."
)

_THREADS = 2


def _store_file(folder: str, name: str) -> Path | None:
    from quill.core.windows_dictation.model_store import downloads_root

    path = downloads_root() / folder / name
    return path if path.is_file() else None


# -- punctuation --------------------------------------------------------------- #


def punctuation_ready(find: Callable[[str, str], Path | None] = _store_file) -> bool:
    """Adopted, and its model on this computer."""
    return PUNCTUATION_ADOPTED and find(PUNCTUATION_FOLDER, "model.onnx") is not None


def build_punctuator(sherpa_onnx: Any, model: Path, *, threads: int = _THREADS) -> Any:
    """sherpa-onnx's offline punctuation for the CT-Transformer at *model*."""
    config = sherpa_onnx.OfflinePunctuationConfig(
        model=sherpa_onnx.OfflinePunctuationModelConfig(
            ct_transformer=str(model), num_threads=threads, provider="cpu"
        )
    )
    return sherpa_onnx.OfflinePunctuation(config)


def punctuate(punctuator: Any, text: str) -> str:
    """*text* with marks added; *text* unchanged when the pass fails or is empty,
    because a pass that could not run must never lose words."""
    if not text.strip():
        return text
    try:
        marked = str(punctuator.add_punctuation(text))
    except Exception:  # noqa: BLE001 - the unpunctuated words are still right
        return text
    return marked if marked.strip() else text


# -- speaker labels ------------------------------------------------------------ #


@dataclass(frozen=True, slots=True)
class Turn:
    """One stretch of one voice, in seconds."""

    start: float
    end: float
    speaker: int


def speaker_model_paths(
    find: Callable[[str, str], Path | None] = _store_file,
) -> tuple[Path, Path] | None:
    """``(segmentation, embedding)`` model files on this computer, or None
    when either is missing (or speaker finding is not adopted)."""
    if not SPEAKERS_ADOPTED:
        return None
    if find is _store_file:
        from quill.core.windows_dictation.model_store import installed

        if not installed(SPEAKER_FINDING):
            return None
    files: dict[str, Path] = {}
    for item in SPEAKER_FINDING.files:
        path = find(SPEAKERS_FOLDER, item.name)
        if path is None:
            return None
        files[item.name] = path
    return files[SEGMENTATION_FILE.name], files[EMBEDDING_FILE.name]


def speakers_ready(
    find: Callable[[str, str], Path | None] = _store_file,
    newer: Callable[[], bool] | None = None,
) -> bool:
    """A speaker finder can run here: the newer model and its onnxruntime
    (speakers_nemotron.py), or both older models."""
    if newer is None:
        from quill.core.windows_dictation.speakers_nemotron import nemotron_ready

        newer = nemotron_ready
    return newer() or speaker_model_paths(find) is not None


def build_diarizer(
    sherpa_onnx: Any,
    segmentation: Path,
    embedding: Path,
    *,
    speakers: int = -1,
    threshold: float = 0.8,
    threads: int = _THREADS,
) -> Any:
    """sherpa-onnx's offline speaker diarization. *speakers* is ``-1`` to let
    the clustering decide, or the number the person knows took part.
    *threshold* 0.8 is the measured best with pyannote segmentation 3.0 and
    NeMo TitaNet small (design record section 41: 91.7 and 88.6 percent of
    turns right for two and three voices; 0.5 over-split every conversation)."""
    config = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(segmentation)
            ),
            num_threads=threads,
            provider="cpu",
        ),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=str(embedding), num_threads=threads, provider="cpu"
        ),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=speakers, threshold=threshold),
    )
    return sherpa_onnx.OfflineSpeakerDiarization(config)


def speaker_turns(
    diarizer: Any, samples: Any, step: Callable[[int, int], bool] | None = None
) -> list[Turn]:
    """Who spoke when, in 16 kHz *samples*, in order.

    *step(done, total)* is called as sherpa-onnx works through the recording's
    chunks. The pinned sherpa-onnx 1.13.8 ignores the callback's return
    (c-api.h, OfflineSpeakerDiarizationProgressCallback). Check cancellation
    again after process() returns, before using the result."""
    if step is None:
        result = diarizer.process(samples)
    else:
        result = diarizer.process(
            samples, callback=lambda done, total: 1 if step(int(done), int(total)) else 0
        )
    ordered = result.sort_by_start_time() if hasattr(result, "sort_by_start_time") else result
    return [Turn(float(s.start), float(s.end), int(s.speaker)) for s in ordered]


def label_spans(spans: Sequence[tuple[float, float]], turns: Sequence[Turn]) -> list[str]:
    """``"Speaker 1"`` and so on for each ``(start, end)`` span: the voice that
    covers most of it, numbered in the order the voices are first heard. ``""``
    for a span no voice covers. The rule itself lives in
    :mod:`quill.core.transcription.speakers` (one copy, shared with the
    transcript model); this keeps its old name and behaviour."""
    numbers = speaker_numbers(spans, as_voice_spans(turns))
    return ["" if number is None else f"Speaker {number}" for number in numbers]
