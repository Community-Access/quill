"""Explorer's Send To > Convert with Scribe for Documents, in QUILL Lite (PRD 8.10).

QUILL has had this since the Scribe phase-one build: a Send To shortcut starts
the app (or the one that is running comes forward) with the files, and the one
Convert dialog opens, which shows what will be sent and asks first. QUILL Lite
now answers the same shortcut, started as ``QuillLite.exe --scribe <files>``.

Files sent together arrive as their own requests (Explorer starts one process
for each, and a running QUILL Lite hears them through its inbox), so they are
gathered for a moment and put in **one** Convert dialog. A dialog or a window
that is open is never opened over: the request waits, says so once, and goes
ahead when the window is closed. When the Scribe area is turned off the
request says how to turn it on and sends nothing.

A thin adapter, like :mod:`quill.apps.lite_window_scribe`: the dialog, the
queue and the sentences are the shared ones.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import wx

from quill.core.scribe import PRODUCT_NAME

__all__ = ["GATHER_MS", "RETRY_MS", "LiteScribeSendToMixin"]

#: How long files sent together are gathered before the one dialog opens.
GATHER_MS = 400
#: How often a request blocked by an open dialog tries again.
RETRY_MS = 1000


class LiteScribeSendToMixin:
    """The app-level half of Send To: gather the files, then open the dialog."""

    def scribe_send_to_request(self, path: Path) -> None:
        """One file sent to Scribe: gathered with the others sent with it."""
        pending: list[Path] = self.__dict__.setdefault("_scribe_send_to", [])
        if not pending:
            wx.CallLater(GATHER_MS, self._scribe_send_to_flush)
        if Path(path) not in pending:
            pending.append(Path(path))

    def _scribe_send_to_flush(self) -> None:
        """Bring QUILL Lite forward, then open the dialog; never over another one."""
        from quill.apps.lite_window_scribe import AREA, lite_controller

        shell = getattr(self, "shell", None)
        if shell is not None and not self.__dict__.get("_scribe_send_to_raised"):
            self.__dict__["_scribe_send_to_raised"] = True  # once, never on a retry
            if shell.IsIconized():
                shell.Iconize(False)
            shell.Show()
            shell.Raise()
        active = wx.GetActiveWindow()
        # A native modal (a file picker, a message box) is invisible to
        # GetActiveWindow, but every modal disables the window that owns it.
        busy = (shell is not None and not shell.IsEnabled()) or (
            isinstance(active, wx.Dialog) and active.IsModal()
        )
        if busy:
            if not self.__dict__.get("_scribe_send_to_said"):
                self.__dict__["_scribe_send_to_said"] = True
                title = active.GetTitle() if isinstance(active, wx.Dialog) else ""
                self._scribe_send_to_say(  # GATE-13: said once, for what is waiting
                    f"Convert with {PRODUCT_NAME} is waiting until you close "
                    f"{title or 'the window that is open'}."
                )
            wx.CallLater(RETRY_MS, self._scribe_send_to_flush)
            return
        paths = list(self.__dict__.pop("_scribe_send_to", []))
        for key in ("_scribe_send_to_said", "_scribe_send_to_raised"):
            self.__dict__.pop(key, None)
        if not paths:
            return
        if not self.feature_enabled(AREA):  # type: ignore[attr-defined]
            self._scribe_send_to_say(
                f"{PRODUCT_NAME} is off in QUILL Lite, so nothing was sent. "
                "Turn it on in Tools, Customize Features."
            )
            return
        lite_controller(self).convert_files(paths)

    def _scribe_send_to_say(self, text: str) -> None:
        voice: Any = getattr(self, "voice", None)
        if voice is not None:
            voice.speak(text)
