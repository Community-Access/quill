"""Whisper with names: optional models that are told the words to listen for.

Speaker finding T12 (issue #4595; ``docs/design/speaker-finding-nemotron-prd.md``
section 9b). Each is a CTranslate2 conversion of an OpenAI Whisper model (the
``faster-whisper`` format), run by :mod:`quill.core.transcription.whisper_ct2`
with a hint before every phrase: in QUILL Cast the show's title, the episode's
title and the people its feed credits, and everywhere My Words and Phrases
(:mod:`~quill.core.windows_dictation.hinted_engine`). They transcribe
recordings only, never live dictation.

Every file is pinned by size and SHA-256 at a fixed commit, the way the other
entries are, and comes from Hugging Face like them. The repositories are
SYSTRAN's conversions (the faster-whisper project) and, for turbo, deepdml's;
each is tagged MIT, as OpenAI's Whisper weights and Distil-Whisper are. QUILL's
assets-v1 mirror holds older faster-whisper zips but not these; adding them
there needs the owner's go (``docs/design/speaker-finding-nemotron.md``).

The cost factors are measured: the same two minutes of the 80.6-minute podcast
on two threads, against Parakeet Unified's 3.8 (section 9b). Beam search and its
fallback make them about twice the sherpa Whisper figures. The accuracy
sentences come from the whole episode where it was run (base and small); the
distil and turbo full runs were stopped before they finished, and say so.

Pure data and wx-free.
"""

from __future__ import annotations

from quill.core.windows_dictation.model_types import (
    CPU_ONLY,
    MODEST,
    STRONG,
    DownloadableModel,
    file,
)

__all__ = ["HINTED_WHISPER"]

_OPENAI_LICENCE = "https://github.com/openai/whisper/blob/main/LICENSE"
_DISTIL_LICENCE = "https://github.com/huggingface/distil-whisper/blob/main/LICENSE"
_SYSTRAN = "Hugging Face (converted for faster-whisper by SYSTRAN)"
_TOKENIZER = (2_203_239, "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab")
_VOCABULARY_TXT = (459_861, "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913")
_VOCABULARY_JSON = (1_068_114, "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1")
_PREPROCESSOR = (340, "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711")
#: What every entry says, after its own first sentence.
_HOW = (
    "Before each phrase it is told the words to listen for: in QUILL Cast the show, "
    "the episode and the people its feed names, and everywhere your My Words and "
    "Phrases. For transcribing recordings, not live dictation."
)
_SECTION = "QUILL's test of an 80-minute two-host podcast (2026-12-17): "
#: Where that test is published, for the details box.
_WHERE = (
    " (github.com/Community-Access/quill, docs/design/speaker-finding-nemotron-prd.md, section 9b)."
)
#: The large two: they transcribe recordings, so a slow computer means a wait.
_LARGE = (
    "A computer with four or more processor cores and 16 GB of memory. On a slower "
    "one a long recording takes a long while."
)


def _hinted(
    model_id: str,
    name: str,
    *,
    first: str,
    good_for: str,
    accuracy: str,
    english: bool,
    repo: str,
    commit: str,
    files: tuple[tuple[str, str, int, str], ...],
    cost: float,
    works_best_on: str,
    source: str = _SYSTRAN,
    licence_url: str = _OPENAI_LICENCE,
) -> DownloadableModel:
    return DownloadableModel(
        id=model_id,
        name=name,
        good_for=good_for,
        description=f"{first} {_HOW} {CPU_ONLY}",
        group="Whisper with names",
        kind="whisper_ct2",
        languages=("en",) if english else ("en", "es"),
        works_best_on=works_best_on,
        accuracy=accuracy,
        repo=repo,
        commit=commit,
        files=tuple(file(*item) for item in files),
        licence="MIT",
        licence_url=licence_url,
        source=source,
        cost_factor=cost,
        folder=model_id.replace("_", "-"),
    )


