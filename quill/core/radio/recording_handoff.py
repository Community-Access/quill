"""One saved Radio file, resolved again by QUILL Transcribe before its dialog opens.

The command line and Transcribe's existing IPC queue carry only a bare file
name and a change detector. Neither can supply a directory, program, model,
provider or instruction to start a job. The stamp detects stale selections;
the approved folders and local-file checks, not the stamp, constrain lookup.
"""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Iterable, Sequence
from datetime import datetime
from pathlib import Path

from quill.core.ipc import OpenRequest
from quill.core.radio.recording_commands import RECORDING_FILE_SUFFIXES
from quill.core.radio.recordings_index import (
    STATUS_RECORDED,
    RecordingEntry,
    recording_folders,
)
from quill.core.safe_paths import is_reparse_point, is_unsafe_relative

FLAG = "--radio-recording"
_ACTION = "radio-recording-v1:"
_SAFE = "radio-recording-safe-v1:"


def local_path(path: Path) -> bool:
    """Rule out network locations and redirection before opening the target."""
    from quill.core.podcasts.watched_folders import is_network_path

    if not path.is_absolute() or is_network_path(str(path)) or ".." in path.parts:
        return False
    if any(is_unsafe_relative(part) for part in path.parts[1:]):
        return False
    # Check parents top down. Do not follow a junction even to inspect a child.
    return not any(is_reparse_point(parent) for parent in reversed(path.parents)) and not (
        is_reparse_point(path)
    )


def _name_ok(name: str) -> bool:
    return (
        len(name) <= 255
        and "/" not in name
        and "\\" not in name
        and not is_unsafe_relative(name)
        and Path(name).suffix.lower() in RECORDING_FILE_SUFFIXES
        and not Path(name).stem.endswith(".trimming")
    )


def _stamp(path: Path, entry: RecordingEntry | None = None) -> str:
    if not _name_ok(path.name) or not local_path(path):
        return ""
    try:
        if not path.is_file():
            return ""
        stat = path.stat()
        if not stat.st_size or (
            entry is not None
            and (
                entry.id != str(path.resolve())
                or entry.size_bytes != stat.st_size
                or entry.modified != datetime.fromtimestamp(stat.st_mtime)
            )
        ):
            return ""
        identity = (
            os.path.normcase(str(path)),
            stat.st_dev,
            stat.st_ino,
            stat.st_size,
            stat.st_mtime_ns,
        )
        return hashlib.sha256(repr(identity).encode("utf-8")).hexdigest()
    except (OSError, ValueError, OverflowError, RuntimeError):
        return ""


def arguments(entry: RecordingEntry, *, safe: bool) -> tuple[str, ...]:
    """Only a still-current, completed file can leave the manager."""
    if entry.status != STATUS_RECORDED or entry.path is None:
        return ()
    stamp = _stamp(entry.path, entry)
    if not stamp:
        return ()
    return (FLAG, stamp, entry.path.name) + (("--safe-mode",) if safe else ())


def from_arguments(args: Sequence[str], *, safe: bool) -> OpenRequest | None:
    """Recognize this one typed handoff without broadening normal file opening."""
    if len(args) == 4 and args[-1] == "--safe-mode":
        safe = True
        args = args[:-1]
    if len(args) != 3 or args[0] != FLAG:
        return None
    _, stamp, name = args
    if not re.fullmatch("[a-f0-9]{64}", stamp) or not _name_ok(name):
        return None
    return OpenRequest(Path(name), action=(_SAFE if safe else _ACTION) + stamp)


def _folders() -> Iterable[Path]:
    """Read the same Radio destination, temporary and per-schedule folders as the list."""
    from quill.core import paths
    from quill.core.app_launcher import portable_sibling_dirname
    from quill.core.radio.recording import load_recording_settings
    from quill.core.radio.schedule_storage import load_schedule

    portable = paths.portable_bundle_root()
    if portable is not None:
        # The sibling's own data and default Recordings folder, never the PC profile.
        root = portable.parent / (portable_sibling_dirname("radio") or "QuillRadio")
        folder = root / "data"
        if not local_path(folder) or not (root / "QuillRadio.exe").is_file():
            return
        default = root / "Recordings"
    else:
        folder = paths.app_data_dir()
        default = None
    if not local_path(folder):
        return
    settings = load_recording_settings(folder)
    for where, _detail in recording_folders(settings, load_schedule(folder), default=default):
        yield where


def resolve(request: OpenRequest) -> Path | None:
    """Reopen just that name in configured folders. Never enumerate recordings."""
    name = str(request.path)
    if not _name_ok(name) or request.line is not None or request.column is not None:
        return None
    prefix = _SAFE if safe_request(request) else _ACTION
    stamp = request.action.removeprefix(prefix)
    if not request.action.startswith(prefix) or not re.fullmatch("[a-f0-9]{64}", stamp):
        return None
    try:
        for folder in _folders():
            candidate = folder / name
            if _stamp(candidate) == stamp:
                return candidate
    except (OSError, ValueError, OverflowError, RecursionError):
        return None
    return None


def safe_request(request: OpenRequest) -> bool:
    """An already running Transcribe must also respect a Safe Mode sender."""
    return request.action.startswith(_SAFE)
