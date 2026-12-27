"""Where QUILL Lite keeps its state on disk.

Deliberately **not** ``%APPDATA%\\Quill``. QUILL Lite is offered as an
alternative to QUILL, not as a client of it: a Notepad-scale editor that
silently adopted a writing environment's settings, recent files and recovery
store would be making a decision for the user that nobody asked it to make, and
uninstalling it could then cost them something QUILL owns. Two products, two
folders, and a user who wants one to know about the other moves the file
themselves.

Three locations, in the order they are consulted:

1. ``QUILL_LITE_DATA_DIR`` -- an explicit override, honoured everywhere. It is
   what the tests use for isolation and what a support answer can reach for.
2. The portable anchor. A portable bundle ships a ``data`` folder beside the
   executable and the wrapper exports ``QUILL_PORTABLE``/``QUILL_APP_ROOT``
   before any quill import runs; QUILL Lite then lives on the stick, beside a
   portable QUILL rather than inside it.
3. ``%LOCALAPPDATA%\\QuillLite`` -- the default. *Local*, not roaming: a
   recovery copy of an in-progress document and a window size are this
   machine's business, and roaming them costs a domain user login time for
   nothing.

Off Windows (where the rich surface is unavailable but the modules still
import, so the tests run anywhere) this falls back to ``XDG_DATA_HOME`` and
then to ``~/.quilllite``.
"""

from __future__ import annotations

import os
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.lite import APP_ID

__all__ = [
    "PortableDataUnavailableError",
    "data_dir",
    "data_file",
    "inbox_dir",
    "confine_quill_data_if_portable",
    "is_portable",
    "local_dir",
    "quill_shared_dir",
    "instance_marker_path",
    "recovery_dir",
    "settings_path",
]


def _override() -> Path | None:
    """The explicit ``QUILL_LITE_DATA_DIR``, expanded, or ``None``."""
    raw = os.environ.get("QUILL_LITE_DATA_DIR", "").strip()
    if not raw:
        return None
    return Path(raw).expanduser()


def is_portable() -> bool:
    """``True`` for a portable copy: it uses only its own folder and settings.

    Decided 2026-11-28: a portable copy never reads or writes the installed
    app's data (``%APPDATA%\\Quill``, ``%LOCALAPPDATA%\\QuillLite``), so anything
    that would reach for QUILL's folder asks this first.
    """
    return bool(os.environ.get("QUILL_PORTABLE"))


class PortableDataUnavailableError(CodedError, RuntimeError):
    """A portable copy cannot find its own data folder, and will not use the host's."""

    code = "QUILL-LITE-PORTABLE-NO-ROOT"


def _portable_root() -> Path | None:
    """The portable bundle's ``data`` folder, when this is a portable build.

    A portable copy whose anchor cannot be verified (a damaged or half-copied
    folder) used to get ``None`` here and so fell through to
    ``%LOCALAPPDATA%\\QuillLite`` on the host, which is exactly the leak a
    portable copy exists to avoid. It now uses the folder it was started from,
    and stops with a plain error when it cannot even say which that is.
    """
    if not is_portable():
        return None
    try:
        from quill.core.storage_mode import portable_root_dir

        root = portable_root_dir()
    except Exception:  # noqa: BLE001 - handled below, never by using the host
        root = None
    if root is not None:
        return root
    hint = os.environ.get("QUILL_APP_ROOT", "").strip()
    if hint:
        return (Path(hint).expanduser() / "data").resolve()
    raise PortableDataUnavailableError(
        "This portable copy could not find its own data folder, and will not "
        "use this computer's instead. Extract the whole portable folder again "
        "and start QUILL Lite from inside it."
    )


def _base_dir() -> Path:
    """The parent QUILL Lite's own folder is created under."""
    portable = _portable_root()
    if portable is not None:
        return portable
    local = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME")
    if local:
        return Path(local)
    return Path.home()


def _local_root() -> Path:
    override = _override()
    return override if override is not None else _base_dir() / APP_ID


def _root() -> Path:
    """The settings folder: :func:`_local_root`, or inside a chosen Data Folder.

    While the family keeps its data in a folder the person chose (to keep two
    computers in step), QUILL Lite's settings live in its ``QuillLite``
    subfolder and travel with it; an override and a portable copy never follow
    (:mod:`quill.core.data_location_companions`).
    """
    override = _override()
    if override is not None or is_portable():
        return _local_root()
    try:
        from quill.core.data_location_companions import LITE

        chosen = LITE.current()
    except Exception:  # noqa: BLE001 - an unreadable choice is the usual place
        chosen = None
    return chosen if chosen is not None else _local_root()


def data_dir() -> Path:
    """QUILL Lite's data folder, created if it does not exist yet."""
    root = _root()
    root.mkdir(parents=True, exist_ok=True)
    return root


def local_dir() -> Path:
    """QUILL Lite's folder on *this computer*, created if it does not exist yet.

    The same as :func:`data_dir` unless the family's Data Folder is a chosen
    one; then this keeps what must never travel to another computer: recovery
    copies of unsaved work, the running copy's marker, logs, downloaded updates
    and document backups (``data_location_companions.LITE.local``).
    """
    root = _local_root()
    root.mkdir(parents=True, exist_ok=True)
    return root


def data_file(name: str) -> Path:
    """A file in QUILL Lite's data folder, *without* creating the folder.

    For lists that are read far more often than written -- the Read-Only
    Guard's is asked on every open -- so asking about a list that does not
    exist yet leaves no folder behind. The atomic writer creates the folder
    the first time something is written.
    """
    return _root() / name


def quill_shared_dir() -> Path:
    """The folder QUILL Lite uses where it shares a store with QUILL.

    Installed, that is QUILL's own data folder (sound schemes, the sound
    settings, App Sounds): sharing is the point. In a portable copy it is
    ``shared`` inside QUILL Lite's own folder, so the copy never reads or writes
    the installed app's data, whatever ``storage-mode.json`` says (2026-11-28).
    A subfolder, because QUILL's ``settings.json`` and Lite's must not collide.
    """
    if is_portable():
        path = data_dir() / "shared"
        path.mkdir(parents=True, exist_ok=True)
        return path
    from quill.core.paths import app_data_dir

    return app_data_dir()


def confine_quill_data_if_portable() -> bool:
    """Point the shared core at :func:`quill_shared_dir` in a portable copy.

    Called once at startup. Returns ``True`` when it confined anything.
    """
    if not is_portable():
        return False
    from quill.core.paths import confine_app_data_dir

    confine_app_data_dir(quill_shared_dir)
    return True


def settings_path() -> Path:
    """``settings.json`` -- ten fields, and nothing QUILL reads."""
    return data_dir() / "settings.json"


def recovery_dir() -> Path:
    """One folder of recovery slots: a content file and a meta file per window."""
    path = local_dir() / "recovery"
    path.mkdir(parents=True, exist_ok=True)
    return path


def inbox_dir() -> Path:
    """Where a second launch drops the files it wants the first one to open."""
    path = local_dir() / "inbox"
    path.mkdir(parents=True, exist_ok=True)
    return path


def instance_marker_path() -> Path:
    """The running instance's process id, so a handover can raise its window.

    Windows will not let a background process steal focus; the *running* one has
    to allow it, and ``AllowSetForegroundWindow`` needs the pid to allow. Without
    this file a second launch would open the file correctly into a window the
    user then has to go and find.
    """
    return local_dir() / "running.pid"
