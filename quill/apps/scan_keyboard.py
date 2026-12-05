"""QUILL's editable keyboard system, adapted to QUILL Scan's own command table."""

from __future__ import annotations

from typing import Any

__all__ = ["ScanKeyboardMixin"]


class ScanKeyboardMixin:
    """Provide the host protocol expected by :class:`KeymapEditorMixin`."""

    def _init_scan_keyboard(self) -> None:
        import wx

        from quill.core.app_keymaps import app_keymap_overrides
        from quill.core.keymap import load_keymap
        from quill.core.settings import load_settings

        self._wx = wx
        self.settings = load_settings()
        self.keymap = load_keymap()
        self._app_keymap_id = "scan"
        self.keymap.update(app_keymap_overrides("scan", self.keymap))

    def _binding_for(self, command_id: str) -> str | None:
        from quill.core.keymap import DEFAULT_KEYMAP

        binding = self.keymap.get(command_id)
        if binding is None:
            binding = DEFAULT_KEYMAP.get(command_id, "")
        cleaned = str(binding or "").strip()
        return cleaned or None

    def _menu_label(self, title: str, command_id: str) -> str:
        base = title.split("\t", 1)[0]
        binding = self._binding_for(command_id)
        if not binding or "," in binding:
            return base
        return f"{base}\t{binding}"

    def _keymap_listed_entries(self) -> list[tuple[str, str]]:
        commands = getattr(self, "commands", None)
        if commands is None:
            return []
        return [
            (command.title, command.id)
            for command in commands.list()
            if command.id != "tools.keymap_editor"
        ]

    def _binding_is_dispatchable(self, binding: str) -> bool:
        # Scan menu accelerators are plain combinations.  The editor's leader
        # chord dispatch is not part of this app's command event layer.
        text = str(binding or "").strip()
        if not text or "," in text:
            return False
        return self._parse_keybinding(text) is not None

    def _set_status(self, message: str) -> None:
        self.say(str(message))

    def _show_message_box(
        self, message: str, caption: str, style: int | None = None, parent: Any = None
    ) -> int:
        import wx

        from quill.ui.dialog_contract import show_message_box

        return show_message_box(
            message,
            caption,
            style if style is not None else wx.OK | wx.ICON_INFORMATION,
            parent or self,
        )

    def _show_modal_dialog(
        self, dialog: Any, label: str, *, restore_editor_focus: bool = True
    ) -> int:
        del restore_editor_focus
        from quill.ui.dialog_contract import show_modal_dialog

        return show_modal_dialog(dialog, label)

    def _mark_keyboard_pack_custom(self) -> None:
        from quill.core.keymap import KEYBOARD_PACK_CUSTOM
        from quill.core.settings import save_settings

        if self.settings.keyboard_pack == KEYBOARD_PACK_CUSTOM:
            return
        self.settings.keyboard_pack = KEYBOARD_PACK_CUSTOM
        save_settings(self.settings)

    def _reload_shortcuts_from_keymap(self) -> None:
        self._build_scan_menu_bar()
        self.update()
        refresh = getattr(self, "_refresh_ai_line", None)
        if callable(refresh):
            refresh()

    def _keep_menu_ids(self, *refs: Any) -> None:
        keep = getattr(self, "_menu_id_refs", None)
        if keep is None:
            keep = []
            self._menu_id_refs = keep
        keep.extend(refs)
