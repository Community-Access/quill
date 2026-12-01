"""Publish dialog support: outcomes after the window closed, and the SFTP password store.

Split from ``publish_dialog.py`` (GATE-11). An upload or Auphonic run keeps going
on a worker after Publish is closed; everything it calls back into goes through
here so a destroyed window is skipped rather than touched.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import wx

from quill.core.i18n import _
from quill.core.publish.destinations import SftpDestination
from quill.ui.dialog_contract import show_message_box

_log = logging.getLogger("quill.ui.audio_studio.publish_dialog")


class PublishSupportMixin:
    """Lifetime-safe messages, the background-outcome announcer, and the password store."""

    #: Set when the window is destroyed (``EVT_WINDOW_DESTROY``).
    _gone = False

    def _on_destroyed(self, event: wx.WindowDestroyEvent) -> None:
        if event.GetEventObject() is self:
            self._gone = True
        event.Skip()

    def _error(self, message: str) -> None:
        show_message_box(
            message,
            str(_("Publish Audiobook")),
            wx.OK | wx.ICON_ERROR,
            None if self._gone else self,
        )

    def _info(self, message: str) -> None:
        show_message_box(
            message,
            str(_("Publish Audiobook")),
            wx.OK | wx.ICON_INFORMATION,
            None if self._gone else self,
        )

    def _finish(self, done: Callable[[object], str], result: object) -> None:
        """Announce the outcome of a background run, even if this window has closed."""
        try:
            text = done(result)
        except RuntimeError:  # a widget the outcome wanted to refresh is gone
            return
        self._announce(text)

    def _load_password(self, dest: SftpDestination) -> str | None:
        try:
            from quill.platform.windows.credential_manager import load_generic_credential

            credential = load_generic_credential(dest.credential_target)
            return credential.secret if credential is not None else None
        except Exception:  # noqa: BLE001 - no credential store on this platform
            return None

    def _save_password(self, dest: SftpDestination, password: str) -> bool:
        try:
            from quill.platform.windows.credential_manager import save_generic_credential

            save_generic_credential(dest.credential_target, password, user_name=dest.username)
        except Exception:  # noqa: BLE001
            _log.warning("Could not store the SFTP password in the credential manager")
            return False
        return True
