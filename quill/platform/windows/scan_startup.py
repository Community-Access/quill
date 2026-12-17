"""Start QUILL Scan quietly at sign-in, in the notification area (qs.md Part 6, item 10).

The same shape as every family app's startup module: a per-user Run-key value of
its own (``QuillScan``), no elevation, cleanly removable, and nothing written by
a portable copy. The command appends ``--tray`` so Scan comes up hidden, where
the Scan key (when one is chosen) can reach it from any program. The ``winreg``
import is guarded so the module stays importable off Windows.
"""

from __future__ import annotations

import sys

try:  # pragma: no cover - Windows-only module
    import winreg
except ImportError:  # pragma: no cover - non-Windows fallback
    winreg = None  # type: ignore[assignment]

_RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
_VALUE_NAME = "QuillScan"

LAUNCHER_NAME = "QuillScan.exe"
MODULE = "quill.apps.scan"
TRAY_ARGUMENT = "--tray"


def is_windows() -> bool:
    return winreg is not None and sys.platform.startswith("win")


def running_portable() -> bool:
    """A portable copy must not leave a sign-in entry on a computer it visits."""
    from quill.core.paths import portable_bundle_root

    return portable_bundle_root() is not None


def launch_command() -> str:
    from quill.core.app_command import app_command

    return app_command(MODULE, LAUNCHER_NAME, args=(TRAY_ARGUMENT,))


def is_launch_at_startup_enabled() -> bool:
    if not is_windows() or running_portable():
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY_PATH) as key:
            value, _kind = winreg.QueryValueEx(key, _VALUE_NAME)
    except OSError:
        return False
    return bool(value)


def set_launch_at_startup(enabled: bool) -> bool:
    """Add or remove the entry. False when it could not be changed; never raises."""
    if not is_windows() or running_portable():
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(key, _VALUE_NAME, 0, winreg.REG_SZ, launch_command())
            else:
                try:
                    winreg.DeleteValue(key, _VALUE_NAME)
                except FileNotFoundError:
                    pass
    except OSError:
        return False
    return True


__all__ = [
    "TRAY_ARGUMENT",
    "is_launch_at_startup_enabled",
    "launch_command",
    "set_launch_at_startup",
]