HINTED_WHISPER: tuple[DownloadableModel, ...] = (
    _hinted(
        "whisper_names_base",
        "Whisper base with names",
        first="OpenAI's Whisper base, the smallest that takes names. About 150 MB.",
        good_for="The smallest download that listens for the names you give it.",
        accuracy=_SECTION
        + (
            "with the hint it spelled Nahum correctly 26 times where Parakeet Unified "
            "did 23 times, in 11 minutes on eight threads against Parakeet's 4 minutes"
        )
        + _WHERE,
        english=False,
        repo="Systran/faster-whisper-base",
        commit="ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66",
        files=(
            (
                "config.json",
                "settings",
                2_309,
                "56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a",
            ),
            (
                "model.bin",
                "model",
                145_217_532,
                "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
            ),
            ("tokenizer.json", "tokens", *_TOKENIZER),
            ("vocabulary.txt", "vocabulary", *_VOCABULARY_TXT),
        ),
        cost=14.0,
        works_best_on=MODEST,
    ),
    _hinted(
        "whisper_names_small",
        "Whisper small with names",
        first="OpenAI's Whisper small. About 490 MB.",
        good_for="Listens for the names you give it, at a size most computers handle.",
        accuracy=_SECTION
        + (
            "with the hint, hearing one speaker's turn at a time, it spelled Nahum "
            "correctly 26 times and Habakkuk 38, against 23 and 34 without the hint, "
            "in 13 minutes on eight threads"
        )
        + _WHERE,
        english=False,
        repo="Systran/faster-whisper-small",
        commit="536b0662742c02347bc0e980a01041f333bce120",
        files=(
            (
                "config.json",
                "settings",
                2_370,
                "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
            ),
            (
                "model.bin",
                "model",
                483_546_902,
                "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
            ),
            ("tokenizer.json", "tokens", *_TOKENIZER),
            ("vocabulary.txt", "vocabulary", *_VOCABULARY_TXT),
        ),
        cost=49.0,
        works_best_on=STRONG,
    ),
    _hinted(
        "whisper_names_distil",
        "Distil-Whisper large-v3 with names",
        first="Hugging Face's Distil-Whisper large-v3, English only. About 1.5 GB.",
        good_for="Near large-v3 accuracy in English, faster, listening for your names.",
        accuracy=_SECTION
        + (
            "not measured on the whole episode yet; on two minutes of it, about 1.1"
            " times the wait of large-v3-turbo"
        )
        + _WHERE,
        english=True,
        repo="Systran/faster-distil-whisper-large-v3",
        commit="c3058b475261292e64a0412df1d2681c06260fab",
        files=(
            (
                "config.json",
                "settings",
                2_690,
                "90c55f775cc4e0bb17293d0bf12f96557a486f20dea886fabd8e6075a3588b21",
            ),
            (
                "model.bin",
                "model",
                1_512_927_867,
                "b79368e19b6623813609431a6e5ee309a71506701ebc49fd7820e692dec7c5f5",
            ),
            ("preprocessor_config.json", "settings", *_PREPROCESSOR),
            (
                "tokenizer.json",
                "tokens",
                2_480_617,
                "6d8cbd7cd0d8d5815e478dac67b85a26bbe77c1f5e0c6d76d1ce2abc0e5f21ca",
            ),
            ("vocabulary.json", "vocabulary", *_VOCABULARY_JSON),
        ),
        cost=172.0,
        works_best_on=_LARGE,
        licence_url=_DISTIL_LICENCE,
    ),
    _hinted(
        "whisper_names_turbo",
        "Whisper large-v3-turbo with names",
        first="OpenAI's Whisper large-v3-turbo, the most accurate that takes names. About 1.6 GB.",
        good_for="The most accurate model that listens for the names you give it.",
        accuracy=_SECTION
        + (
            "not measured with QUILL's engine on the whole episode yet; an earlier "
            "run of the same model with the same hint spelled Nahum 26, Habakkuk "
            "39, Zenos 3 and McConkie 2 times, names the others missed"
        )
        + _WHERE,
        english=False,
        repo="deepdml/faster-whisper-large-v3-turbo-ct2",
        commit="4df90f75321148c3a29a9e2351b7ddf8f5b115a8",
        files=(
            (
                "config.json",
                "settings",
                2_263,
                "b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e",
            ),
            (
                "model.bin",
                "model",
                1_617_884_929,
                "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da",
            ),
            ("preprocessor_config.json", "settings", *_PREPROCESSOR),
            (
                "tokenizer.json",
                "tokens",
                2_710_337,
                "297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd",
            ),
            ("vocabulary.json", "vocabulary", *_VOCABULARY_JSON),
        ),
        cost=158.0,
        works_best_on=_LARGE,
        source="Hugging Face (converted for faster-whisper by deepdml)",
    ),
)
