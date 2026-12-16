"""The small, read-only view of playback given to Player command workers."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

FACTS = "ext.com.quill.playerfacts.facts"


def short_text(value: object, limit: int = 128) -> str:
    """Bound single-line speech and keep addresses and paths out of the reply channel."""
    if not isinstance(value, str) or not value.isprintable() or len(value) > limit:
        return ""
    if (
        any(mark in value.lower() for mark in ("://", chr(92), "file:", "www."))
        or value.startswith("/")
        or ("?" in value and "=" in value)
    ):
        return ""
    return value.strip()


def _first(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        value = value[0] if value else None
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="ignore")
    return short_text(value)


def track_details(path: str, title: str) -> dict[str, Any]:
    """Use a worker thread for local metadata. Never fetch a stream or its tags."""
    fallback = short_text(title)
    result: dict[str, Any] = {"title": fallback}
    if not path or "://" in path or path.startswith(("//", "\\\\")):
        return result
    try:
        import mutagen

        media = mutagen.File(path, easy=True)
        tags = getattr(media, "tags", None) or {}
        rate = getattr(getattr(media, "info", None), "bitrate", 0) or 0
        if 0 < rate <= 100_000_000:
            result["kbps"] = round(rate / 1000)
        for key in ("artist", "title", "album", "genre", "date", "tracknumber"):
            if text := _first(tags.get(key)):
                result[key] = text
        gain = _first(tags.get("replaygain_track_gain"))
        if not gain and Path(path).suffix.lower() in {".m4a", ".mp4", ".m4b", ".mp3"}:
            # EasyMP4 can omit free-form fields. Read only the ReplayGain value.
            raw_tags = getattr(mutagen.File(path), "tags", None) or {}
            for label, value in raw_tags.items():
                if label.lower() in {
                    "----:com.apple.itunes:replaygain_track_gain",
                    "txxx:replaygain_track_gain",
                }:
                    gain = _first(getattr(value, "text", value))
                    break
        if re.fullmatch(r"[+-]?[0-9]{1,2}(\.[0-9]{1,4})?( dB)?", gain, re.I):
            result["track_gain_db"] = gain.split()[0]
    except Exception:  # noqa: BLE001 - unsupported or incomplete tags leave available details intact
        pass
    return result


def player_action(raw: str) -> tuple[str, int] | None:
    """No arbitrary command ids, URLs, paths, code, relative seeks or batch requests."""
    if len(raw) > 256:
        return None
    try:
        obj = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(obj, dict):
        return None
    action = obj.get("action")
    if action in ("play", "pause") and len(obj) == 1:
        return action, 0
    if action in ("seek", "queue"):
        field = "position_ms" if action == "seek" else "row"
        if len(obj) == 2 and type(obj.get(field)) is int and obj[field] >= 0:
            return action, obj[field]
    return None
