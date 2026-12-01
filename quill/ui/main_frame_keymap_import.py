"""Import Keymap for MainFrame: refuse a bad file, keep the keymap you have (#2688)."""

from __future__ import annotations

from pathlib import Path

from quill.core.keymap import import_keymap


class KeymapImportMixin:
    def import_keymap_file(self) -> None:
        wx = self._wx
        with wx.FileDialog(
            self.frame,
            "Import keymap",
            wildcard="JSON files (*.json)|*.json|All files (*.*)|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if self._show_modal_dialog(dialog, "Import keymap") != wx.ID_OK:
                return
            source = Path(dialog.GetPath())
        try:
            imported = import_keymap(source)
        except ValueError as exc:
            # The current keymap is untouched: the file is refused whole.
            self._show_message_box(str(exc), "Import Keymap", wx.ICON_ERROR | wx.OK)
            return
        self.keymap = imported
        self._mark_keyboard_pack_custom()
        self._reload_shortcuts_from_keymap()
        self._set_status(f"Imported keymap from {source.name}")
