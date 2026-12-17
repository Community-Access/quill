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
    "NEMOTRON_MINUTES_PER_HOUR",
    "SPEAKER_FINDING_NEMOTRON",
    "MEASURED_THREE_COUNT_RIGHT",
    "MEASURED_THREE_VOICES",
    "MEASURED_TWO_VOICES",
    "MINUTES_PER_HOUR",
    "SECONDS_PER_AUDIO_SECOND",
    "SEGMENTATION_FILE",
    "SPEAKER_FINDING",
    "SPEAKER_KIND",
    "SPEAKER_MODELS",
    "PLURAL_SPEAKER_MODELS",
    "speaker_downloaded",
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


def speaker_minutes(audio_seconds: float, *, newer: bool = False) -> int:
    """About how many minutes Find speakers adds for *audio_seconds* of recording
    (at least 1, so a short recording is never promised "0 minutes"), with the
    newer model when *newer*, else the older pair."""
    rate = NEMOTRON_SECONDS_PER_AUDIO_SECOND if newer else SECONDS_PER_AUDIO_SECOND
    return max(1, round(audio_seconds * rate / 60))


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


# -- the newer model: NVIDIA Nemotron-3-Diarization (2026-12-16) ----------------
#
# One model that marks, every 10 ms, which of up to eight people is talking
# (docs/design/speaker-finding-nemotron-prd.md). Run through onnxruntime by
# quill.core.transcription.sortformer, before the words, so each piece of the
# recording is recognised already knowing who said it. Measured 2026-12-16 on
# the same kind of known-answer conversations as the older pair (115 of them,
# ten readers): 94, 93 and 93 percent of turns right with two, three and four
# voices, where the older pair scored 88, 70 and 73; and the right count, two,
# on an 80-minute two-host podcast where the older pair found six.

_NEMOTRON_REPO = "onnx-community/Nemotron-3-Diarization-ONNX"
_NEMOTRON_COMMIT = "353b6f8ad2cac3580e982d7fbdf0a010786b0406"
_NVIDIA_REPO = "nvidia/Nemotron-3-Diarization"
_NVIDIA_COMMIT = "52a432672732425e4c19765b9fec9b5810e6f4ba"

#: Hashes from the Hugging Face API (tree at each commit, ``lfs.oid``) on
#: 2026-12-16, each confirmed by downloading the file whole and hashing it;
#: the small files (not LFS) downloaded and hashed here. The graph reads its
#: weights from ``model_quantized.onnx_data`` beside it, by that exact name.
_NEMOTRON_FILES = (
    DownloadFile(
        "onnx/model_quantized.onnx",
        "diarization",
        364_375,
        "fff7d18c7439c9fdc1c6c4dfec924cb42d3344264ca879780dfaf7ee886e6c1e",
    ),
    DownloadFile(
        "onnx/model_quantized.onnx_data",
        "diarization",
        120_479_872,
        "002d7483e1c865c35c82220fdb378f185ff213c6d35922b38ae421c8ec72c338",
    ),
    DownloadFile(
        "config.json",
        "settings",
        1_623,
        "a758bf59867e27a7d92cf7a9149cae6dfc212b408b2ba74bfb87994708a803c5",
    ),
    #: NVIDIA's model card: the notice of origin OpenMDW-1.1 asks a copy to keep.
    DownloadFile(
        "README.md",
        "licence",
        44_081,
        "111370508eeeb0f397b13cef6c0d5c6cfa55a0f7089c8df7dd54dd2e8e597e86",
        _NVIDIA_REPO,
        _NVIDIA_COMMIT,
    ),
)

NEMOTRON_TWO_VOICES = 94
NEMOTRON_THREE_VOICES = 93
NEMOTRON_FOUR_VOICES = 93
#: Measured 2026-12-16 on the test computer with four threads: 2,519 seconds of
#: conversations in 113 seconds, about 2.7 minutes for an hour of recording.
NEMOTRON_MINUTES_PER_HOUR = 3
NEMOTRON_SECONDS_PER_AUDIO_SECOND = 0.045

