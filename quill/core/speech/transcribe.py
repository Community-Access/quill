"""Compatibility entry for local watch folders, clips and engine self-tests."""

from __future__ import annotations

from pathlib import Path

from quill.core.transcription.provider_bridge import local_providers, select_local
from quill.core.transcription.service import offline_file

from .provider import SpeechError, TranscriptionResult
from .registry import SpeechProviderRegistry


def _default_registry() -> SpeechProviderRegistry:
    # Imported lazily so this module stays import-cheap and the heavy engines
    # load only when a transcription is actually requested.
    from .service import default_registry

    return default_registry()


def has_installed_offline_model(registry: SpeechProviderRegistry | None = None) -> bool:
    """Return True when some available offline provider has a model on disk.

    Cheap enough to call from a validate()/preview() path: it lists installed
    models but never loads an engine or transcribes. Network providers are
    excluded so a cloud Quillin never satisfies the offline path.
    """
    reg = registry if registry is not None else _default_registry()
    try:
        select_local(reg)
    except SpeechError:
        return False
    return True


def provider_has_installed_model(
    provider_id: str, registry: SpeechProviderRegistry | None = None
) -> bool:
    """True when the specific offline provider ``provider_id`` has a model on disk.

    Used by the guided self-test to gate on the *selected* engine rather than any
    engine (:func:`has_installed_offline_model`), so testing Faster Whisper while
    only whisper.cpp has a model correctly reports "no model yet" for the choice.
    """
    reg = registry if registry is not None else _default_registry()
    return any(provider.list_installed_models() for provider in local_providers(reg, provider_id))


def transcribe_audio_file(
    source_path: Path,
    *,
    model_id: str | None = None,
    language: str | None = None,
    registry: SpeechProviderRegistry | None = None,
    provider_id: str | None = None,
    output_timestamps: bool = False,
) -> TranscriptionResult:
    """Transcribe ``source_path`` with the best available offline provider.

    ``provider_id`` pins the engine (used by the guided self-test to prove the
    selected engine); ``model_id`` is preferred when installed; otherwise the
    first installed model is used. ``output_timestamps`` asks for timed segments
    (captions need them). Raises :class:`SpeechError` (or a subclass)
    when no matching offline provider with an installed model is available, or
    when the provider itself fails.
    """
    return offline_file(
        Path(source_path),
        registry if registry is not None else _default_registry(),
        model_id=model_id,
        provider_id=provider_id,
        language=language,
        output_timestamps=output_timestamps,
    )
