"""Which speech models can transcribe a recording here, which one to suggest,
and how long it should take.

Transcribe a Recording offers **every engine the person has**, and only those:

* the two built into every copy -- Moonshine tiny (English) and Whisper tiny
  (English, and multilingual for Spanish);
* every optional model they downloaded in Dictation Settings, Speech Models
  (:func:`~quill.core.windows_dictation.model_store.installed_models`);
* OpenAI's transcription models, where an OpenAI key is saved in Use My Own AI
  Key and Safe Mode is off -- the list read live from OpenAI, exactly as More
  Dictation Settings reads it, less the live-only models (``gpt-live-transcribe``
  takes a microphone, not a file).

Windows speech recognition and Windows voice typing are not offered: both
listen to a microphone and cannot be handed a file.

**The suggestion is the most accurate local model they have for the
recording's language** (:func:`file_rank`). A file is not live dictation:
nobody is waiting at the end of each phrase, so a model too slow to keep up
with a talker is fine here as long as the wait is said up front. The order
follows published accuracy, with a preference for models that hear a whole
phrase at once (Parakeet TDT and Whisper) over streaming ones:

* **English** (:data:`FILE_RANK`): Parakeet Unified first. It has the best
  published English accuracy of the set -- an Open ASR Leaderboard average of
  5.91 percent of words wrong on NVIDIA's card, against 6.34 for Parakeet TDT
  v3, whose own sherpa-onnx package measures it at 11.16 on FLEURS English --
  and it made the fewest mistakes in QUILL's own real-speech test (2026-10-22:
  3.2 percent on the held-out audiobooks, against v3's 3.8). Then Parakeet
  Ultra and v3, Nemotron, and Whisper turbo before the rest of the Whisper
  family, large to small.
* **Every other language** (:data:`FILE_RANK_OTHER`): Parakeet Ultra first
  (25-language FLEURS average 9.55 against v3's 11.62, on Moondream's card),
  then v3 for a computer that still has it, Nemotron, and Whisper turbo. Parakeet
  Unified is English only and never listed here.

Parakeet v3, Whisper medium and Whisper large-v3 are no longer offered for
download (``superseded_by`` in the catalogue); a computer that has one still
transcribes with it, and each ranks below its successor, never above.

The built-in two are last either way. A cloud service -- OpenAI, Google Gemini
or Microsoft Azure, each set up in Set Up Cloud Transcription -- is never
suggested: it costs money and sends the recording away, so it is only ever
chosen.

**The estimate** (:func:`estimate_seconds`) is the measured speed of each model
(seconds of computing per second of speech on one processor thread, 2026-10-05
dictbench, :attr:`~quill.core.windows_dictation.model_types.DownloadableModel.cost_factor`)
on this computer's class -- the two-second check's hardware answer, without
running a model -- spread over the two threads transcription uses.

Pure and wx-free, apart from asking the model store what is downloaded.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from quill.core.windows_dictation.model_catalog import DownloadableModel, downloadable

__all__ = [
    "FILE_CONSENT_TEXT",
    "FILE_RANK",
    "FILE_RANK_OTHER",
    "FileModel",
    "OPENAI_PREFIX",
    "default_model",
    "describe",
    "estimate_seconds",
    "estimate_sentence",
    "file_models",
    "file_rank",
    "openai_file_models",
    "spoken_length",
]

OPENAI_PREFIX = "openai:"

#: Most accurate first, for English. Ids not listed (a model added to the
#: catalogue later) rank after these and before the built-in two.
FILE_RANK: tuple[str, ...] = (
    "parakeet_unified",
    "parakeet_ultra",
    "parakeet",
    "nemotron",
    "whisper_turbo",
    "whisper_large_v3",
    "whisper_medium",
    "whisper_small",
    "moonshine_base",
    "whisper_base_en",
    "whisper_base",
    "whisper",
    "moonshine",
)

#: Most accurate first, for every language but English: the multilingual
#: Parakeets lead, and Whisper turbo comes before the superseded large-v3 and
#: medium, which are no more accurate for their far greater wait.
FILE_RANK_OTHER: tuple[str, ...] = (
    "parakeet_ultra",
    "parakeet",
    "nemotron",
    "whisper_turbo",
    "whisper_large_v3",
    "whisper_medium",
    "whisper_small",
    "whisper_base",
    "parakeet_unified",
    "moonshine_base",
    "whisper_base_en",
    "whisper",
    "moonshine",
)


def file_rank(language: str = "en") -> tuple[str, ...]:
    """The suggestion order for a recording in *language*, most accurate first."""
    return FILE_RANK if language == "en" else FILE_RANK_OTHER


#: The built-in engines' cost, as a multiple of Moonshine tiny's: Whisper
#: tiny.en measured 0.20 against Moonshine tiny's 0.05 (2026-10-05).
_BUILT_IN_COST = {"moonshine": 1.0, "whisper": 4.0}
#: Moonshine tiny's seconds per second of speech on one thread, on a modest and
#: a capable computer (speed_check's own fallback figures).
_WEAK_TINY, _CAPABLE_TINY = 0.12, 0.05
#: Two threads are not twice one: measured about 1.6 times on the dictbench
#: machine for the transducer and Whisper models.
_TWO_THREADS = 1.6
#: Reading the file and finding the pauses, on top of recognising: seconds of
#: computing per second of recording (measured 2026-10-05 on a three-minute MP3,
#: where Moonshine tiny took 0.06 in all).
_READING = 0.02

#: What the person agrees to before a recording leaves the computer.
FILE_CONSENT_TEXT = (
    "Transcribing with OpenAI sends this recording to OpenAI.\n\n"
    "The speech in the file is sent, a minute or so at a time, over an encrypted "
    "connection to OpenAI with the OpenAI key saved in Use My Own AI Key, and the "
    "words come back. OpenAI bills your account by the minute of audio. Nothing "
    "goes through QUILL's servers, and QUILL keeps no copy.\n\n"
    "OpenAI's own policies apply to what it receives: by default OpenAI does not "
    "train on data sent through its API, and may keep it for up to 30 days to "
    "watch for abuse. Read OpenAI's terms at openai.com/policies before you agree.\n\n"
    "Only send recordings you have the right to share, and the agreement of the "
    "people who speak in them. The models on this computer never send anything "
    "anywhere.\n\n"
    "Send this recording to OpenAI?"
)


@dataclass(frozen=True, slots=True)
class FileModel:
    """One row of the Speech model list."""

    #: An engine id (``moonshine``, ``parakeet``...), or ``openai:<model>``.
    id: str
    label: str
    #: What the details box says about it.
    description: str
    languages: tuple[str, ...]
    #: Cost relative to Moonshine tiny; ``None`` for OpenAI, whose speed is the network's.
    cost_factor: float | None
    #: Can translate into English (multilingual Whisper; D-26's dialog parity).
    translates: bool = False
    #: The recording's language it was listed for, which decides its rank.
    language: str = "en"

    @property
    def cloud(self) -> bool:
        """Whether it sends the recording away: OpenAI, Google Gemini or Microsoft Azure."""
        from quill.core.windows_dictation.cloud_files import is_cloud_model

        return is_cloud_model(self.id)

    @property
    def openai_model(self) -> str:
        return self.id[len(OPENAI_PREFIX) :] if self.id.startswith(OPENAI_PREFIX) else ""

    @property
    def name(self) -> str:
        """The label without its parenthesis, for sentences."""
        return self.label.split(" (", 1)[0]

    @property
    def rank(self) -> int:
        order = file_rank(self.language)
        if self.cloud:
            return len(order) + 10
        if self.id in order:
            return order.index(self.id)
        return order.index("whisper") - 1


_BUILT_IN = (
    FileModel(
        "moonshine",
        "Moonshine tiny (built in, fastest; Lightweight)",
        "The fastest bundled model, good on clear speech from one "
        "person close to the microphone: a voice note, a dictated letter. English only.",
        ("en",),
        _BUILT_IN_COST["moonshine"],
    ),
    FileModel(
        "whisper",
        "Whisper tiny (built in; Lightweight)",
        "A little slower than Moonshine and a little more "
        "forgiving of accents; for Spanish it is the multilingual Whisper tiny.",
        ("en", "es"),
        _BUILT_IN_COST["whisper"],
        translates=True,  # for Spanish it is the multilingual Whisper tiny
    ),
)


def openai_file_models(available: Sequence[str]) -> list[str]:
    """Offer gpt-transcribe only if returned for this account."""
    from quill.core.windows_dictation.openai_models import REPLACEMENT

    return [REPLACEMENT] if REPLACEMENT in available else []


def file_models(
    language: str = "en",
    openai_models: Sequence[str] = (),
    *,
    installed: Sequence[DownloadableModel] | None = None,
    built_in: Sequence[str] | None = None,
    cloud: Sequence[tuple[str, str, str]] = (),
) -> list[FileModel]:
    """Every model that can transcribe *language* here, most accurate first.

    *openai_models* is OpenAI's live list for the person's key (empty until it
    has been read, or where there is no key); they are added only where
    :func:`~quill.core.windows_dictation.openai_models.cloud_problem` has no
    objection. *cloud* is the Google Gemini and Microsoft Azure rows set up in
    Set Up Cloud Transcription (:func:`~quill.core.windows_dictation.cloud_files.offered_models`),
    ``(id, label, description)``; they come last, after OpenAI's.
    """
    from quill.core.windows_dictation.openai_models import cloud_problem

    if installed is None:
        from quill.core.windows_dictation.model_store import installed_models

        installed = installed_models()
    if built_in is None:
        from quill.core.windows_dictation.recording_models import bundled

        built_in = bundled(language)
    rows = [
        replace(model, language=language)
        for model in _BUILT_IN
        if model.id in built_in and language in model.languages
    ]
    for model in installed:
        if language in model.languages:
            rows.append(
                FileModel(
                    model.id,
                    f"{model.name} (downloaded; {model.tier})",
                    f"{model.good_for} {model.works_best_on}",
                    model.languages,
                    model.cost_factor,
                    translates="translate" in model.tasks,
                    language=language,
                )
            )
    rows.sort(key=lambda row: row.rank)
    if openai_models and not cloud_problem():
        for name in openai_file_models(openai_models):
            rows.append(
                FileModel(
                    OPENAI_PREFIX + name,
                    f"OpenAI {name} (your own key; sends the recording to OpenAI)",
                    "Very accurate, especially with several voices, accents and noise, "
                    "and it needs an internet connection. The recording is sent to "
                    "OpenAI and billed to your OpenAI account; you are asked first.",
                    ("en", "es"),
                    None,
                    language=language,
                )
            )
    for model_id, label, description in cloud:
        rows.append(FileModel(model_id, label, description, ("en", "es"), None, language=language))
    return rows


def default_model(models: Sequence[FileModel]) -> FileModel | None:
    """The most accurate model on this computer: never a cloud service."""
    local = [model for model in models if not model.cloud]
    return min(local, key=lambda model: model.rank) if local else None


def _tiny(weak: bool) -> float:
    return _WEAK_TINY if weak else _CAPABLE_TINY


def estimate_seconds(model: FileModel, audio_seconds: float, *, weak: bool) -> float | None:
    """Seconds *model* should take for *audio_seconds* of recording here, or ``None``."""
    if model.cost_factor is None or audio_seconds <= 0:
        return None
    per_second = _tiny(weak) * model.cost_factor / _TWO_THREADS + _READING
    return audio_seconds * per_second


def spoken_length(seconds: float) -> str:
    """``"12 minutes"``, ``"1 hour 5 minutes"``, ``"40 seconds"`` -- for sentences."""
    seconds = max(0.0, seconds)
    if seconds < 60:
        whole = max(1, round(seconds))
        return f"{whole} second{'s' if whole != 1 else ''}"
    minutes = round(seconds / 60)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes or not hours:
        parts.append(f"{minutes:,} minute{'s' if minutes != 1 else ''}")
    return " ".join(parts)


def estimate_sentence(model: FileModel, audio_seconds: float, *, weak: bool) -> str:
    """What the dialog says about the wait, in one or two sentences."""
    if audio_seconds <= 0:
        return "The recording's length could not be read, so there is no estimate."
    length = f"The recording is {spoken_length(audio_seconds)} long."
    if model.cloud:
        from quill.core.windows_dictation.cloud_file_consent import estimate
        from quill.core.windows_dictation.cloud_files import service_for_model

        found = service_for_model(model.id)
        company = found.name if found is not None else "The service"
        price = estimate(model.id, audio_seconds)
        return (
            f"{length} {company}'s speed depends on your internet connection; it is "
            f"usually much quicker than the recording itself. {price} "
            "Please check the company's current price."
        )
    seconds = estimate_seconds(model, audio_seconds, weak=weak) or 0.0
    wait = "under a minute" if seconds < 60 else f"about {spoken_length(seconds)}"
    return (
        f"{length} With {model.name}, transcribing it should take {wait} on this "
        "computer. You can keep working while it runs."
    )


def describe(engine_id: str) -> str:
    """The display name of a local engine id, for sentences after the fact."""
    for model in _BUILT_IN:
        if model.id == engine_id:
            return model.name
    found = downloadable(engine_id)
    return found.name if found is not None else engine_id
