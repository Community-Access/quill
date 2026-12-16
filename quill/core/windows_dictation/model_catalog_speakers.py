"""Speaker finding's two models: who spoke when, on this computer.

Transcribe a Recording's **Find speakers** (transcription plan, section 4 and
appendix A.3) runs sherpa-onnx's offline speaker diarization after the words
are written: a **segmentation** model finds where voices start and stop and
change over, an **embedding** model turns each stretch into a voice print, and
clustering groups the prints into speakers. Both run on the processor through
the same sherpa-onnx every local speech model uses; neither needs torch or a
graphics card, and neither sends audio online.

* **pyannote segmentation 3.0** (MIT, CNRS), in sherpa-onnx's export, the
  8-bit form: ``csukuangfj/sherpa-onnx-pyannote-segmentation-3-0``.
* **NVIDIA TitaNet small** (Apache 2.0), in sherpa-onnx's export:
  ``csukuangfj/speaker-embedding-models``.

**Pinned exactly like the speech models** (:mod:`model_catalog`): each file
names its Hugging Face repository and fixed commit, its size and its SHA-256
-- the LFS object id from the Hugging Face API for the models, and for the
small ``LICENSE`` file a download hashed here. Every file was downloaded whole
on 2026-12-15 and matched its pin, and the pair ran a real decode on
sherpa-onnx 1.13.8 (``tests/unit/core/test_speaker_models_real.py``).

**One download.** The two are one entry, :data:`SPEAKER_FINDING`, because
neither does anything without the other: one row in Speech Models, one
question, one Download and one Remove, into one folder of the shared model
store. Each file still carries its own repository and commit
(:attr:`~quill.core.windows_dictation.model_types.DownloadFile.repo`).

**Not a speech engine.** It is kept out of
:data:`~quill.core.windows_dictation.model_catalog.CATALOGUE`, so no Speech
engine list, recommendation or model menu ever offers it as a way to hear words.

Pure data and wx-free.
"""

from __future__ import annotations

from quill.core.windows_dictation.model_types import (
    CPU_ONLY,
    SHERPA_SOURCE,
    DownloadableModel,
    DownloadFile,
    megabytes,
)

__all__ = [
    "EMBEDDING_FILE",
    "MEASURED_THREE_COUNT_RIGHT",
    "MEASURED_THREE_VOICES",
    "MEASURED_TWO_VOICES",
    "MINUTES_PER_HOUR",
    "SECONDS_PER_AUDIO_SECOND",
    "SEGMENTATION_FILE",
    "SPEAKER_FINDING",
    "SPEAKER_KIND",
    "is_speaker_model",
    "speaker_details",
    "speaker_minutes",
    "speaker_model",
]

#: Its loader kind: never a speech engine's.
SPEAKER_KIND = "speaker_finding"

_SEGMENTATION_REPO = "csukuangfj/sherpa-onnx-pyannote-segmentation-3-0"
_SEGMENTATION_COMMIT = "9403a6902bb58e3d5ae8c7e77c3422de279db2e0"
_EMBEDDING_REPO = "csukuangfj/speaker-embedding-models"
_EMBEDDING_COMMIT = "7829dca2f727a909e19d85983779c16db91a8f98"

#: Hashes from the Hugging Face API (tree at each commit, ``lfs.oid``) on
#: 2026-12-15, each confirmed by downloading the file whole and hashing it.
SEGMENTATION_FILE = DownloadFile(
    "model.int8.onnx",
    "segmentation",
    1_540_506,
    "d582f4b4c6b48205de7e0643c57df0df5615a3c176189be3fc461e9d18827b5d",
    _SEGMENTATION_REPO,
    _SEGMENTATION_COMMIT,
)
#: pyannote's MIT licence, as the segmentation repository ships it (not an LFS
#: file: downloaded and hashed on 2026-12-15).
_SEGMENTATION_LICENCE = DownloadFile(
    "LICENSE",
    "licence",
    1_061,
    "14d7016ad68e7394d6e6b78d96cc2ae431c905287b89674cfdf021e79e62b8ba",
    _SEGMENTATION_REPO,
    _SEGMENTATION_COMMIT,
)
#: The embedding repository holds one file per model and no licence file;
#: NVIDIA's TitaNet-S 1.19.0 card points to the NeMo Toolkit licence.
#: The version-specific source is in NeMo's label_models.py (titanet_small).
#: Use the small model's own terms, not another size's model card.
EMBEDDING_FILE = DownloadFile(
    "nemo_en_titanet_small.onnx",
    "embedding",
    40_257_283,
    "ad4a1802485d8b34c722d2a9d04249662f2ece5d28a7a039063ca22f515a789e",
    _EMBEDDING_REPO,
    _EMBEDDING_COMMIT,
)

