"""Files other family apps send to QUILL Studio (Capture's Edit in Studio).

``quill-studio --open <file>`` opens that recording in the Chapter Workbench,
or, for a still picture, in the Screenshot Inspector (Quill Converter's
Inspect Compared Frames in Studio, issue #4154, hands a frame pair as two
``--open`` values; the second waits until the first Inspector closes). When
Studio is already running, the new launch posts the file through
:mod:`quill.core.app_handoff` and exits; this mixin polls for it once a second
and opens it when no dialog is open, so a file never lands on top of a window
somebody is using.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import wx

from quill.core import app_handoff
from quill.stability.wx_dispatch import guard_timer_callback
from quill.ui import modal_stack
from quill.ui.surface_lifetime import stop_timer_on_destroy

__all__ = ["HANDOFF_POLL_MS", "PICTURE_SUFFIXES", "StudioHandoffMixin"]

HANDOFF_POLL_MS = 1000

#: What the Inspector opens rather than the Chapter Workbench (``open_capture_image``).
PICTURE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"})


class StudioHandoffMixin:
    """Open files handed to Studio, at launch and while it runs."""

    _handoff_opening = False

    def _start_handoff(self, first: Path | None = None) -> None:
        frame: Any = self.frame  # type: ignore[attr-defined]
        self._handoff_timer = wx.Timer(frame)
        poll = guard_timer_callback(
            self._poll_handoff, name="Opening a recording", report=getattr(self, "_announce", None)
        )
        frame.Bind(wx.EVT_TIMER, poll, self._handoff_timer)
        stop_timer_on_destroy(frame, self._handoff_timer)
        self._handoff_timer.Start(HANDOFF_POLL_MS)
        if first is not None:
            wx.CallAfter(self._open_handed_file, first)

    def _stop_handoff(self) -> None:
        timer = getattr(self, "_handoff_timer", None)
        if timer is not None:
            timer.Stop()

    def _poll_handoff(self, _event: object = None) -> None:
        if self._handoff_opening or modal_stack.stack_of(self).top() is not None:
            return  # it waits on disk until nothing is open
        for path in app_handoff.take("studio"):
            self._open_handed_file(path)

    def _open_handed_file(self, path: Path) -> None:
        frame: Any = self.frame  # type: ignore[attr-defined]
        if frame.IsIconized():
            frame.Iconize(False)
        frame.Raise()
        self._handoff_opening = True
        try:
            if Path(path).suffix.lower() in PICTURE_SUFFIXES:
                self.inspect_picture_path(Path(path), "Opened picture")  # type: ignore[attr-defined]
            else:
                self.open_book(Path(path))  # type: ignore[attr-defined]
        finally:
            self._handoff_opening = False


def route_launch(argv: list[str], another_running: bool) -> tuple[Path | None, bool]:
    """The file this launch was asked to open, and whether it was handed on.

    With a file and a Studio already running, the file is posted to that copy
    and this launch should end quietly (True). Otherwise this launch opens it.
    Any further ``--open`` files are posted, in order, for the poll to open
    once nothing is open (a compared frame pair from Quill Converter).
    """
    handed = app_handoff.open_arguments(argv)
    if not handed:
        return None, False
    if another_running:
        return handed[0], all(app_handoff.post("studio", path) for path in handed)
    for path in handed[1:]:
        app_handoff.post("studio", path)
    return handed[0], False
