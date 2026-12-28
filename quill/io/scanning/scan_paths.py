"""Where QUILL Scan keeps its files, installed or portable.

A **portable** copy never writes to this computer's ``%APPDATA%`` or
``%LOCALAPPDATA%`` (Jeff, 2026-12-08, the rule QUILL Lite has kept since
2026-11-28). It is portable when ``QuillScan.exe`` has a ``data`` folder beside
it -- the portable ZIP ships one and the installer does not -- and then
everything Scan writes lives under that folder:

- ``data\\QUILL Scan``: settings (scanner, reading, options, keys, phone) and logs;
- ``data\\scan\\recovery``: the interrupted-session copy;
- ``data\\scan\\ocr-models``: downloaded reading models and the face model
  (``model_store.models_root`` already answers this from the portable root);
- ``data`` itself: what the family's shared code calls QUILL's folder (sound
  and AI choices, keys in the portable DPAPI store, crash diagnostics), exactly
  as a portable QUILL keeps it, so it never reaches ``%APPDATA%\\Quill``. Not
  a ``shared`` subfolder as in QUILL Lite: ``paths.portable_bundle_root``,
  which the secret store and the model downloads ask, answers "portable" only
  when the family folder *is* the bundle's ``data`` folder;
- ``data\\temp``: scratch files (page images, camera and phone arrivals).

Installed, nothing moves: settings and logs in ``%APPDATA%\\QUILL Scan``,
recovery and models under ``%LOCALAPPDATA%\\QuillVille\\Scan``.

``tests/unit/io/test_scan_paths.py`` holds both halves, and
``standalone/quillscan/scripts/build_release.ps1`` puts ``data`` in the ZIP only.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

EXE = "QuillScan.exe"
APP_FOLDER = "QUILL Scan"


def portable_data() -> Path | None:
    """The portable copy's ``data`` folder, or None for an installed or source run."""
    if not getattr(sys, "frozen", False):
        return None
    home = Path(sys.executable).resolve().parent
    if Path(sys.executable).name.lower() != EXE.lower():
        return None
    data = home / "data"
    return data if data.is_dir() else None


def local_config_dir() -> Path:
    """Scan's own folder on *this computer* (``...\\QUILL Scan``): logs, devices, pairing."""
    data = portable_data()
    if data is not None:
        return data / APP_FOLDER
    roaming = os.environ.get("APPDATA", "").strip()
    return (Path(roaming) if roaming else Path.home()) / APP_FOLDER


def config_dir() -> Path:
    """Scan's own settings folder.

    :func:`local_config_dir`, unless the family keeps its data in a folder the
    person chose (to keep two computers in step): then Scan's settings live in
    its ``QUILL Scan`` subfolder and travel with it, while this computer's
    scanner, camera, phone and logs stay in :func:`local_config_dir`
    (:mod:`quill.core.data_location_companions`).
    """
    if portable_data() is None:
        try:
            from quill.core.data_location_companions import SCAN

            chosen = SCAN.current()
        except Exception:  # noqa: BLE001 - an unreadable choice is the usual place
            chosen = None
        if chosen is not None:
            return chosen
    return local_config_dir()


def machine_file(anchor: Path, name: str) -> Path:
    """Where *name* lives when it belongs to this computer (scanner, camera, phone).

    *anchor* is the window's ``settings_path``: in the settings folder,
    :func:`local_config_dir` answers instead; anywhere else (a test's folder)
    the file sits beside the anchor as it always has.
    """
    anchor = Path(anchor)
    try:
        if anchor.parent.resolve() == config_dir().resolve():
            return local_config_dir() / name
    except OSError:
        pass
    return anchor.with_name(name)


def scanner_file(window: object) -> Path:
    """The window's default-scanner file, ``scanner.json``: this computer's, never synced."""
    anchor = Path(window.settings_path)  # type: ignore[attr-defined]
    return machine_file(anchor, anchor.name)


def logs_dir() -> Path:
    return local_config_dir() / "logs"


def recovery_root() -> Path:
    """The interrupted-session folder: the signed-in person's own, or the stick's."""
    data = portable_data()
    if data is not None:
        return data / "scan" / "recovery"
    local = os.environ.get("LOCALAPPDATA", "").strip()
    base = Path(local) if local else Path.home() / ".quillville"
    return base / "QuillVille" / "Scan" / "recovery"


def enter_portable_mode() -> Path | None:
    """Confine a portable copy to its ``data`` folder. Call first thing in main().

    Sets ``QUILL_PORTABLE`` and ``QUILL_APP_ROOT`` (so shared code and anything
    Scan starts agree it is portable), confines the family's "QUILL's data
    folder" to ``data`` (as a portable QUILL keeps it) and the running app's
    to ``data\\QUILL Scan``, and points temporary files at ``data\\temp``.
    Returns the data folder, or None when this copy is installed and nothing
    changes.
    """
    data = portable_data()
    if data is None:
        return None
    os.environ["QUILL_PORTABLE"] = "1"
    os.environ["QUILL_APP_ROOT"] = str(data.parent)
    own = data / APP_FOLDER
    scratch = data / "temp"
    for folder in (own, scratch):
        folder.mkdir(parents=True, exist_ok=True)
    from quill.core.paths import confine_app_data_dir, use_running_app_data_dir

    confine_app_data_dir(lambda: data)
    use_running_app_data_dir(lambda: own)
    os.environ["TEMP"] = os.environ["TMP"] = str(scratch)
    tempfile.tempdir = str(scratch)
    return data