#: The share of turns given to the right speaker, two and three voices,
#: measured on 2026-12-15 (see ``tests/unit/core/test_speaker_models_real.py``).
MEASURED_TWO_VOICES = 89
MEASURED_THREE_VOICES = 74
#: Three-voice tests (of 10) where it found three speakers: 71 of 120 measured.
MEASURED_THREE_COUNT_RIGHT = 6
#: Minutes it adds for an hour of recording on the test computer (7.1 measured:
#: 22.8 minutes of audio in 162 seconds), and the same as a rate per second.
MINUTES_PER_HOUR = 7
SECONDS_PER_AUDIO_SECOND = 0.12


def speaker_minutes(audio_seconds: float) -> int:
    """About how many minutes Find speakers adds for *audio_seconds* of recording
    (at least 1, so a short recording is never promised "0 minutes")."""
    return max(1, round(audio_seconds * SECONDS_PER_AUDIO_SECOND / 60))


SPEAKER_FINDING = DownloadableModel(
    id="speaker_finding",
    name="Speaker finding models",
    good_for="Needed by Find speakers in Transcribe a Recording.",
    description=(
        "The two models Find speakers uses to tell who spoke when: pyannote's "
        "segmentation 3.0, which finds where a voice starts and stops, and NVIDIA's "
        "TitaNet small, which tells voices apart. Each is converted for sherpa-onnx. "
        "About 42 MB together. " + CPU_ONLY
    ),
    group="Speaker finding",
    kind=SPEAKER_KIND,
    languages=(),
    works_best_on="Any computer that runs dictation; a slow one takes longer.",
    accuracy=(
        "It usually tells two voices apart. With three or more it makes more mistakes, "
        "and it can get the number of speakers wrong (it found three speakers in about "
        f"{MEASURED_THREE_COUNT_RIGHT} of 10 three-voice tests), so check the labels. "
        "Measured by QUILL on 2026-12-15 on conversations built from recordings of ten "
        f"different readers: {MEASURED_TWO_VOICES} percent of turns given to the right "
        f"speaker with two voices and {MEASURED_THREE_VOICES} percent with three. Real "
        "meetings, with people talking over each other, are harder."
    ),
    repo=_SEGMENTATION_REPO,
    commit=_SEGMENTATION_COMMIT,
    files=(SEGMENTATION_FILE, _SEGMENTATION_LICENCE, EMBEDDING_FILE),
    licence="MIT (pyannote segmentation 3.0) and Apache 2.0 (NVIDIA TitaNet small)",
    licence_url=(
        f"https://huggingface.co/{_SEGMENTATION_REPO}/blob/{_SEGMENTATION_COMMIT}/LICENSE "
        "and https://catalog.ngc.nvidia.com/orgs/nvidia/nemo/models/titanet_small/1.19.0 "
        "(https://github.com/NVIDIA/NeMo/blob/v1.19.0/LICENSE)"
    ),
    source=SHERPA_SOURCE,
    cost_factor=0.0,
    folder="speaker-finding",
)


def speaker_model(model_id: object) -> DownloadableModel | None:
    """:data:`SPEAKER_FINDING` when *model_id* names it, else ``None``."""
    found = str(model_id or "").strip().lower() == SPEAKER_FINDING.id
    return SPEAKER_FINDING if found else None


def is_speaker_model(model: DownloadableModel | None) -> bool:
    return model is not None and model.kind == SPEAKER_KIND


def speaker_details(model: DownloadableModel, folder: object, status: str) -> str:
    """Speech Models' details box for the speaker finding row."""
    return "\n".join([
        model.description,
        f"Good for: {model.good_for}",
        f"Download: {megabytes(model.download_bytes)}. On disk: {megabytes(model.disk_bytes)}.",
        f"Works best on: {model.works_best_on}",
        f"Time: measured on our test computer, it adds about {MINUTES_PER_HOUR} minutes "
        "for an hour of recording, after the words are written; a slower computer takes "
        "longer (measured 2026-12-15).",
        f"Accuracy: {model.accuracy}",
        f"Licence: {model.licence}. {model.licence_url}",
        f"Saved in: {folder}",
        f"Status: {status}.",
    ])
