"""Send only the mixed audio file written by Save or Save As for this take."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from quill.core.devices.vr_stream import SendItem
from quill.ui.send_to_vr_stream import send_local


def saved_audio(host: Any) -> Path | None:
    if host._session is not None or host._busy or host._saving_now() or host._take_unsaved:
        return None
    saved = host._saved_as
    if not saved or saved[0] != host._saved_recording():
        return None
    target = Path(saved[1])
    if target not in saved[4] or target.suffix.lower() not in {
        ".wav",
        ".mp3",
        ".flac",
        ".m4a",
        ".ogg",
        ".opus",
    }:
        return None
    return target


def send(host: Any) -> None:
    target = saved_audio(host)
    if target is None:
        host._announce("Finish recording and save a mixed audio file with Save As first.")
        return
    saved = host._saved_as

    def prepare(_folder: Path) -> SendItem:
        date = datetime.fromtimestamp(target.stat().st_mtime)
        return SendItem(target, target.stem, "Recordings", date, category="Recordings")

    def eligible() -> bool:
        return host._saved_as is saved and saved_audio(host) == target

    send_local(host.frame, host._announce, prepare, eligible)
