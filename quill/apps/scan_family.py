"""QUILL Scan's family rows: Back Up and Restore Family Settings, and Data folder.

* **File > Back up family settings / Restore family settings**: the same file as
  QuillVille's Tools menu and every other app's File menu, one zip with every
  QUILL app's settings (:mod:`quill.ui.family_backup_commands`), Scan's own
  ``options.json`` and reading settings among them.
* **Scan > Scanning options > Data folder...**: the family's shared Data Folder
  window (:mod:`quill.ui.data_folder_dialog`), applied at the next launch by
  ``apply_pending_at_launch`` in :func:`quill.apps.scan.main`. It moves the
  folder Scan shares with the family (sounds, AI choices), and Scan's own
  settings with it, into its ``QUILL Scan`` subfolder; this computer's scanner,
  camera, phone and logs stay in ``scan_paths.local_config_dir()``
  (:mod:`quill.core.data_location_companions`).
"""

from __future__ import annotations

from typing import Any

from quill.ui.dialog_contract import show_modal_dialog

__all__ = ["ScanFamilyMixin"]


class _Host:
    """The app-shell contract the shared Data Folder window asks for."""

    def __init__(self, window: Any) -> None:
        self.frame = window
        self._announce = window.say

    def _show_modal_dialog(self, dialog: Any, label: str) -> int:
        return int(show_modal_dialog(dialog, label))


class ScanFamilyMixin:
    """Rows placed by ``scan_menu_table``; mixed into ``ScanWindow``."""

    def back_up_family_settings(self) -> Any:
        from quill.ui.family_backup_commands import back_up_family_settings

        return back_up_family_settings(self, announce=self.say)  # type: ignore[attr-defined]

    def restore_family_settings(self) -> Any:
        from quill.ui.family_backup_commands import restore_family_settings

        return restore_family_settings(self, app_key="quillscan", app_name="QUILL Scan")

    def open_data_folder(self) -> None:
        if getattr(self, "busy", False):
            return
        from quill.ui.data_folder_dialog import open_data_folder_dialog

        open_data_folder_dialog(_Host(self), app_title="QUILL Scan")
