"""Quill Weather's File > Back Up Family Settings and Restore Family Settings.

The same two rows, the same file and the same keys as Quill Radio, QUILL Cast,
QUILL Player and QUILL Scan (Ctrl+Shift+F10 and Ctrl+Shift+F11,
``APP_KEYMAPS["weather"]``): one zip with the settings of every QUILL app on this
computer, Weather's places, alert choices and monitoring among them. The work is
:mod:`quill.ui.family_backup_commands`; this adapter only hands it Weather's
window, modal path and announcer, and puts the rows in the File menu with labels
that show whatever key is bound now. A restore made ready here is written by
``apply_pending_at_launch`` in :func:`quill.apps.weather.main`, before the first
window, the next time a QUILL app starts with no other open.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["WeatherFamilyMixin"]

_APP_KEY = "weather"
_APP_NAME = "Quill Weather"


class WeatherFamilyMixin:
    """The two File-menu rows, for :class:`quill.apps.weather.WeatherAppFrame`."""

    def back_up_family_settings(self) -> Any:
        """File > Back Up Family Settings (or the Command Palette)."""
        from quill.ui.family_backup_commands import back_up_family_settings

        return back_up_family_settings(
            self.frame,  # type: ignore[attr-defined]
            announce=self._announce,  # type: ignore[attr-defined]
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )

    def restore_family_settings(self) -> Any:
        """File > Restore Family Settings (or the Command Palette)."""
        from quill.ui.family_backup_commands import restore_family_settings

        return restore_family_settings(
            self.frame,  # type: ignore[attr-defined]
            app_key=_APP_KEY,
            app_name=_APP_NAME,
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )

    def _append_family_backup_rows(self, file_menu: Any) -> None:
        """Append the two rows to Weather's File menu and bind them."""
        backup_id, restore_id = wx.NewIdRef(), wx.NewIdRef()
        file_menu.Append(
            backup_id,
            self._menu_label(  # type: ignore[attr-defined]
                "Back &Up Family Settings...", "weather.family_backup"
            ),
        )
        file_menu.Append(
            restore_id,
            self._menu_label(  # type: ignore[attr-defined]
                "&Restore Family Settings...", "weather.family_restore"
            ),
        )
        frame = self.frame  # type: ignore[attr-defined]
        frame.Bind(wx.EVT_MENU, lambda _e: self.back_up_family_settings(), id=backup_id)
        frame.Bind(wx.EVT_MENU, lambda _e: self.restore_family_settings(), id=restore_id)
        self._keep_menu_ids(backup_id, restore_id)  # type: ignore[attr-defined]
