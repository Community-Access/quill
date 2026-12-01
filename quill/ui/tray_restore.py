"""Bring a window back from the system tray: shown, in front, with focus inside.

``Raise`` alone is refused by Windows' focus-stealing prevention once the tray
menu or the taskbar holds the foreground, so a restored window could come back
behind whatever was in front, with nothing announced (2026-12-01, "selecting
the Quill Weather icon in the tray does not show it"). The family's foreground
helper takes the foreground, and focus lands where the app puts it at startup.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from typing import Any


def restore_window(frame: Any, focus: Callable[[], None] | None = None) -> None:
    """Show *frame*, un-minimise it, put it in front, then run *focus* (deferred)."""
    import wx

    frame.Show()
    frame.Iconize(False)
    frame.Raise()
    if sys.platform.startswith("win"):
        try:
            from quill.platform.windows.foreground import force_foreground_window

            force_foreground_window(int(frame.GetHandle()))
        except Exception:  # noqa: BLE001 - a window left behind is not worth a crash
            pass
    if callable(focus):
        wx.CallAfter(focus)
