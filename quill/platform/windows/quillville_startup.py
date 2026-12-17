"""Launch QuillVille when Windows starts (per-user Run key).

Mirrors the other apps' startup modules (:mod:`.transcribe_startup` is the
template), with its own Run-key value name so it never collides with QUILL's
or a sibling app's autostart entry. The command always appends ``--tray``:
QuillVille starts in the notification area to check for updates in the
background (``quillville-hub.md`` section 8), and its window is one click on
the tray icon away. Off unless chosen. Per-user (``HKEY_CURRENT_USER``), no
elevation, cleanly removable; a portable copy never writes one. The
``winreg`` import is guarded so the module stays importable -- and
unit-testable -- off Windows.
"""

from __future__ import annotations

import sys

try:  # pragma: no cover - Windows-only module
    import winreg
except ImportError:  # pragma: no cover - non-Windows fallback
    winreg = None  # type: ignore[assignment]

_RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
_VALUE_NAME = "QuillVille"

#: The native launcher an installed copy starts from, and the app's module;
#: on the shared runtime ``sys.executable`` alone is not the app (2026-09-27).
LAUNCHER_NAME = "QuillVille.exe"
MODULE = "quill.apps.quillville"


def running_portable() -> bool:
    """A portable copy must not leave a login entry on the computer it visits."""
    from quill.core.paths import portable_bundle_root

    return portable_bundle_root() is not None


def launch_command() -> str:
    """The command written to the Run key: this app's own launcher, quoted, with ``--tray``."""
    from quill.core.app_command import app_command

    return app_command(MODULE, LAUNCHER_NAME, args=("--tray",))


def is_windows() -> bool:
    return winreg is not None and sys.platform.startswith("win")


def is_available() -> bool:
    """Whether Start QuillVille with Windows can be offered at all."""
    return is_windows() and not running_portable()


def is_launch_at_startup_enabled() -> bool:
    """True if QuillVille currently has its per-user Run-key entry."""
    if not is_available():
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY_PATH) as key:
            value, _kind = winreg.QueryValueEx(key, _VALUE_NAME)
    except OSError:
        return False
    return bool(value)


def heal_launch_at_startup(*, frozen: bool | None = None) -> bool:
    """Rewrite an existing, stale Run-key entry to :func:`launch_command`.

    Never creates one, never from a portable copy, never raises. See
    :mod:`quill.platform.windows.launch_heal`.
    """
    from quill.platform.windows import launch_heal

    if not is_available() or not launch_heal.heal_allowed(frozen=frozen):
        return False
    return launch_heal.heal_run_value(winreg, _VALUE_NAME, launch_command())


def set_launch_at_startup(enabled: bool) -> bool:
    """Add or remove QuillVille's per-user Run-key entry; True when it is now as asked.

    A no-op (False) off Windows or from a portable copy; never raises -- a
    locked-down registry (corporate policy) must not crash the app.
    """
    if not is_available():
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
