"""Say something before any window exists: a native message box.

Startup paths that run before ``wx.App`` (and so before the announcement
service) -- a data move still running, a second launch whose hand-off was not
taken -- tell the user through the Windows message box, which every screen
reader speaks and brailles. Elsewhere the sentence goes to stderr. A message
never blocks an exit on failure.
"""

from __future__ import annotations

import sys


def tell_user(message: str, title: str = "QUILL") -> None:
    """Show *message* in a native, foreground message box (stderr off Windows)."""
    if sys.platform != "win32":
        print(message, file=sys.stderr)
        return
    try:
        import ctypes

        user32 = getattr(ctypes, "windll").user32  # noqa: B009 - Windows only
        # MB_ICONINFORMATION | MB_SETFOREGROUND | MB_TOPMOST: launched from a
        # shortcut, the box must not open behind whatever had focus.
        user32.MessageBoxW(0, message, title, 0x40 | 0x10000 | 0x40000)
    except Exception:  # noqa: BLE001 - a message never blocks the exit
        print(message, file=sys.stderr)
