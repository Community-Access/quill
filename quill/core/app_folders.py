"""The folders a running app was installed or unpacked into.

Documents, icons and anything else an installer or a portable zip puts beside
the program live in *the app's* folder -- beside ``QuillRadio.exe`` -- which,
since the shared runtime (2026-08-17), is no longer the folder of the running
Python:

* **Installed:** ``sys.executable`` is ``QuillVilleRuntime.exe`` in
  ``%LOCALAPPDATA%\\QuillVille\\Runtime\\<version>``, which holds no documents.
* **Portable:** ``sys.executable`` is the bundle's ``pythonw.exe``, and the
  build is not "frozen" at all, so a lookup gated on ``sys.frozen`` never ran.

Both found no documents, so Help > User Guide did nothing in either edition of
Quill Radio 3.0 (reported 2026-09-28). The native launcher exports its own
folder as ``QUILL_LAUNCHER_DIR`` before it starts the app; that is the answer,
and the running Python's folder is the fallback (a portable bundle keeps both
in one place, and a frozen single-app build is its own program).

**An inherited folder is checked, not trusted** (:func:`own_launcher_dir`,
2026-12-27). An app that starts a sibling as ``<runtime> -m <module>`` hands it
its own environment, and every build shipped before Quill Radio 4.0.1 -- QuillVille
1.1, QUILL Cast 2.0, Quill Weather 3.2.3 among them -- passes its
``QUILL_LAUNCHER_DIR`` along. Quill Radio opened from Cast then looked in Cast's
folder for its changelog and its version file, and said "What's New was not
found in this build". So the folder counts only when this app's own launcher
(``QuillRadio.exe``) is in it; otherwise the app's installed folder, then its
portable folder, is used instead, and the variable is corrected for everything
else in the process that reads it.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Mapping, MutableMapping
from functools import lru_cache
from pathlib import Path

__all__ = ["app_folders", "own_launcher_dir"]


def _main_module() -> str:
    """The module this process was started as (``quill.apps.radio``), or ""."""
    spec = getattr(sys.modules.get("__main__"), "__spec__", None)
    name = str(getattr(spec, "name", "") or "")
    return name[: -len(".__main__")] if name.endswith(".__main__") else name


@lru_cache(maxsize=16)
def _installed_launcher_dir(module: str) -> Path | None:
    """The folder *module*'s installer put its launcher in, or None (cached)."""
    from quill.core.runtime_apps import app_for_module, installed_launcher

    app = app_for_module(module)
    if app is None:
        return None
    try:
        found = installed_launcher(app)
    except Exception:  # noqa: BLE001 - an unreadable registry is "not installed"
        return None
    return found.parent if found is not None else None


def _frozen_own_exe(executable: str | None) -> Path | None:
    """This frozen app's own exe (``QuillScan.exe``), or None.

    None for a runtime app and for QUILL, whose folders are checked another way
    or not at all.
    """
    from quill.core.runtime_apps import frozen_app_key

    if frozen_app_key(executable) == "quill":
        return None
    return Path(sys.executable if executable is None else executable).resolve()


def _has(folder: Path, name: str) -> bool:
    try:
        return (folder / name).is_file()
    except OSError:
        return False


def own_launcher_dir(
    *,
    env: Mapping[str, str] | None = None,
    module: str | None = None,
    executable: str | None = None,
    installed: Callable[[str], Path | None] | None = None,
) -> Path | None:
    """The folder of *this* app's own launcher, or None (see the module docstring).

    ``QUILL_LAUNCHER_DIR`` when this app's launcher is in it, or when the app
    is not one the shared runtime knows (nothing to check it against). An
    inherited folder that holds some other app's launcher is passed over for
    this app's portable folder (its launcher beside the running interpreter, or
    one folder up), then its installed folder (:func:`installed_launcher`).

    Read from ``os.environ`` (*env* left out), a corrected answer is written back,
    or the variable removed, so every other reader in the process -- the version
    lookup, the speech engines, a relaunch -- and any sibling this app starts
    sees this app's folder rather than the one it inherited.
    """
    environ = os.environ if env is None else env
    raw = (environ.get("QUILL_LAUNCHER_DIR") or "").strip()
    from quill.core.runtime_apps import app_for_module

    name = _main_module() if module is None else module
    app = app_for_module(name) if name else None
    if app is None:
        own_exe = _frozen_own_exe(executable)
        if own_exe is not None and raw and not _has(Path(raw), own_exe.name):
            # A frozen single-app build (QUILL Scan) is its own program, so its
            # folder is its exe's folder. Without this check, Scan started with
            # Weather's folder inherited opened Weather's What's New page.
            if env is None:
                _correct(os.environ, own_exe.parent)
            return own_exe.parent
        return Path(raw) if raw else None
    if raw and _has(Path(raw), app.launcher_exe):
        return Path(raw)
    if not raw:
        # The app's own launcher always exports the variable, so without one
        # this is a dev run or a bare runtime start: nothing to correct.
        return None
    found: Path | None = None
    exe = sys.executable if executable is None else executable
    if exe:
        here = Path(exe).resolve().parent
        found = next((d for d in (here, here.parent) if _has(d, app.launcher_exe)), None)
    if found is None:
        found = (installed or _installed_launcher_dir)(app.module)
    if env is None:
        _correct(os.environ, found)
    return found


def _correct(environ: MutableMapping[str, str], folder: Path | None) -> None:
    if folder is None:
        environ.pop("QUILL_LAUNCHER_DIR", None)
    else:
        environ["QUILL_LAUNCHER_DIR"] = str(folder)


def app_folders(
    *, env: Mapping[str, str] | None = None, executable: str | None = None
) -> list[Path]:
    """Where the app's own files may be, most specific first, without repeats."""
    exe = sys.executable if executable is None else executable
    folders: list[Path] = []
    launcher = own_launcher_dir(env=env, executable=exe)
    if launcher is not None:
        folders.append(launcher)
    if exe:
        folders.append(Path(exe).resolve().parent)
    unique: list[Path] = []
    for folder in folders:
        if folder not in unique:
            unique.append(folder)
    return unique
