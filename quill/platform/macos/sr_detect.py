"""Detect an active macOS screen reader (VoiceOver).

Mirrors the public surface of ``quill.platform.windows.sr_detect`` so call
sites can dispatch by platform without special-casing the return type.
"""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ScreenReaderDetection:
    detected: bool
    name: str
    source: str


# VoiceOver runs as "VoiceOver" with a helper "VoiceOverAgent".
_VOICEOVER_PROCESSES = ("VoiceOver", "VoiceOverAgent")


def detect_screen_reader(process_snapshot: str | None = None) -> ScreenReaderDetection:
    snapshot = process_snapshot if process_snapshot is not None else _process_snapshot()
    lowered = snapshot.lower()
    for process_name in _VOICEOVER_PROCESSES:
        if process_name.lower() in lowered:
            return ScreenReaderDetection(detected=True, name="VoiceOver", source=process_name)
    return ScreenReaderDetection(detected=False, name="none", source="")


def _process_snapshot() -> str:
    try:
        completed = subprocess.run(
            ["ps", "-axco", "command"],
            check=False,
            capture_output=True,
            text=True,
            errors="replace",
        )
    except OSError:
        return ""
    return completed.stdout


_SR_CACHE_TTL = 30.0
_active_cache: bool | None = None
_active_cache_timestamp: float = 0.0


def cached_screen_reader_active() -> bool:
    """Cached check for VoiceOver (the announce path asks on every message)."""
    global _active_cache, _active_cache_timestamp
    now = time.monotonic()
    if _active_cache is None or (now - _active_cache_timestamp) > _SR_CACHE_TTL:
        try:
            _active_cache = bool(detect_screen_reader().detected)
        except Exception:  # noqa: BLE001
            _active_cache = False
        _active_cache_timestamp = now
    return _active_cache
