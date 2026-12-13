"""Read and atomically persist Radio's recording schedule."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.radio.recording_schedule import RecordingScheduleEntry

_FILE_NAME = "radio_recording_schedule.json"


def _store_path(data_dir: Path) -> Path:
    return data_dir / _FILE_NAME


def load_schedule(data_dir: Path) -> list[RecordingScheduleEntry]:
    """Read the saved schedule (an absent or broken file reads as empty)."""
    from quill.core.radio.recording_schedule import RecordingScheduleEntry

    path = _store_path(data_dir)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(raw, list):
        return []
    entries: list[RecordingScheduleEntry] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        entry = RecordingScheduleEntry.from_dict(item)
        if entry is not None:
            entries.append(entry)
    return entries


def save_schedule(data_dir: Path, entries: list[RecordingScheduleEntry]) -> None:
    """Persist the schedule atomically."""
    from quill.core.storage import write_json_atomic

    write_json_atomic(_store_path(data_dir), [e.to_dict() for e in entries])
