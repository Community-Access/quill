"""Cloud services for Transcribe a Recording: which are set up, testing one, running one.

Phases 5 and 6 of the transcription plan (sections 5 and 5a, appendix D): three
companies, each with the person's own key, joining the one file-transcription
path every engine already shares (stack A, :mod:`.file_transcribe`).

* **Google Gemini** -- ``gemini-transcribe-1``, on the Gemini key Choose Your AI
  already keeps (:mod:`quill.core.speech.gemini_transcribe`). Speakers, when
  asked for, in pieces of 14 minutes or less.
* **OpenAI** -- ``gpt-transcribe``, on the key Use My Own AI Key keeps; it is
  read live from OpenAI's list as before and sent a minute at a time
  (:func:`.file_transcribe.openai_engine`). It finds no speakers.
* **Microsoft Azure** -- MAI-Transcribe-2 and Fast Transcription, on the
  person's own Speech resource
  (:mod:`quill.core.speech.azure_fast_transcribe`). Both always name speakers.

**Where things are kept.** Every key is in the one credential store (Windows
Credential Manager, or the portable copy's DPAPI file): the Gemini and OpenAI
keys under Choose Your AI's own targets, so a key saved in one place works in
the other; the Azure key under its own target through
:mod:`.cloud.credentials`. Nothing secret is written to settings or to a log,
and every key loaded is handed to :func:`quill.stability.redaction.remember_secret`.
The only file is ``cloud-transcription.json`` beside the speech providers'
protected files: the Azure resource's region or address, which is not a
secret, and which services the person removed from transcription.

**A service is offered** when its key is saved and the person has not removed
it here. Removing Gemini or OpenAI keeps its key for Choose Your AI and only
stops offering it for recordings; removing Azure forgets its key and address.

**Safe Mode refuses** every verb here with one sentence, before a key is read
or a byte is sent. Every failure is one plain sentence (GATE-EC).

wx-free and strict-typed. The key store and the clock are module attributes so
tests replace them and never touch the real Credential Manager or the network.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.windows_dictation.cloud_files_catalog import (
    AZURE,
    AZURE_FAST_MODEL,
    AZURE_MAI_MODEL,
    CLOUD_PREFIXES,
    GEMINI,
    GEMINI_MODEL,
    OPENAI,
    SERVICES,
    WHOLE_FILE_PREFIXES,
    CloudService,
)

__all__ = [
    "AZURE",
    "AZURE_FAST_MODEL",
    "AZURE_MAI_MODEL",
    "CLOUD_PREFIXES",
    "GEMINI",
    "GEMINI_MODEL",
    "OPENAI",
    "SAFE_MODE_SENTENCE",
    "SERVICES",
    "CloudFileError",
    "CloudService",
    "KeyStore",
    "consent_for",
    "cost_clause",
    "engine_name",
    "is_cloud_model",
    "is_whole_file",
    "last_engine",
    "offered_models",
    "openai_switched_off",
    "record_engine",
    "remove_service",
    "safe_mode_on",
    "save_service",
    "service",
    "service_for_model",
    "service_state",
    "state_sentence",
    "store",
    "transcription_clause",
]

SAFE_MODE_SENTENCE = (
    "Safe Mode is on, and Safe Mode never sends anything to the internet. "
    "Cloud transcription is off until QUILL starts normally."
)

#: Per hour of audio, in US dollars, at list price (plan sections 5 and 5a).
_USD_PER_HOUR: dict[str, float] = {
    GEMINI_MODEL: 0.20,
    AZURE_MAI_MODEL: 0.54,
    AZURE_FAST_MODEL: 0.36,
    "openai:gpt-transcribe": 0.27,
}


class CloudFileError(CodedError):
    """A cloud service could not be set up, tested or used. The message is a sentence."""

    code = "QUILL-DICTATION-CLOUD-FILE"


_BY_ID: dict[str, CloudService] = {service.id: service for service in SERVICES}


def service(service_id: str) -> CloudService:
    """The service named *service_id* (raises KeyError for an unknown one)."""
    return _BY_ID[service_id]


# -- The key store ---------------------------------------------------------------


def _ai_key(provider: str) -> str:
    from quill.core.assistant_ai import load_provider_api_key

    return str(load_provider_api_key(provider) or "")


def _save_ai_key(provider: str, key: str) -> str:
    from quill.core.ai.provider_key_save import provider_api_key_save_problem

    return provider_api_key_save_problem(provider, key)


def _azure_target() -> str:
    from quill.core.windows_dictation.cloud.credentials import secret_target

    return secret_target("files-azure", "key")


def _load_azure_key() -> str:
    from quill.core.windows_dictation.cloud.credentials import backend

    return str(backend.load(_azure_target()) or "")


def _save_azure_key(key: str) -> str:
    from quill.core.windows_dictation.cloud.credentials import backend

    try:
        backend.save(_azure_target(), key)
    except Exception:  # noqa: BLE001 - said as a sentence, never with the key
        return "this computer's secure key store could not be used"
    return ""


def _delete_azure_key() -> None:
    from quill.core.windows_dictation.cloud.credentials import backend

    try:
        backend.delete(_azure_target())
    except Exception:  # noqa: BLE001 - nothing saved is the same as forgotten
        pass


def _folder() -> Path:
    from quill.core.windows_dictation.cloud.credentials import backend

    return backend.folder()


@dataclass(slots=True)
class KeyStore:
    """Where keys and the small settings file live. Swapped for fakes in tests."""

    ai_key: Callable[[str], str] = _ai_key
    save_ai_key: Callable[[str, str], str] = _save_ai_key
    azure_key: Callable[[], str] = _load_azure_key
    save_azure_key: Callable[[str], str] = _save_azure_key
    delete_azure_key: Callable[[], None] = _delete_azure_key
    folder: Callable[[], Path] = _folder


store = KeyStore()


def _remember(secret: str) -> None:
    if not secret:
        return
    from quill.stability.redaction import remember_secret

    remember_secret(secret)


def _config_path() -> Path:
    return store.folder() / "cloud-transcription.json"


def _read_config() -> dict[str, Any]:
    try:
        data = json.loads(_config_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_config(data: dict[str, Any]) -> None:
    from quill.core.storage import write_json_atomic

    path = _config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, data)


def _switched_off() -> set[str]:
    off = _read_config().get("off", [])
    return {str(item) for item in off} if isinstance(off, list) else set()


def openai_switched_off() -> bool:
    """Whether the person removed OpenAI from transcription (its key stays)."""
    return OPENAI in _switched_off()


def _azure_location() -> str:
    return str(_read_config().get("azure_location", "") or "").strip()


def safe_mode_on() -> bool:
    """Whether Safe Mode is on, which refuses every cloud service."""
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        return True
    try:
        from quill.core.assistant_ai import _safe_mode_active

        return bool(_safe_mode_active())
    except Exception:  # noqa: BLE001 - the environment answer stands
        return False


def _key_for(service_id: str) -> str:
    if service_id == AZURE:
        key = store.azure_key()
    else:
        key = store.ai_key(service_id)
    _remember(key)
    return key


@dataclass(frozen=True, slots=True)
class ServiceState:
    """What Set Up Cloud Transcription says about one service."""

    has_key: bool
    switched_off: bool
    location: str = ""

    @property
    def offered(self) -> bool:
        return self.has_key and not self.switched_off


def service_state(service_id: str) -> ServiceState:
    """Whether *service_id* has a key, was removed here, and (Azure) where it is."""
    has_key = bool(_key_for(service_id))
    location = _azure_location() if service_id == AZURE else ""
    if service_id == AZURE:
        has_key = has_key and bool(location)
    return ServiceState(has_key, service_id in _switched_off(), location)


def state_sentence(service_id: str, state: ServiceState) -> str:
    """One sentence for the window: is it set up, and what to do next."""
    found = service(service_id)
    if state.offered:
        where = f", using {state.location}" if state.location else ""
        return f"{found.name} is set up for transcription{where}."
    if state.has_key and state.switched_off:
        return (
            f"{found.name} has a saved key but is not offered for recordings. Save turns "
            "it back on."
        )
    return f"{found.name} is not set up. Paste a key and choose Save."


# -- Saving and removing ---------------------------------------------------------


def _check_location(location: str) -> str:
    """The Azure region or address, tidied; raises a sentence when it is wrong."""
    import re

    text = location.strip().rstrip("/")
    if re.fullmatch(r"[a-z0-9]+", text.lower()):
        return text.lower()
    if re.fullmatch(
        r"https://[a-z0-9-]+\.(?:cognitiveservices\.azure\.com|api\.cognitive\.microsoft\.com)",
        text.lower(),
    ):
        return text.lower()
    raise CloudFileError(
        "Type the region of your Speech resource, such as eastus, or its endpoint address, "
        "such as https://my-speech.cognitiveservices.azure.com. Nothing was saved."
    )


def _endpoint(location: str) -> str:
    if location.startswith("https://"):
        return location
    return f"https://{location}.api.cognitive.microsoft.com"


def save_service(service_id: str, key: str, location: str = "") -> str:
    """Keep *key* (and Azure's *location*); turn the service on. Returns the sentence.

    An empty *key* keeps the key already saved, as every key box in QUILL does.
    Raises :class:`CloudFileError` with a sentence when nothing could be saved.
    """
    if safe_mode_on():
        raise CloudFileError(SAFE_MODE_SENTENCE)
    found = service(service_id)
    secret = key.strip()
    if "\n" in secret or "\r" in secret or " " in secret:
        raise CloudFileError("A key is one line with no spaces. Nothing was saved.")
    config = _read_config()
    if found.needs_location:
        config["azure_location"] = _check_location(location or _azure_location())
    if secret:
        _remember(secret)
        problem = (
            store.save_azure_key(secret)
            if service_id == AZURE
            else store.save_ai_key(service_id, secret)
        )
        if problem:
            raise CloudFileError(f"Your key was not saved: {problem}.")
    elif not _key_for(service_id):
        raise CloudFileError(f"Paste your {found.name} key first. Nothing was saved.")
    off = [item for item in config.get("off", []) if item != service_id]
    config["off"] = off
    _write_config(config)
    shared = ""
    if service_id == GEMINI:
        shared = " Choose Your AI uses the same key."
    elif service_id == OPENAI:
        shared = " Use My Own AI Key uses the same key."
    return (
        f"{found.name} is set up for transcription. Its key is kept in Windows "
        f"Credential Manager.{shared}"
    )


def remove_service(service_id: str) -> str:
    """Stop offering *service_id* for recordings. Returns the sentence.

    Azure's key and address are forgotten. Gemini's and OpenAI's keys belong to
    Choose Your AI too, so they stay saved; the service is only switched off
    here, until Save turns it back on.
    """
    found = service(service_id)
    config = _read_config()
    if service_id == AZURE:
        store.delete_azure_key()
        config.pop("azure_location", None)
        off = [item for item in config.get("off", []) if item != AZURE]
        config["off"] = off
        _write_config(config)
        return f"{found.name} is removed. Its key and region are forgotten."
    off = [item for item in config.get("off", []) if item != service_id] + [service_id]
    config["off"] = off
    _write_config(config)
    where = "Choose Your AI" if service_id == GEMINI else "Use My Own AI Key"
    return (
        f"{found.name} is removed from transcription. Its key stays saved for {where}; "
        "forget it there if you no longer want it."
    )


# -- The Speech model rows -------------------------------------------------------


def offered_models() -> list[tuple[str, str, str]]:
    """``(model id, label, description)`` for each cloud engine set up here.

    OpenAI's rows are not here: they come from OpenAI's live list, as before.
    Safe Mode offers none.
    """
    if safe_mode_on():
        return []
    rows: list[tuple[str, str, str]] = []
    for found in SERVICES:
        if not found.engines or not service_state(found.id).offered:
            continue
        for model_id, label in found.engines:
            rows.append((
                model_id,
                f"{label} (your own key; sends the recording to {found.company})",
                f"{found.speakers} {found.limits} {found.price} The recording is sent "
                f"to {found.company}; you are asked first.",
            ))
    return rows


def is_cloud_model(model_id: str) -> bool:
    """Whether *model_id* sends the recording away."""
    return model_id.startswith(CLOUD_PREFIXES)


def is_whole_file(model_id: str) -> bool:
    """Whether *model_id* takes the whole recording in one go (Gemini and Azure)."""
    return model_id.startswith(WHOLE_FILE_PREFIXES)


def service_for_model(model_id: str) -> CloudService | None:
    """The company a cloud model id belongs to, or None for a local engine."""
    if model_id.startswith("openai:"):
        return _BY_ID[OPENAI]
    if model_id.startswith("gemini:"):
        return _BY_ID[GEMINI]
    if model_id.startswith(("azure_mai:", "azure_fast:")):
        return _BY_ID[AZURE]
    return None


def engine_name(model_id: str) -> str:
    """``Google Gemini, gemini-transcribe-1`` -- company and model, for sentences."""
    if model_id.startswith("openai:"):
        return f"OpenAI, {model_id.split(':', 1)[1]}"
    if model_id == GEMINI_MODEL:
        return "Google Gemini, gemini-transcribe-1"
    if model_id.startswith("azure_mai:"):
        return "Microsoft Azure, MAI-Transcribe-2"
    if model_id.startswith("azure_fast:"):
        return "Microsoft Azure, Fast Transcription"
    from quill.core.windows_dictation.file_models import describe

    return describe(model_id)


def cost_clause(model_id: str, audio_seconds: float) -> str:
    """``about 52 cents with Microsoft Azure`` for a recording, or "" when unknown."""
    rate = _USD_PER_HOUR.get(model_id)
    found = service_for_model(model_id)
    if rate is None or found is None or audio_seconds <= 0:
        return ""
    cents = int(round(audio_seconds / 3600.0 * rate * 100))
    if cents < 1:
        money = "less than 1 cent"
    elif cents < 100:
        money = f"about {cents} cent" + ("" if cents == 1 else "s")
    else:
        money = f"about ${cents / 100:.2f}"
    return f"{money} with {found.name} at list price"


def consent_for(model_id: str) -> tuple[str, str]:
    """``(title, text)`` asked before a recording goes to *model_id*'s company."""
    found = service_for_model(model_id)
    if found is None:
        return "", ""
    if found.id == OPENAI:
        from quill.core.windows_dictation.file_models import FILE_CONSENT_TEXT

        return "Send this recording to OpenAI?", FILE_CONSENT_TEXT
    return (
        f"Send this recording to {found.company}?",
        f"{found.privacy}\n\n{found.price}\n\nOnly send recordings you have the right to "
        "share, and the agreement of the people who speak in them. The models on this "
        f"computer never send anything anywhere.\n\nSend this recording to {found.company}?",
    )


# -- Which AI Am I Using ----------------------------------------------------------

_LAST: dict[str, str] = {}


def record_engine(model_id: str) -> None:
    """Remember the engine the last recording used, for Which AI Am I Using."""
    _LAST["model"] = model_id


def last_engine() -> str:
    return _LAST.get("model", "")


def transcription_clause() -> str:
    """The sentence Which AI Am I Using adds about transcription."""
    model_id = last_engine()
    if not model_id:
        return "No recording has been transcribed yet this session."
    found = service_for_model(model_id)
    if found is None:
        return f"The last recording was transcribed with {engine_name(model_id)}, on this computer."
    return (
        f"The last recording was transcribed with {engine_name(model_id)}, in "
        f"{found.company}'s cloud."
    )
