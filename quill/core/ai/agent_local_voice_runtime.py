"""Installed local-only agent voice discovery and exact engine runtime configuration."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from quill.core import read_aloud
from quill.core.ai.agent_local_playback import local_audio_stack_available
from quill.core.ai.agent_voice_reply import LocalVoice
from quill.core.transcription_settings import EditorDictationSettings


def installed_system_voices() -> Mapping[str, Sequence[read_aloud.VoiceOption]]:
    result: dict[str, Sequence[read_aloud.VoiceOption]] = {}
    if read_aloud.sapi5_available():
        result["sapi5"] = read_aloud.list_voices()
    if read_aloud.macos_say_available():
        result["macos"] = read_aloud.list_macos_voices()
    return result


def installed_agent_voices(
    settings: EditorDictationSettings,
    *,
    require_playback: bool = True,
) -> Mapping[str, Sequence[read_aloud.VoiceOption]]:
    """Discover only actual usable local installations. No package/model fetch."""
    wav = not require_playback or local_audio_stack_available()
    result: dict[str, Sequence[read_aloud.VoiceOption]] = {}

    def add(engine: str, rows: Callable[[], Sequence[read_aloud.VoiceOption]]) -> None:
        try:
            values = [row for row in rows() if row.installed and row.id]
            if values:
                result[engine] = values
        except Exception:  # noqa: BLE001 - one optional engine must not hide another
            pass

    if wav:
        for engine, check, listing in (
            ("sapi5", read_aloud.sapi5_available, read_aloud.list_voices),
            ("macos", read_aloud.macos_say_available, read_aloud.list_macos_voices),
            ("kokoro", read_aloud.kokoro_engine_ready, read_aloud.list_kokoro_voices),
        ):
            try:
                if check():
                    add(engine, listing)
            except Exception:  # noqa: BLE001 - optional local engine unavailable
                pass
        add("phonon", read_aloud.list_phonon_voices)
        add("piper", lambda: _piper_voices(settings))
        add(
            "dectalk",
            lambda: (
                read_aloud.list_dectalk_voices()
                if read_aloud.discover_dectalk_executable(
                    str(getattr(settings, "read_aloud_dectalk_executable", ""))
                )
                is not None
                else []
            ),
        )
    add(
        "espeak",
        lambda: (
            read_aloud.list_espeak_voices()
            if read_aloud.discover_espeak_executable(
                str(getattr(settings, "read_aloud_espeak_executable", ""))
            )
            is not None
            else []
        ),
    )
    return result


def _piper_voices(settings: EditorDictationSettings) -> list[read_aloud.VoiceOption]:
    if (
        read_aloud.discover_piper_executable(
            str(getattr(settings, "read_aloud_piper_executable", ""))
        )
        is None
    ):
        return []
    raw = str(getattr(settings, "read_aloud_piper_model_dir", "") or "")
    directory = Path(raw).expanduser() if raw else read_aloud.default_piper_model_dir()
    return [
        read_aloud.VoiceOption(str(path), row.name, accent=row.accent, description=row.description)
        for row in read_aloud.list_piper_catalog_voices(directory)
        if row.installed
        and (path := read_aloud.resolve_piper_model_path(row.id, directory)).is_file()
        and Path(str(path) + ".json").is_file()
    ]


def playback_arguments(voice: LocalVoice, settings: EditorDictationSettings) -> dict[str, Any]:
    engine, identifier = voice.engine, voice.voice_id
    args: dict[str, Any] = {
        "engine_name": engine,
        "rate": getattr(settings, "read_aloud_rate", 200),
        "volume": getattr(settings, "read_aloud_volume", 100) / 100,
        "sentence_pause_ms": getattr(settings, "read_aloud_sentence_pause_ms", 0),
    }
    if engine == "sapi5":
        return args
    if engine == "macos":
        args.update(
            macos_voice=identifier, macos_rate=getattr(settings, "read_aloud_macos_rate", 175)
        )
    elif engine == "phonon":
        args.update(
            phonon_voice=identifier, phonon_speed=getattr(settings, "read_aloud_phonon_speed", 1.0)
        )
    elif engine == "kokoro":
        args.update(
            kokoro_voice=identifier, kokoro_speed=getattr(settings, "read_aloud_kokoro_speed", 1.0)
        )
    elif engine == "piper":
        args.update(
            piper_model=identifier,
            piper_executable=getattr(settings, "read_aloud_piper_executable", ""),
        )
    elif engine == "espeak":
        args.update(
            espeak_voice=identifier,
            espeak_executable=getattr(settings, "read_aloud_espeak_executable", ""),
            espeak_rate=getattr(settings, "read_aloud_espeak_rate", 175),
        )
    elif engine == "dectalk":
        args.update(
            dectalk_voice=identifier,
            dectalk_executable=getattr(settings, "read_aloud_dectalk_executable", ""),
            dectalk_rate=getattr(settings, "read_aloud_dectalk_rate", 180),
        )
    else:
        raise ValueError("Not an installed local agent voice engine.")
    return args


def local_voice_renderer(
    voice: LocalVoice, settings: EditorDictationSettings
) -> Callable[..., None]:
    """Snapshot a local voice and its synthesis settings for an explicit WAV export."""
    engine, identifier = voice.engine, voice.voice_id
    options = playback_arguments(voice, settings)

    def render(text: str, path: Path, *, voice: str) -> None:
        if voice != identifier:
            raise ValueError("The selected agent voice changed.")
        if engine == "sapi5":
            read_aloud.synthesize_to_file_with_sapi5(
                text, path, voice=identifier, rate=options["rate"], volume=options["volume"]
            )
        elif engine == "macos":
            read_aloud.synthesize_with_macos(
                text, path, voice=identifier, rate=options["macos_rate"]
            )
        elif engine == "phonon":
            from quill.core.speech.phonon_tts import synthesize_with_phonon

            synthesize_with_phonon(text, path, voice=identifier, speed=options["phonon_speed"])
        elif engine == "kokoro":
            directory = read_aloud.default_kokoro_model_dir()
            if not read_aloud.kokoro_engine_ready(directory):
                raise read_aloud.ReadAloudUnavailableError("Installed local Kokoro is unavailable.")
            read_aloud._synthesize_with_kokoro_onnx(
                text, path, directory, voice=identifier, speed=options["kokoro_speed"]
            )
        elif engine == "piper":
            executable = read_aloud.discover_piper_executable(options["piper_executable"])
            model = Path(identifier)
            if (
                executable is None
                or not model.is_file()
                or not Path(str(model) + ".json").is_file()
            ):
                raise read_aloud.ReadAloudUnavailableError(
                    "Installed local Piper voice is unavailable."
                )
            read_aloud.synthesize_with_piper(
                text, path, executable_path=executable, model_path=model
            )
        elif engine == "espeak":
            executable = read_aloud.discover_espeak_executable(options["espeak_executable"])
            if executable is None:
                raise read_aloud.ReadAloudUnavailableError("Installed local eSpeak is unavailable.")
            read_aloud.synthesize_with_espeak(
                text,
                path,
                executable_path=executable,
                voice=identifier,
                rate=options["espeak_rate"],
            )
        elif engine == "dectalk":
            executable = read_aloud.discover_dectalk_executable(options["dectalk_executable"])
            if executable is None:
                raise read_aloud.ReadAloudUnavailableError(
                    "Installed local DECtalk is unavailable."
                )
            read_aloud.synthesize_to_file_with_dectalk(
                text,
                path,
                executable_path=executable,
                voice=identifier,
                rate=options["dectalk_rate"],
            )
        else:
            raise ValueError("Not a local agent voice.")

    return render
