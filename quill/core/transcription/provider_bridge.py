"""Selection for callers carrying older speech requests.

New jobs prefer the model order in Transcribe a Recording. A selected
legacy local engine keeps working. Vosk is reserved for the chapter pass.
No implicit route may inspect credentials or pick a network engine.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, cast

from quill.core.speech.provider import (
    SpeechCancelledError,
    SpeechError,
    SpeechToTextProvider,
    TranscriptionRequest,
    TranscriptionResult,
)

if TYPE_CHECKING:
    from pathlib import Path

    from quill.core.speech.provider import ProgressCallback
    from quill.core.speech.registry import SpeechProviderRegistry


def _offline(provider: object) -> bool:
    return not getattr(provider, "requires_network", False)


def local_providers(
    registry: SpeechProviderRegistry, provider_id: str | None = None
) -> Iterator[SpeechToTextProvider]:
    """Check the network flag before availability, which may read a credential."""
    for provider in sorted(registry.all(), key=lambda item: item.id != "sherpa"):
        if provider_id and provider.id != provider_id:
            continue
        if provider.id == "vosk" and not provider_id:
            continue
        if not _offline(provider):
            continue
        try:
            if provider.is_available():
                yield provider
        except Exception:  # noqa: BLE001 - keep another offline runtime usable
            continue


def _installed(provider: SpeechToTextProvider, language: str | None) -> list[str]:
    found = [item.id for item in provider.list_installed_models()]
    if provider.id != "sherpa":
        return found
    from quill.core.windows_dictation.file_models import file_models
    from quill.core.windows_dictation.model_catalog import downloadable

    # Restrict by language before ranking. Unknown adapters may supply their own models.
    additional = [m for name in found if (m := downloadable(name)) is not None]
    ranked = file_models(language or "en", installed=additional, built_in=found)
    choices = [item.id for item in sorted(ranked, key=lambda m: m.rank) if item.id in found]
    choices.extend(
        name
        for name in found
        if name not in {"moonshine", "whisper"} and downloadable(name) is None
    )
    return choices


def select_local(
    registry: SpeechProviderRegistry,
    model_id: str | None = None,
    provider_id: str | None = None,
    language: str | None = None,
) -> tuple[SpeechToTextProvider, str]:
    """Find the requested model across providers before using the local default."""
    fallback: tuple[SpeechToTextProvider, str] | None = None
    for provider in local_providers(registry, provider_id):
        models = _installed(provider, language)
        if model_id and model_id in models:
            return provider, model_id
        if models and fallback is None:
            fallback = provider, models[0]
            if not model_id:
                break
    if fallback:
        return fallback
    if provider_id:
        raise SpeechError(
            f"The '{provider_id}' engine has no installed model for this language. "
            "Choose a model in Manage Speech Models and try again."
        )
    raise SpeechError(
        "No offline speech model is installed for this language. "
        "Choose a local model in Speech Models and try again."
    )


def transcribe_provider(
    provider: object,
    request: TranscriptionRequest,
    progress: ProgressCallback | None = None,
) -> TranscriptionResult:
    """One boundary for previously selected local providers. Never retry a different engine."""
    if not _offline(provider):
        raise SpeechError(
            "This command needs an offline model. Use Transcribe a Recording for cloud services."
        )
    adapter = cast(SpeechToTextProvider, provider)
    if progress is None:
        return adapter.transcribe_file(request)
    return adapter.transcribe_file(request, progress)


def offline_file(
    source: Path,
    registry: SpeechProviderRegistry,
    *,
    model_id: str | None = None,
    provider_id: str | None = None,
    language: str | None = None,
    output_timestamps: bool = False,
) -> TranscriptionResult:
    provider, model = select_local(registry, model_id, provider_id, language)
    return transcribe_provider(
        provider,
        TranscriptionRequest(
            source_path=source,
            model_id=model,
            language=language,
            output_timestamps=output_timestamps,
        ),
    )


def chapter_pass(
    source: Path,
    *,
    registry: SpeechProviderRegistry | None = None,
) -> TranscriptionResult:
    """Prefer the small pause-sensitive engine, then a local recording model.

    The chapter engine can use a bundled model that is absent from the list
    of user downloads. A cancelled pass must never trigger a fallback pass.
    """
    from quill.core.speech.service import CHAPTER_PROVIDER_ID, default_registry

    available = registry if registry is not None else default_registry()
    for provider in local_providers(available, CHAPTER_PROVIDER_ID):
        try:
            ids = _installed(provider, None)
            if not ids:
                ids = [m.id for m in provider.list_supported_models()]
            if ids:
                return transcribe_provider(
                    provider, TranscriptionRequest(source, ids[0], output_timestamps=True)
                )
        except SpeechCancelledError:
            raise
        except (SpeechError, OSError):
            break
    return offline_file(source, available, output_timestamps=True)
