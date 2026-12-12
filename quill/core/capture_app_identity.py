"""Explicit executable selections in Capture. Never follow an app by name alone."""

from __future__ import annotations

import hashlib
import os
import re
import stat
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.demo_recording import SoundSource

# Keep the same exclusions as windows.quick_capture.selectable_audio. Process
# loopback includes children, and reader speech requires separate consent.
_EXCLUDED = frozenset({
    "jfw.exe",
    "nvda.exe",
    "narrator.exe",
    "fssynth32.exe",
    "fssynth64.exe",
    "quillcapture.exe",
})
_RESELECT = "Capture could not verify this application. Choose its current local .exe file."


def _allowed(path: Path) -> bool:
    return (
        path.is_absolute()
        and not str(path).startswith(("\\", "//"))
        and path.suffix.casefold() == ".exe"
        and path.name.casefold() not in _EXCLUDED
        and path != Path(sys.executable)
    )


def _source_id(path: str, file_id: str) -> str:
    key = f"{os.path.normcase(path)}\0{file_id}"
    return "app-file-" + hashlib.sha256(os.fsencode(key)).hexdigest()[:24]


def is_waiting_app(source: SoundSource) -> bool:
    """Validate request shape without opening files or probing running processes."""
    path = source.process_path
    return bool(
        source.kind == "application"
        and source.enabled
        and source.follow_restarts
        and source.process_id == 0
        and source.process_created is None
        and not source.device
        and not source.exclude_process_id
        and not source.exclude_name
        and isinstance(path, str)
        and "\0" not in path
        and _allowed(Path(path))
        and source.process_name == Path(path).name.casefold()
        and isinstance(source.process_file_id, str)
        and re.fullmatch("[0-9a-f]{64}", source.process_file_id)
        and source.source_id == _source_id(path, source.process_file_id)
    )


def waiting_app(path: str, *, file_id: str = "") -> SoundSource:
    """Pin a chosen local file, or revalidate a preset. Never launch the app."""
    try:
        chosen = Path(path)
        if not _allowed(chosen):
            raise ValueError(_RESELECT)
        resolved = chosen.resolve(strict=True)
        if not _allowed(resolved):
            raise ValueError(_RESELECT)
        info = resolved.stat()
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        raise ValueError(_RESELECT) from exc
    if not stat.S_ISREG(info.st_mode) or not info.st_ino or not info.st_size:
        raise ValueError(_RESELECT)
    # File identity plus revision, not an assertion about the publisher. An
    # update in place or replacement requires an explicit new selection.
    identity = (info.st_dev, info.st_ino, info.st_ctime_ns, info.st_mtime_ns, info.st_size)
    revision = hashlib.sha256(repr(identity).encode("ascii")).hexdigest()
    if file_id != "" and revision != file_id:
        raise ValueError(_RESELECT)
    return SoundSource(
        "application",
        f"{resolved.stem} (when running)",
        _source_id(str(resolved), revision),
        enabled=True,
        process_name=resolved.name.casefold(),
        process_path=str(resolved),
        process_file_id=revision,
        follow_restarts=True,
    )


def verified_instance(process: Any, *, name: str, created: float, avoid: int) -> SoundSource:
    """Recheck the exact process and its tree, including reader speech helpers."""
    import psutil  # type: ignore[import-untyped]

    try:
        if (
            process.pid <= 0
            or process.pid in (os.getpid(), avoid)
            or not created > 0
            or process.create_time() != created
            or process.name().casefold() != name
            or any(parent.name().casefold() in _EXCLUDED for parent in process.parents())
            or any(
                child.pid in (os.getpid(), avoid) or child.name().casefold() in _EXCLUDED
                for child in process.children(recursive=True)
            )
        ):
            raise ValueError(_RESELECT)
        pinned = waiting_app(process.exe())
        if pinned.process_name != name or not process.is_running():
            raise ValueError(_RESELECT)
        return pinned
    except (OSError, psutil.Error) as exc:
        raise ValueError(_RESELECT) from exc


def pin_app(source: SoundSource) -> SoundSource:
    """Convert an approved live selection to a file selection for a saved preset."""
    if is_waiting_app(source):
        pinned = waiting_app(source.process_path, file_id=source.process_file_id)
        if pinned.source_id != source.source_id:
            raise ValueError(_RESELECT)
    else:
        if (
            source.kind != "application"
            or source.process_id <= 0
            or not source.process_created
            or source.process_path
            or source.process_file_id
        ):
            raise ValueError(_RESELECT)
        import psutil  # type: ignore[import-untyped]

        try:
            process = psutil.Process(source.process_id)
        except (OSError, psutil.Error) as exc:
            raise ValueError(_RESELECT) from exc
        pinned = verified_instance(
            process, name=source.process_name.casefold(), created=source.process_created, avoid=0
        )
    return replace(pinned, level_db=source.level_db, track=source.track, pan=source.pan)
