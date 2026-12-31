"""Start the in-app update window before the app closes (owner, 2026-12-29).

:func:`quill.core.self_update.begin_self_update` writes the helper that runs
the update, then calls :func:`start_update_window`, which starts
``quill.apps.quillville_update_window`` as a program of its own: the app is
about to exit, and the window has to outlive it. Why the window watches the
helper rather than replacing it is in :mod:`quill.core.updater.update_watch`.

Started like the helper is, outside the launcher's job: breakaway first, then
the WMI service, which is outside every job (the 2026-09-30 story in
``self_update.write_and_launch_helper``). And only for an installed copy whose
interpreter is the shared runtime: a portable copy's ``pythonw.exe`` lives in
the very folder the update renames, and a window running from it would hold
the folder open and stop the swap.

Never raises: no window is a quieter update, never a failed one. wx-free and
strict-typed.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

from quill.core.updater.update_watch import cancel_path

__all__ = ["UpdateFiles", "WINDOW_MODULE", "for_update", "start_update_window", "update_files"]

#: The window's entry point (``python -m``).
WINDOW_MODULE = "quill.apps.quillville_update_window"

#: CREATE_BREAKAWAY_FROM_JOB; ``subprocess`` does not export it.
_BREAKAWAY = 0x01000000


@dataclass(frozen=True, slots=True)
class UpdateFiles:
    """The three files one update writes for its window."""

    #: The helper's one-word-a-line account (``apply_script.status_line``).
    status: Path
    #: The setup's own report (``installer/progress-report.isi``).
    progress: Path
    #: The setup's log, read when the progress file cannot say which part is installing.
    setup_log: Path | None = None
    #: False when the person asked for each setup's full window (``install_preferences``).
    quiet: bool = True

    @property
    def cancel(self) -> Path:
        return cancel_path(self.progress)


def update_files(updates_dir: Path, *, setup_log: Path | None, quiet: bool) -> UpdateFiles:
    """A fresh set of names in *updates_dir*, with anything an earlier update left removed."""
    for stale in (*updates_dir.glob("update-*.status"), *updates_dir.glob("update-*.progress*")):
        with contextlib.suppress(OSError):
            stale.unlink()
    token = uuid.uuid4().hex[:8]
    return UpdateFiles(
        status=updates_dir / f"update-{token}.status",
        progress=updates_dir / f"update-{token}.progress",
        setup_log=setup_log,
        quiet=quiet,
    )


def for_update(updates_dir: Path, setup_log: Path) -> UpdateFiles:
    """The files for an installed copy's update, quiet unless the family asked otherwise."""
    from quill.core.install_preferences import show_setup_window

    return update_files(updates_dir, setup_log=setup_log, quiet=not show_setup_window())


def window_command(
    exe_path: Path,
    files: UpdateFiles,
    *,
    name: str,
    version: str,
    health_checked: bool,
) -> list[str]:
    """The argv that starts the window under *exe_path* (pure)."""
    argv = [
        str(exe_path),
        "-m",
        WINDOW_MODULE,
        "--status",
        str(files.status),
        "--progress",
        str(files.progress),
        "--name",
        name,
        "--version",
        version,
    ]
    if files.setup_log is not None:
        argv += ["--log", str(files.setup_log)]
    if not files.quiet:
        argv.append("--wizard")
    if not health_checked:
        argv.append("--no-health")
    return argv


def start_update_window(exe_path: Path, files: UpdateFiles, *, app_key: str, version: str) -> bool:
    """Start the window for *app_key*'s update to *version*; True when it was started.

    Never raises. Only under the shared runtime (or a plain interpreter): QUILL's
    own frozen ``quill.exe`` cannot be started as another module.
    """
    from quill.core.app_command import GENERIC_INTERPRETERS
    from quill.core.updater.profiles import PROFILES

    if os.name != "nt" or exe_path.stem.lower() not in GENERIC_INTERPRETERS:
        return False
    profile = PROFILES.get(app_key)
    argv = window_command(
        exe_path,
        files,
        name=profile.display_name if profile is not None else "The app",
        version=version,
        # The helper waits for the new version to say it started only for an
        # app with a profile (self_update._begin_self_update's health check).
        health_checked=profile is not None and bool(version),
    )
    _allow_foreground()  # the app is in front now; let its window take over
    return _launch(argv, files.status.parent)


def _launch(argv: list[str], cwd: Path) -> bool:
    """Start *argv* outside the launcher's job. The test session replaces this."""
    try:
        from quill.core.dll_directory import no_inherited_dll_directory

        with no_inherited_dll_directory():
            subprocess.Popen(  # noqa: S603 - our own interpreter and module
                argv, creationflags=_BREAKAWAY, close_fds=True, cwd=str(cwd)
            )
        return True
    except OSError:
        pass
    return _start_through_wmi(argv, cwd)


def _allow_foreground() -> None:
    """AllowSetForegroundWindow(ASFW_ANY): the window may come to the front."""
    with contextlib.suppress(Exception):
        import ctypes

        ctypes.windll.user32.AllowSetForegroundWindow(-1)  # type: ignore[attr-defined]


def _start_through_wmi(argv: list[str], cwd: Path) -> bool:
    """``Win32_Process.Create``, shown normally: outside every job this app is in."""
    line = subprocess.list2cmdline(argv).replace("'", "''")
    folder = str(cwd).replace("'", "''")
    script = (
        "$s = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly "
        "-Property @{ShowWindow=[uint16]1}; "
        "$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create "
        f"-Arguments @{{CommandLine='{line}'; CurrentDirectory='{folder}'; "
        "ProcessStartupInformation=$s}; exit [int]$r.ReturnValue"
    )
    try:
        done = subprocess.run(  # noqa: S603 - fixed PowerShell, our own argv
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0
