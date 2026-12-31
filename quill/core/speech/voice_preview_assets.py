"""Local, prerecorded voice samples, shared by editor voice browsers."""

from __future__ import annotations

import os
from pathlib import Path

from quill.core.paths import app_data_dir


def catalog_roots() -> list[Path]:
    roots: list[Path] = []
    if app_root := os.environ.get("QUILL_APP_ROOT", "").strip():
        root = Path(app_root)
        roots.extend((
            root / "quill" / "data" / "voice-previews",
            root / "tools" / "speech" / "previews",
        ))
    roots.extend((
        Path(__file__).resolve().parents[2] / "data" / "voice-previews",
        app_data_dir() / "speech" / "previews",
    ))
    return list(dict.fromkeys(roots))


def sapi5_voice_short_name(voice_id: str) -> str:
    last = voice_id.replace("/", "\\").rsplit("\\", 1)[-1]
    for part in last.upper().split("_"):
        if part not in {"", "TTS", "MS"} and part.isalpha():
            return part.lower()
    return last.lower()


def sample_path(engine: str, voice_id: str, roots: list[Path] | None = None) -> Path | None:
    """Look up the exact catalog ID; never let an ID escape the catalog directory."""
    engine, voice_id = engine.strip().lower(), voice_id.strip()
    if engine == "sapi5":
        voice_id = sapi5_voice_short_name(voice_id)
    for part in (engine, voice_id):
        if not part or part in {".", ".."} or any(c in part for c in "/\\:"):
            return None
    for root in catalog_roots() if roots is None else roots:
        provider = root / engine
        for ext in (".wav", ".mp3"):
            candidate = provider / (voice_id + ext)
            if candidate.is_file() and candidate.resolve().is_relative_to(provider.resolve()):
                return candidate
    return None