SPEAKER_FINDING_NEMOTRON = DownloadableModel(
    id="speaker_finding_nemotron",
    name="Speaker finding (Nemotron)",
    good_for="Find speakers in Transcribe a Recording: the more accurate model.",
    description=(
        "NVIDIA's Nemotron-3 speaker finder. It notices, moment by moment, which of up to "
        "eight people is talking, so the transcript changes speaker in the right place, "
        "even in the middle of a sentence. It is more accurate than the older speaker "
        "finding models, especially with three or more people, and it does not need to be "
        "told how many people there are. About 121 MB, plus about 17 MB of supporting "
        "software if this program does not have it already. " + CPU_ONLY
    ),
    group="Speaker finding",
    kind=SPEAKER_KIND,
    languages=(),
    works_best_on="Any computer that runs dictation; a slow one takes longer.",
    accuracy=(
        "Measured by QUILL on 2026-12-16 on conversations built from recordings of ten "
        f"different readers: {NEMOTRON_TWO_VOICES} percent of turns given to the right "
        f"speaker with two voices, {NEMOTRON_THREE_VOICES} with three and "
        f"{NEMOTRON_FOUR_VOICES} with four. When it is wrong it usually splits one person "
        "into two, so check the labels. Real meetings, with people talking over each "
        "other, are harder. It handles up to eight speakers."
    ),
    repo=_NEMOTRON_REPO,
    commit=_NEMOTRON_COMMIT,
    files=_NEMOTRON_FILES,
    licence="OpenMDW-1.1 (NVIDIA Nemotron-3-Diarization; ONNX conversion by onnx-community)",
    licence_url=(
        "https://openmdw.ai/license/1-1/ and "
        f"https://huggingface.co/{_NVIDIA_REPO}/blob/{_NVIDIA_COMMIT}/README.md"
    ),
    source="Hugging Face (NVIDIA's model, converted to ONNX by onnx-community)",
    cost_factor=0.0,
    folder="speaker-finding-nemotron",
)

#: Every speaker finding download, newest first.
SPEAKER_MODELS = (SPEAKER_FINDING_NEMOTRON, SPEAKER_FINDING)
#: The downloads whose name is plural ("Speaker finding models are downloaded").
PLURAL_SPEAKER_MODELS = frozenset({SPEAKER_FINDING.id})


def speaker_downloaded(model: DownloadableModel) -> str:
    """Said when a speaker finding download finishes."""
    verb = "are" if model.id in PLURAL_SPEAKER_MODELS else "is"
    return f"{model.name} {verb} downloaded. Find speakers can now be used."


def speaker_model(model_id: object) -> DownloadableModel | None:
    """The speaker finding download *model_id* names, else ``None``."""
    wanted = str(model_id or "").strip().lower()
    return next((model for model in SPEAKER_MODELS if model.id == wanted), None)


def is_speaker_model(model: DownloadableModel | None) -> bool:
    return model is not None and model.kind == SPEAKER_KIND


def _time_sentence(model: DownloadableModel) -> str:
    if model.id == SPEAKER_FINDING_NEMOTRON.id:
        return (
            f"Time: measured on our test computer, it adds about {NEMOTRON_MINUTES_PER_HOUR} "
            "minutes for an hour of recording, before the words are written; a slower "
            "computer takes longer (measured 2026-12-16)."
        )
    return (
        f"Time: measured on our test computer, it adds about {MINUTES_PER_HOUR} minutes "
        "for an hour of recording, after the words are written; a slower computer takes "
        "longer (measured 2026-12-15)."
    )


def speaker_details(model: DownloadableModel, folder: object, status: str) -> str:
    """Speech Models' details box for the speaker finding row."""
    return "\n".join([
        model.description,
        f"Good for: {model.good_for}",
        f"Download: {megabytes(model.download_bytes)}. On disk: {megabytes(model.disk_bytes)}.",
        f"Works best on: {model.works_best_on}",
        _time_sentence(model),
        f"Accuracy: {model.accuracy}",
        f"Licence: {model.licence}. {model.licence_url}",
        f"Saved in: {folder}",
        f"Status: {status}.",
    ])
