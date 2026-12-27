"""File > Back Up Family Settings and File > Restore Family Settings, in QUILL.

The same two commands, on the same chords, as QUILL Lite's File menu (rule 2)
and the same file as QuillVille's Tools menu: one zip with the settings of every
QUILL app on this computer. The work is :mod:`quill.ui.family_backup_commands`;
this adapter only hands it QUILL's window, modal path and announcer.
"""

from __future__ import annotations

from typing import Any

__all__ = ["FamilyBackupMixin"]


class FamilyBackupMixin:
    """The two File-menu rows, for :class:`quill.ui.main_frame.MainFrame`."""

    def backup_family_settings(self) -> Any:
        """File > Back Up Family Settings (or Command Palette)."""
        from quill.ui.family_backup_commands import back_up_family_settings

        return back_up_family_settings(
            self.frame,  # type: ignore[attr-defined]
            announce=self._announce_result,  # type: ignore[attr-defined]
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )

    def restore_family_settings(self) -> Any:
        """File > Restore Family Settings (or Command Palette): confirms before staging."""
        from quill.ui.family_backup_commands import restore_family_settings

        return restore_family_settings(
            self.frame,  # type: ignore[attr-defined]
            app_key="quill",
            app_name="QUILL",
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )
