"""Speaker finding's model: who spoke when, on this computer.

Transcribe a Recording's **Find speakers** (transcription plan, section 4;
speaker-finding-nemotron-prd.md) runs NVIDIA's Nemotron-3 speaker model before
the words (:mod:`~quill.core.windows_dictation.speakers_first`): it marks, every
10 ms, which of up to eight people is talking, so each piece of the recording
is recognised already knowing who said it. It runs on the processor through
onnxruntime (:mod:`quill.core.transcription.sortformer`); it needs no torch or
graphics card, and it sends no audio online.

**Pinned exactly like the speech models** (:mod:`model_catalog`): each file
names its Hugging Face repository and fixed commit, its size and its SHA-256.

**Not a speech engine.** It is kept out of
:data:`~quill.core.windows_dictation.model_catalog.CATALOGUE`, so no Speech
engine list, recommendation or model menu ever offers it as a way to hear words.

**The earlier pair is retired** (2026-12-17, speaker-finding T11). From
2026-12-15 to 2026-12-16 Find speakers ran sherpa-onnx's pyannote segmentation
3.0 with NeMo TitaNet small after the words. Nemotron replaced it the next day
(94, 93 and 93 percent of turns right with two, three and four voices, against
88, 70 and 73), and it never reached a release, so it was removed rather than
kept for a release. :data:`EARLIER_SPEAKER_FINDING` is only what Speech Models
needs to find a copy a test build downloaded and remove it: it is never
offered, downloaded, retried or run (:func:`speaker_model` does not return it).

Pure data and wx-free.
"""

from __future__ import annotations

from quill.core.windows_dictation.model_types import (
    CPU_ONLY,
    DownloadableModel,
    DownloadFile,
    megabytes,
)

__all__ = [
    "EARLIER_SPEAKER_FINDING",
    "NEMOTRON_MINUTES_PER_HOUR",
    "SPEAKER_FINDING_NEMOTRON",
    "SPEAKER_KIND",
    "SPEAKER_MODELS",
    "is_retired",
    "is_speaker_model",
    "speaker_details",
    "speaker_downloaded",
    "speaker_minutes",
    "speaker_model",
]

#: Its loader kind: never a speech engine's.
SPEAKER_KIND = "speaker_finding"


def speaker_minutes(audio_seconds: float) -> int:
    """About how many minutes Find speakers adds for *audio_seconds* of recording
    (at least 1, so a short recording is never promised "0 minutes")."""
    return max(1, round(audio_seconds * NEMOTRON_SECONDS_PER_AUDIO_SECOND / 60))


# -- NVIDIA Nemotron-3-Diarization (2026-12-16) -----------------------------------
#
# One model that marks, every 10 ms, which of up to eight people is talking
# (docs/design/speaker-finding-nemotron-prd.md). Run through onnxruntime by
# quill.core.transcription.sortformer, before the words, so each piece of the
# recording is recognised already knowing who said it. Measured 2026-12-16 on
# the same kind of known-answer conversations as the earlier pair (115 of them,
# ten readers): 94, 93 and 93 percent of turns right with two, three and four
# voices, where the earlier pair scored 88, 70 and 73; and the right count, two,
# on an 80-minute two-host podcast where the earlier pair found six.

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
        "even in the middle of a sentence. It handles three or more people well, and "
        "it does not need to be told how many people there are. About 121 MB, plus "
        "about 17 MB of supporting software if this program does not have it already. " + CPU_ONLY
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


# -- the earlier pair, retired 2026-12-17: found and removed, never run ----------

_SEGMENTATION_REPO = "csukuangfj/sherpa-onnx-pyannote-segmentation-3-0"
_SEGMENTATION_COMMIT = "9403a6902bb58e3d5ae8c7e77c3422de279db2e0"
_EMBEDDING_REPO = "csukuangfj/speaker-embedding-models"
_EMBEDDING_COMMIT = "7829dca2f727a909e19d85983779c16db91a8f98"

#: The files a copy holds, by name and size, so Speech Models can tell it is
#: there and what removing it frees. Never fetched again.
_EARLIER_FILES = (
    DownloadFile(
        "model.int8.onnx",
        "segmentation",
        1_540_506,
        "d582f4b4c6b48205de7e0643c57df0df5615a3c176189be3fc461e9d18827b5d",
        _SEGMENTATION_REPO,
        _SEGMENTATION_COMMIT,
    ),
    DownloadFile(
        "LICENSE",
        "licence",
        1_061,
        "14d7016ad68e7394d6e6b78d96cc2ae431c905287b89674cfdf021e79e62b8ba",
        _SEGMENTATION_REPO,
        _SEGMENTATION_COMMIT,
    ),
    DownloadFile(
        "nemo_en_titanet_small.onnx",
        "embedding",
        40_257_283,
        "ad4a1802485d8b34c722d2a9d04249662f2ece5d28a7a039063ca22f515a789e",
        _EMBEDDING_REPO,
        _EMBEDDING_COMMIT,
    ),
)

EARLIER_SPEAKER_FINDING = DownloadableModel(
    id="speaker_finding",
    name="Earlier speaker finding models",
    good_for=f"Replaced by {SPEAKER_FINDING_NEMOTRON.name}.",
    description=(
        "These two speaker finding models were used by a test build: pyannote "
        "segmentation 3.0 and NVIDIA TitaNet small. Find speakers no longer uses them; "
        f"it uses {SPEAKER_FINDING_NEMOTRON.name}, which is more accurate."
    ),
    group="Speaker finding",
    kind=SPEAKER_KIND,
    languages=(),
    works_best_on="",
    accuracy="",
    repo=_SEGMENTATION_REPO,
    commit=_SEGMENTATION_COMMIT,
    files=_EARLIER_FILES,
    licence="MIT (pyannote segmentation 3.0) and Apache 2.0 (NVIDIA TitaNet small)",
    licence_url="",
    source="",
    cost_factor=0.0,
    folder="speaker-finding",
)

#: Every speaker finding download (the earlier pair is not one).
SPEAKER_MODELS = (SPEAKER_FINDING_NEMOTRON,)
_RETIRED = (EARLIER_SPEAKER_FINDING,)


def speaker_downloaded(model: DownloadableModel) -> str:
    """Said when a speaker finding download finishes."""
    return f"{model.name} is downloaded. Find speakers can now be used."


def speaker_model(model_id: object, *, retired: bool = False) -> DownloadableModel | None:
    """The speaker finding download *model_id* names, else ``None``. The
    earlier pair only with *retired*, which only removing a copy asks for."""
    wanted = str(model_id or "").strip().lower()
    models = SPEAKER_MODELS + (_RETIRED if retired else ())
    return next((model for model in models if model.id == wanted), None)


def is_speaker_model(model: DownloadableModel | None) -> bool:
    return model is not None and model.kind == SPEAKER_KIND


def is_retired(model: DownloadableModel | None) -> bool:
    """A retired speaker model: listed only to be removed."""
    return model is not None and any(model.id == old.id for old in _RETIRED)


def speaker_details(model: DownloadableModel, folder: object, status: str) -> str:
    """Speech Models' details box for a speaker finding row."""
    if is_retired(model):
        return "\n".join([
            f"{model.description} Remove deletes them and frees {megabytes(model.disk_bytes)}.",
            f"Saved in: {folder}",
            f"Status: {status}.",
        ])
    return "\n".join([
        model.description,
        f"Good for: {model.good_for}",
        f"Download: {megabytes(model.download_bytes)}. On disk: {megabytes(model.disk_bytes)}.",
        f"Works best on: {model.works_best_on}",
        (
            f"Time: measured on our test computer, it adds about {NEMOTRON_MINUTES_PER_HOUR} "
            "minutes for an hour of recording, before the words are written; a slower "
            "computer takes longer (measured 2026-12-16)."
        ),
        f"Accuracy: {model.accuracy}",
        f"Licence: {model.licence}. {model.licence_url}",
        f"Saved in: {folder}",
        f"Status: {status}.",
    ])
