"""Punctuation after recognition, and whether Find speakers can run (dict.md D-29).

* **Punctuation** -- sherpa-onnx's ``OfflinePunctuation`` (a CT-Transformer),
  for engines that write no marks of their own: Windows speech recognition
  optionally, and Zipformer transducers if they join the catalogue. Every model
  dictation offers today punctuates by itself, so nothing needs it yet.
* **Speaker labels** -- Transcribe a Recording's Find speakers, in QUILL, QUILL
  Lite, QUILL Cast and QUILL Transcribe, runs NVIDIA's Nemotron-3 speaker model
  before the words (:mod:`~quill.core.windows_dictation.speakers_first`).
  :func:`speakers_ready` says whether it can run here.

**Punctuation is built, not switched on**: its model's English quality is
unverified (gate it on the real-voice benchmark, B-1), so
:data:`PUNCTUATION_ADOPTED` is ``False`` and :func:`punctuation_ready` stays
``False``. Measured 2026-10-17 (dictation design record section 41): the
CT-Transformer writes Chinese full-width marks into English text, and neither
it nor the English cased model came near the engines' own marks.

**The earlier speaker pair is retired** (2026-12-17, speaker-finding T11):
sherpa-onnx's pyannote segmentation with NeMo TitaNet small, which ran after
the words from 2026-12-15, scored 88, 70 and 73 percent of turns right with two,
three and four voices against Nemotron's 94, 93 and 93, and never reached a
release. Its diarizer, its model paths and its cleanup were removed; a copy a
test build downloaded can still be removed in Speech Models
(:data:`~quill.core.windows_dictation.model_catalog_speakers.EARLIER_SPEAKER_FINDING`).

wx-free. sherpa-onnx is passed in, never imported here.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

__all__ = [
    "PUNCTUATION_ADOPTED",
    "SPEAKERS_UNAVAILABLE",
    "build_punctuator",
    "punctuate",
    "punctuation_ready",
    "speakers_ready",
]

#: Switched on only after B-1 shows the English punctuation model helps.
PUNCTUATION_ADOPTED = False

#: The folder under the shared model store the punctuation model will use.
PUNCTUATION_FOLDER = "punctuation-ct-transformer"

#: Said (as a transcription warning) when somebody asks for speaker labels and
#: the speaker model is not on this computer.
SPEAKERS_UNAVAILABLE = (
    "Speaker labels need the speaker finding model, which is not on this computer, "
    "so the transcript has none. Download it in Dictation Settings, Speech Models, "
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


def speakers_ready(newer: Callable[[], bool] | None = None) -> bool:
    """Find speakers can run here: the Nemotron-3 model and its onnxruntime
    (:func:`~quill.core.windows_dictation.speakers_nemotron.nemotron_ready`)."""
    if newer is None:
        from quill.core.windows_dictation.speakers_nemotron import nemotron_ready

        newer = nemotron_ready
    return newer()
