"""Non-secret preferences for editor speech file export."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from quill.core.speech.document_speech import CLOUD_ENGINES, SUPPORTED_ENGINES


@dataclass(frozen=True, slots=True)
class ExportPreferences:
    engine: str = "sapi5"
    voice: str = ""
    model: str = ""
    format: str = "wav"
    rate: int = 200
    speed_percent: int = 100
    volume: int = 100
    pitch: int = 50
    sentence_pause: int = 0
    cleanup: bool = True
    pronunciations: bool = True

    @classmethod
    def from_dict(cls, data: Any) -> ExportPreferences:
        if not isinstance(data, dict):
            return cls()

        def number(name: str, default: int, low: int, high: int) -> int:
            value = data.get(name)
            return max(low, min(high, value)) if type(value) is int else default

        def string(name: str, default: str = "") -> str:
            value = data.get(name)
            return value[:512] if isinstance(value, str) else default

        def boolean(name: str) -> bool:
            value = data.get(name)
            return value if isinstance(value, bool) else True

        engine = string("engine", "sapi5")
        if engine not in SUPPORTED_ENGINES + CLOUD_ENGINES:
            engine = "sapi5"
        fmt = string("format", "wav")
        if fmt not in {"wav", "mp3", "m4a", "m4b", "ogg", "opus", "flac"}:
            fmt = "wav"
        return cls(
            engine,
            string("voice"),
            string("model"),
            fmt,
            number("rate", 200, 80, 450),
            number("speed_percent", 100, 50, 200),
            number("volume", 100, 0, 100),
            number("pitch", 50, 0, 100),
            number("sentence_pause", 0, 0, 2000),
            boolean("cleanup"),
            boolean("pronunciations"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def project_dictionary_root(document: Path | None) -> Path | None:
    """A Lite document has no project handle; find its nearest explicit dictionary root."""
    if document is None:
        return None
    from quill.core.recent import safe_to_probe

    if not safe_to_probe(document):
        return None
    for folder in document.absolute().parents:
        if (folder / ".quill" / "pronunciation").is_dir():
            return folder
    return None


def family_speech_settings() -> Any:
    """Read shared QUILL speech defaults without migrating or changing its settings."""
    from quill.core.settings import settings_path
    from quill.core.settings_migration import from_versioned
    from quill.core.storage import read_json

    return from_versioned(read_json(settings_path(), {}))


def defaults_from_family(settings: Any) -> ExportPreferences:
    engine = settings.read_aloud_engine
    voice = getattr(settings, f"read_aloud_{engine}_voice", settings.read_aloud_voice)
    rate = getattr(settings, f"read_aloud_{engine}_rate", settings.read_aloud_rate)
    speed = getattr(settings, f"read_aloud_{engine}_speed", 1.0)
    return ExportPreferences.from_dict({
        "engine": engine,
        "voice": voice,
        "model": settings.read_aloud_elevenlabs_model,
        "rate": rate,
        "speed_percent": round(speed * 100),
        "volume": settings.read_aloud_volume,
        "pitch": settings.read_aloud_pitch,
        "sentence_pause": settings.read_aloud_sentence_pause_ms,
        "cleanup": settings.tts_normalization_enabled,
        "pronunciations": settings.pronunciation_enabled,
    })
