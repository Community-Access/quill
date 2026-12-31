"""Voice choices for Lite speech export, delegated to QUILL's existing engines."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from quill.core.speech.document_speech import SynthesisSpec

ENGINES = (
    (
        ("macos", "macOS system voices (offline)")
        if sys.platform == "darwin"
        else ("sapi5", "Windows SAPI 5 (offline)")
    ),
    ("kokoro", "Kokoro (offline)"),
    ("phonon", "Phonon (offline)"),
    ("piper", "Piper (offline)"),
    ("espeak", "eSpeak NG (offline)"),
    ("dectalk", "DECtalk (offline, separately licensed)"),
    ("gemini", "Google Gemini (online, metered)"),
    ("elevenlabs", "ElevenLabs (online, metered)"),
)


def account_key(engine: str) -> str:
    """The same provider-specific stores as full QUILL, never a different AI's key."""
    if engine == "gemini":
        from quill.core.assistant_ai import load_provider_api_key

        return load_provider_api_key("gemini") or ""
    if engine == "elevenlabs":
        from quill.platform.windows.credential_manager import load_generic_credential

        stored = load_generic_credential("ElevenLabs API key")
        return stored.secret if stored else ""
    return ""


def save_account_key(engine: str, key: str) -> None:
    if engine == "gemini":
        from quill.core.assistant_ai import save_provider_api_key

        if not save_provider_api_key("gemini", key):
            raise OSError("The Gemini key could not be saved securely.")
    elif engine == "elevenlabs":
        from quill.platform.windows.credential_manager import save_generic_credential

        save_generic_credential("ElevenLabs API key", key)
    else:
        raise ValueError("This voice does not use a cloud account.")


def voice_options(engine: str, *, api_key: str = "") -> list[Any]:
    from quill.core.ai import cloud_tts
    from quill.core.read_aloud import VoiceOption
    from quill.ui.voice_browser_settings import engine_voices

    if engine in cloud_tts.PROVIDERS and not (engine == "elevenlabs" and api_key):
        return [VoiceOption(id=vid, name=name) for vid, name in cloud_tts.voices_for(engine)]
    return engine_voices(engine, elevenlabs_api_key=api_key)


def make_spec(
    engine: str,
    voice: str,
    *,
    rate: int,
    speed: float,
    model: str = "",
    key: str = "",
    custom_path: Path | None = None,
    volume: float = 1.0,
    pitch: int | None = None,
    sentence_pause_ms: int = 0,
) -> SynthesisSpec:
    from quill.core import read_aloud

    if engine == "piper":
        piper = custom_path or read_aloud.resolve_piper_model_path(voice)
        return SynthesisSpec(
            engine, voice, rate=rate, piper_model=piper, sentence_pause_ms=sentence_pause_ms
        )
    if engine == "dectalk" and custom_path is not None:
        dll = read_aloud.discover_dectalk_executable(str(custom_path))
        if dll is None or dll != custom_path.resolve():
            raise ValueError("Choose a valid DECtalk.dll from your licensed installation.")
        return SynthesisSpec(
            engine, voice, rate=rate, executable=dll, sentence_pause_ms=sentence_pause_ms
        )
    return SynthesisSpec(
        engine,
        voice,
        rate=rate,
        speed=speed,
        model=model,
        api_key=key,
        volume=volume,
        pitch=pitch,
        sentence_pause_ms=sentence_pause_ms,
    )


def component_ready(engine: str, voice: str, custom_path: Path | None = None) -> bool:
    from quill.core import read_aloud

    if engine == "macos":
        return read_aloud.macos_say_available()
    if engine == "kokoro":
        return read_aloud.kokoro_engine_ready()
    if engine == "phonon":
        from quill.core.speech import phonon_tts

        return phonon_tts.phonon_engine_ready() and any(
            v.id == voice and v.installed for v in voice_options(engine)
        )
    if engine == "espeak":
        return read_aloud.discover_espeak_executable() is not None
    if engine == "piper":
        return (
            read_aloud.discover_piper_executable() is not None
            and (custom_path or read_aloud.resolve_piper_model_path(voice)).is_file()
        )
    if engine == "dectalk":
        return read_aloud.discover_dectalk_executable(str(custom_path or "")) is not None
    if engine == "elevenlabs":
        from quill.core.ai.elevenlabs_tts import available

        return available()
    return True


def install_voice_component(
    engine: str, voice: str, cancel: Any, report: Any, *, custom_path: Path | None = None
) -> None:
    """Approved downloads use the same pinned pack/voice installation services."""
    from quill.core import read_aloud
    from quill.core.release_assets import DownloadCancelled

    def progress(fraction: float, _message: str) -> None:
        if cancel.is_set():
            raise DownloadCancelled("Download stopped.")
        report(int(fraction * 100), 100)

    if engine == "kokoro":
        from quill.core.release_assets import fetch_component
        from quill.core.speech.engine_install import install_kokoro_onnx, is_kokoro_onnx_available

        path = read_aloud.default_kokoro_model_dir()
        if not read_aloud.kokoro_onnx_ready(path):
            fetch_component("kokoro", path, progress=progress, should_cancel=cancel.is_set)
        if not is_kokoro_onnx_available():
            install_kokoro_onnx(progress=progress)
    elif engine == "phonon":
        from quill.core.speech import phonon_language_packs as packs
        from quill.core.speech import phonon_tts

        if not phonon_tts.phonon_engine_ready():
            packs.download_pack(
                progress=lambda done, _name, _index: report(done, packs.PACK_BYTES),
                cancelled=cancel.is_set,
            )
        if voice.startswith("phonon-extra:"):
            from quill.core.speech.phonon_extra_voices import download

            download(voice, should_cancel=cancel.is_set)
    elif engine == "piper":
        from quill.core.speech.piper_install import download_piper_voice, install_piper

        if read_aloud.discover_piper_executable() is None:
            install_piper(progress)
        if custom_path is None and not read_aloud.resolve_piper_model_path(voice).is_file():
            download_piper_voice(
                voice,
                read_aloud.default_piper_model_dir(),
                progress=progress,
                should_cancel=cancel.is_set,
            )
    elif engine == "espeak":
        from quill.core.speech.espeak_install import install_espeak

        install_espeak(progress)
    elif engine == "ffmpeg":
        from quill.core.speech.ffmpeg_install import install_ffmpeg

        install_ffmpeg(progress)
    else:
        raise ValueError("No QUILL download is available for this voice.")
    if cancel.is_set():
        raise DownloadCancelled("Download stopped.")
