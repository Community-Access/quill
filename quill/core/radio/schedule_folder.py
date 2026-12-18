"""Where one scheduled recording is saved (quill-radio #21).

A schedule may name its own folder -- the Saturday jazz show in one place, the
news in another -- instead of the recordings folder from Recording Settings.
Empty means that default, so every schedule saved before this existed keeps
recording exactly where it did.

wx-free, strict-typed.
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import replace
from pathlib import Path, PureWindowsPath

from quill.core.radio.recording import RecordingError, RecordingSettings

_FULL_PATH = "Type the full path of the folder, starting with a drive letter, or choose Browse."


def expanded_folder(folder: str) -> str:
    """Resolve a saved or newly entered path consistently, without probing the disk."""
    try:
        return os.path.expanduser(os.path.expandvars(folder.strip()))
    except (OSError, RuntimeError, ValueError):
        return ""


def settings_for_folder(settings: RecordingSettings, folder: str) -> RecordingSettings:
    """*settings* with *folder* as the destination, or unchanged when it is empty."""
    folder = folder.strip()
    if not folder:
        return settings
    expanded = expanded_folder(folder)
    # A scheduled variable can disappear between validation and recording.
    # Do not fall back to the application's current directory.
    if not Path(expanded).is_absolute() and not PureWindowsPath(expanded).is_absolute():
        raise RecordingError(_FULL_PATH)
    return replace(settings, destination_root=expanded)


def folder_problem(folder: str) -> str | None:
    """Why a recording could not be saved in *folder*, or ``None`` if it can.

    Empty is fine (it means the default folder). Otherwise the folder must be a
    full path; it is created if missing, and a file is written and removed to
    prove it is writable -- a permission check alone misses a read-only share
    or a full drive. The message is a plain sentence for the status line.
    """
    folder = folder.strip()
    if not folder:
        return None
    path = Path(expanded_folder(folder))
    if not path.is_absolute():
        return _FULL_PATH
    if path.exists() and not path.is_dir():
        return f"{path} is a file, not a folder. Choose a folder to save recordings in."
    try:
        path.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=path):
            pass
    except OSError:
        return (
            f"Recordings cannot be saved in {path}. It cannot be written to; "
            "choose another folder, or leave it empty to use the default."
        )
    return None
