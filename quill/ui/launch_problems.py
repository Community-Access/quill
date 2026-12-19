"""Say which files named on the command line were not opened (#3155).

``quill FILE``, ``--goto FILE:LINE`` and ``--diff LEFT RIGHT`` used to drop a
missing file silently (``--diff``/``--goto``) or warn only on standard error,
which a GUI launch never shows. ``__main__`` now passes each missing file on as
a ``LaunchRequest`` whose action is ``"missing"``; once the window is up, this
says, through the editor's own announcement path (speech and braille), which
files could not be opened and why, each request on its own.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def missing_launch_message(requests: list[Any] | None) -> str:
    """One sentence naming every missing file, or ``""`` when all were found."""
    names = [
        Path(str(request.path)).name or str(request.path)
        for request in requests or []
        if request is not None and getattr(request, "action", "") == "missing"
    ]
    if not names:
        return ""
    if len(names) == 1:
        return f"Could not open {names[0]}: the file was not found."
    return f"Could not open {len(names)} files, which were not found: {', '.join(names)}."


def announce_launch_problems(frame: Any, requests: list[Any] | None) -> None:
    """Announce the missing files once the main loop is running."""
    message = missing_launch_message(requests)
    if not message:
        return
    import wx

    wx.CallAfter(frame._announce, message, force=True)
