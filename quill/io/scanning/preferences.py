"""The preferred WIA/PageScan device and source, stored only on this computer."""

import json
from collections.abc import Sequence
from pathlib import Path

from quill.core.atomic_io import atomic_output
from quill.io.scanning import Flatbed


def read_default(path: Path) -> tuple[str, str] | None:
    try:
        values = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(values, list) and len(values) == 2 and all(isinstance(v, str) for v in values):
        return values[0], values[1]
    return None


def save_default(path: Path, device: str, source: str) -> None:
    with atomic_output(path) as temp:
        temp.write_text(json.dumps([device, source]), encoding="utf-8")


def find_source(devices: Sequence[Flatbed], preferred: tuple[str, str] | None) -> int:
    return next((i for i, device in enumerate(devices) if device[1:] == preferred), -1)
