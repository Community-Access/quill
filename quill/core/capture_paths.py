"""Resolve QUILL Capture's explicitly marked installed and portable editions."""

from __future__ import annotations

import os
import stat
import sys
import tempfile
from pathlib import Path

EXE_NAME = "QuillCapture.exe"
#: The installed edition's own folder, in ``%APPDATA%``.
APP_FOLDER = "QUILL Capture"
PORTABLE_MARKER = "capture-portable.flag"
_MARKER_BYTES = b"QUILL Capture Portable"
#: This process's data folder, when it is the packaged Capture.
_packaged_data: Path | None = None


def capture_data_dir() -> Path:
    """Where Capture keeps its own settings, asked from any QUILL app. Creates nothing.

    In a portable copy of another app it is a folder inside that copy's own
    ``data``, so a restore there never writes to the host computer.
    """
    if _packaged_data is not None:
        return _packaged_data
    from quill.core.paths import app_data_dir, portable_bundle_root

    roaming = os.environ.get("APPDATA", "").strip()
    if portable_bundle_root() is not None or not roaming:
        return app_data_dir() / APP_FOLDER
    return Path(roaming) / APP_FOLDER


def _private_dir(root: Path, leaf: str) -> Path:
    path = root / leaf
    path.mkdir(exist_ok=True)
    attrs = getattr(path.lstat(), "st_file_attributes", 0)
    # An extracted or moved bundle must not redirect its storage off the drive.
    if path.is_symlink() or attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise OSError(f"Portable storage must be a regular folder: {path}")
    return path


def prepare_packaged_storage() -> Path | None:
    """Run before wx, settings or temporary files. Source runs keep their setup."""
    if not getattr(sys, "frozen", False):
        return None
    executable = Path(sys.executable).resolve()
    if executable.name.casefold() != EXE_NAME.casefold():
        raise OSError(f"Keep the packaged application named {EXE_NAME}.")
    root = executable.parent
    marker = root / PORTABLE_MARKER
    if marker.exists() or marker.is_symlink():
        if marker.is_symlink() or marker.read_bytes().strip() != _MARKER_BYTES:
            raise OSError("The Capture portable marker is invalid. Re-extract the complete ZIP.")
        data = _private_dir(root, "data")
        scratch = _private_dir(data, "temp")
        # Check for extract-but-not-writable (including read-only USB drives)
        # before entering the shell; never fall back to the host's profile.
        with tempfile.TemporaryFile(dir=scratch):
            pass
        os.environ.update({
            "QUILL_PORTABLE": "1",
            "QUILL_APP_ROOT": str(root),
            "APPDATA": str(data),
            "LOCALAPPDATA": str(data),
            "TEMP": str(scratch),
            "TMP": str(scratch),
            "TMPDIR": str(scratch),
        })
        os.environ.pop("QUILL_FAMILY_DIR", None)
        tempfile.tempdir = str(scratch)
    else:
        roaming = os.environ.get("APPDATA", "").strip()
        if not roaming:
            raise OSError("Windows did not provide an AppData folder for QUILL Capture.")
        data = Path(roaming) / APP_FOLDER
        data.mkdir(parents=True, exist_ok=True)
        os.environ.pop("QUILL_PORTABLE", None)
        os.environ["QUILL_APP_ROOT"] = str(root)

    from quill.core.paths import (
        confine_app_data_dir,
        stored_data_dir,
        use_family_data_dir,
        use_running_app_data_dir,
    )

    # A family backup or restore keeps the family's files apart from Capture's:
    # in the family's own folder when installed, beside Capture's on a stick.
    portable = "QUILL_PORTABLE" in os.environ
    use_family_data_dir((lambda: data / "Quill") if portable else stored_data_dir)
    global _packaged_data
    _packaged_data = data
    confine_app_data_dir(lambda: data)
    use_running_app_data_dir(lambda: data)
    return data
