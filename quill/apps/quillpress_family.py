"""Back Up and Restore Family Settings in QuillPress's File menu and palette.

The shared code every QUILL app uses (:mod:`quill.ui.family_backup_commands`).
"""

from __future__ import annotations

from typing import Any

from quill.ui.family_backup_commands import (
    append_family_backup_rows,
    back_up_family_settings,
    restore_family_settings,
)

__all__ = ["QuillPressFamilyMixin"]

_APP: dict[str, str] = {"app_key": "quillpress", "app_name": "QuillPress"}


class QuillPressFamilyMixin:
    frame: Any
    _announce: Any
    _show_modal_dialog: Any

    def back_up_family_settings(self) -> Any:
        return back_up_family_settings(
            self.frame, announce=self._announce, show_modal=self._show_modal_dialog
        )

    def restore_family_settings(self) -> Any:
        return restore_family_settings(self.frame, **_APP, show_modal=self._show_modal_dialog)

    def _append_family_backup_rows(self, file_menu: Any) -> None:
        """The two rows, a separator on each side."""
        file_menu.AppendSeparator()
        append_family_backup_rows(
            self,
            file_menu,
            **_APP,
            backup_label="Back &Up Family Settings...",
            restore_label="&Restore Family Settings...",
            from_keymap=True,
        )
        file_menu.AppendSeparator()
