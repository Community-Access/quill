"""Manage Abbreviations' list commands: its context menu, keys and dimmed buttons.

2026-12-28 (owner: "great use of context menus as well in the list"). The
Applications key, Shift+F10 or a right click on the list opens Edit (Enter,
first), Copy Expansion (Ctrl+C), Duplicate (Ctrl+D), Enable or Disable
(Alt+B), Delete (Delete) and New (Alt+N), dimmed to match the selection
(:mod:`quill.ui.list_context_menu`); the same keys work on the list itself and
say "No abbreviation selected." when there is nothing to act on. Edit, Delete
and Enable/Disable are dimmed without a selection, and Export with an empty
library. Shared by QUILL and Quill Inkwell, which open the same window.

Split from :mod:`quill.ui.abbreviation_manager_dialog` under GATE-11.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["ManagerListCommandsMixin"]


def _edit_dialog() -> Any:
    from quill.ui.abbreviation_manager_dialog import _AbbreviationEditDialog

    return _AbbreviationEditDialog


class ManagerListCommandsMixin:
    """On :class:`~quill.ui.abbreviation_manager_dialog.AbbreviationManagerDialog`."""

    dialog: Any
    _list: Any
    _library: Any
    _host: Any
    _visible: list[Any]
    _btn_edit: Any
    _btn_delete: Any
    _btn_toggle: Any
    _btn_export: Any
    _selected_abbreviation: Any
    _on_edit: Any
    _on_delete: Any
    _on_toggle: Any
    _on_new: Any
    _categories: Any
    _save_library: Any
    _refresh_categories: Any
    _rebuild_list: Any

    def _sync_buttons(self) -> None:
        """Edit, Delete and Enable/Disable act on a selection: dimmed without one."""
        chosen = self._selected_abbreviation() is not None
        for button in (self._btn_edit, self._btn_delete, self._btn_toggle):
            button.Enable(chosen)
        self._btn_export.Enable(bool(self._library.abbreviations))

    def context_rows(self) -> list[object]:
        """The list's context menu: Edit first (Enter), then the rest, for the selection."""
        from quill.ui.list_context_menu import ContextRow

        abbr = self._selected_abbreviation()
        chosen = abbr is not None
        toggle = "&Disable" if abbr is not None and abbr.enabled else "E&nable"
        return [
            ContextRow("&Edit...", "Enter", lambda: self._on_edit(None), chosen),
            ContextRow("&Copy Expansion", "Ctrl+C", self._copy_expansion, chosen),
            ContextRow("D&uplicate", "Ctrl+D", self._duplicate, chosen),
            ContextRow(toggle, "Alt+B", lambda: self._on_toggle(None), chosen),
            ContextRow("De&lete", "Delete", lambda: self._on_delete(None), chosen),
            ContextRow("&New...", "Alt+N", lambda: self._on_new(None), separator_before=True),
        ]

    def _say(self, message: str) -> None:
        announce = getattr(self._host, "_announce", None) if self._host is not None else None
        if callable(announce):
            announce(message)

    def _copy_expansion(self) -> None:
        from quill.ui.say_commands import set_clipboard_text

        abbr = self._selected_abbreviation()
        if abbr is None:
            self._say("No abbreviation selected.")
        elif set_clipboard_text(abbr.expansion):
            self._say(f"Copied what {abbr.abbreviation} expands to.")
        else:
            self._say("The clipboard is busy. Try again in a moment.")

    def _duplicate(self) -> None:
        """A copy of the selected entry, opened for editing; nothing is kept on Cancel."""
        import copy
        import uuid

        abbr = self._selected_abbreviation()
        if abbr is None:
            self._say("No abbreviation selected.")
            return
        twin = copy.deepcopy(abbr)
        twin.id = str(uuid.uuid4())
        twin.abbreviation = f"{abbr.abbreviation}2"
        twin.usage_count = 0
        twin.last_used = ""
        edit_dlg = _edit_dialog()(
            self.dialog, twin, categories=self._categories(), title="Duplicate Abbreviation"
        )
        try:
            result = edit_dlg.show()
            if result == wx.ID_OK and edit_dlg.trigger_text and edit_dlg.expansion_text:
                edit_dlg.apply_to(twin)
                self._library.abbreviations.append(twin)
                self._library.abbreviations.sort(key=lambda a: a.abbreviation.lower())
                self._save_library()
                self._refresh_categories()
                self._rebuild_list()
                self._select_id(twin.id)
        finally:
            edit_dlg.close()

    def _select_id(self, entry_id: str) -> None:
        ids = [abbr.id for abbr in self._visible]
        if entry_id in ids:
            self._list.show_rows(len(ids), select=ids.index(entry_id))
            self._sync_buttons()

    def _on_list_key(self, event: wx.KeyEvent) -> None:
        key, modifiers = event.GetKeyCode(), event.GetModifiers()
        if key == wx.WXK_DELETE and modifiers == wx.MOD_NONE:
            if self._selected_abbreviation() is None:
                self._say("No abbreviation selected.")
            else:
                self._on_delete(None)
            return
        if modifiers == wx.MOD_CONTROL and key == ord("C"):
            self._copy_expansion()
            return
        if modifiers == wx.MOD_CONTROL and key == ord("D"):
            self._duplicate()
            return
        event.Skip()
