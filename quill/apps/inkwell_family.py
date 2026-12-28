"""Quill Inkwell's File > Back Up Family Settings and Restore Family Settings.

The same two rows, the same file and the same keys as Quill Radio, QUILL Cast,
QUILL Player, QUILL Scan and Quill Weather (Ctrl+Shift+F10 and Ctrl+Shift+F11,
``APP_KEYMAPS["inkwell"]``): one zip with the settings of every QUILL app on this
computer, Inkwell's own settings and the abbreviation library it shares with
QUILL among them. The work is :mod:`quill.ui.family_backup_commands`; this
adapter only hands it Inkwell's window, modal path and announcer, and puts the
rows at the top of the File menu with labels that show whatever key is bound
now. A restore made ready here is written by ``apply_pending_at_launch`` in
:func:`quill.apps.inkwell.main`, before the first window, the next time a QUILL
app starts with no other open.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["InkwellFamilyMixin"]

_APP_KEY = "inkwell"
_APP_NAME = "Quill Inkwell"


class InkwellFamilyMixin:
    """The two File-menu rows, for :class:`quill.apps.inkwell.QuillInkwellFrame`."""

    def back_up_family_settings(self) -> Any:
        """File > Back Up Family Settings."""
        from quill.ui.family_backup_commands import back_up_family_settings

        return back_up_family_settings(
            self.frame,  # type: ignore[attr-defined]
            announce=self._announce,  # type: ignore[attr-defined]
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )

    def restore_family_settings(self) -> Any:
        """File > Restore Family Settings."""
        from quill.ui.family_backup_commands import restore_family_settings

        return restore_family_settings(
            self.frame,  # type: ignore[attr-defined]
            app_key=_APP_KEY,
            app_name=_APP_NAME,
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )

    def _append_family_backup_rows(self, file_menu: Any) -> None:
        """Put the two rows, then a separator, in Inkwell's File menu and bind them."""
        backup_id, restore_id = wx.NewIdRef(), wx.NewIdRef()
        file_menu.Append(
            backup_id,
            self._menu_label(  # type: ignore[attr-defined]
                "Back &Up Family Settings...", "inkwell.family_backup"
            ),
        )
        file_menu.Append(
            restore_id,
            self._menu_label(  # type: ignore[attr-defined]
                "&Restore Family Settings...", "inkwell.family_restore"
            ),
        )
        file_menu.AppendSeparator()
        frame = self.frame  # type: ignore[attr-defined]
        frame.Bind(wx.EVT_MENU, lambda _e: self.back_up_family_settings(), id=backup_id)
        frame.Bind(wx.EVT_MENU, lambda _e: self.restore_family_settings(), id=restore_id)
        self._keep_menu_ids(backup_id, restore_id)  # type: ignore[attr-defined]
