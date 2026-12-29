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

#: The two pseudo-entries at the top of the category filter.
_ALL_CATEGORIES = "All categories"
_UNCATEGORISED = "Uncategorised"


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
    _category_filter: Any
    _search_query: str
    _btn_undo_import: Any
    _on_edit: Any
    _on_delete: Any
    _on_new: Any
    _save_library: Any

    # -- list helpers --

    def _categories(self) -> list[str]:
        return sorted({a.category for a in self._library.abbreviations if a.category})

    def _refresh_categories(self) -> None:
        """Rebuild the filter's choices, keeping the current selection when it
        still exists (adding a category must not silently change the filter)."""
        current = self._selected_category()
        choices = [_ALL_CATEGORIES, _UNCATEGORISED, *self._categories()]
        self._category_filter.Set(choices)
        self._category_filter.SetSelection(choices.index(current) if current in choices else 0)

    def _selected_category(self) -> str:
        index = self._category_filter.GetSelection()
        if index < 0:
            return _ALL_CATEGORIES
        return str(self._category_filter.GetString(index))

    def _visible_abbreviations(self) -> list[Any]:
        entries = list(self._library.abbreviations)
        category = self._selected_category()
        if category == _UNCATEGORISED:
            entries = [a for a in entries if not a.category]
        elif category != _ALL_CATEGORIES:
            entries = [a for a in entries if a.category == category]
        # Every word, in any order, as the snippet picker and palette match.
        from quill.core.list_search import SearchTerms

        match = SearchTerms(self._search_query).found_in_fields
        return [a for a in entries if match((a.abbreviation, a.expansion, a.description))]

    def _cell(self, row: int, column: int) -> str:
        abbr = self._visible[row]
        if column == 0:
            return abbr.abbreviation if abbr.enabled else f"{abbr.abbreviation} (disabled)"
        if column == 1:
            return abbr.expansion.replace("\n", " ")[:60]
        return ("Y" if abbr.enabled else "N") if column == 2 else (abbr.category or _UNCATEGORISED)

    def _rebuild_list(self) -> None:
        """Refill, keeping the selection on the same abbreviation while it is shown.

        By identity, not row number: a search that removed the rows above it
        used to leave the selection on whatever slid into its place.
        """
        sel = self._list.GetFirstSelected()
        previous = getattr(self, "_visible", [])
        kept = previous[sel].id if 0 <= sel < len(previous) else None
        self._visible = self._visible_abbreviations()
        ids = [abbr.id for abbr in self._visible]
        target = ids.index(kept) if kept in ids else min(max(sel, 0), len(ids) - 1)
        self._list.show_rows(len(ids), select=target)
        self._sync_buttons()

    def _selected_index(self) -> int:
        return self._list.GetFirstSelected()

    def _selected_abbreviation(self) -> Any:
        idx = self._selected_index()
        if idx < 0 or idx >= len(self._visible):
            return None
        return self._visible[idx]

    # -- groups, undo import, delete warning (IW-ORG-1, IW-IMP, IW-TPL-14) --

    def _describe_more_buttons(self) -> None:
        self._btn_groups.SetHelpText(
            "Switch whole groups on or off, choose the programs a group works in, and "
            "hear every trigger conflict in your library. A group is an abbreviation's Category."
        )
        self._btn_undo_import.SetHelpText(
            "Take back the most recent import in one step: what it added is removed and "
            "what it replaced is put back. You are warned first about any you changed since."
        )
        self._btn_import.SetHelpText(
            "Bring abbreviations in from another program's export, a Quill Inkwell or "
            "QUILL backup, or Microsoft Word's AutoCorrect list, with a preview first."
        )
        self._btn_groups.Bind(wx.EVT_BUTTON, lambda _e: self._on_groups())
        self._btn_undo_import.Bind(wx.EVT_BUTTON, lambda _e: self._on_undo_import())

    def _changed(self) -> None:
        self._refresh_categories()
        self._rebuild_list()

    def _on_groups(self) -> None:
        from quill.ui.abbreviation_groups_dialog import GroupsDialog

        groups = GroupsDialog(self.dialog, self._library, self._save_library, self._say)
        try:
            groups.show()
        finally:
            groups.close()
        self._changed()

    def _on_undo_import(self) -> None:
        from quill.ui.abbreviation_import_dialog import undo_last_import

        undo_last_import(
            self.dialog,
            self._library,
            self._host,
            save=self._save_library,
            on_changed=self._changed,
        )

    def delete_warning(self, abbr: Any) -> str:
        """ "sig is used by 4 other abbreviations", for any of its triggers, or ""."""
        from quill.core.expansion.conflicts import plain_triggers
        from quill.core.expansion.nesting import delete_warning

        entries = [
            (a.abbreviation, a.expansion) for a in self._library.abbreviations if a.id != abbr.id
        ]
        for trigger in plain_triggers(abbr) or [abbr.abbreviation]:
            warning = delete_warning(trigger, entries)
            if warning:
                return warning
        return ""

    def _on_toggle(self, _event: object) -> None:
        abbr = self._selected_abbreviation()
        if abbr is None:
            return
        abbr.enabled = not abbr.enabled
        self._save_library()
        self._rebuild_list()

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
        return [  # order_rows: abbreviation_manager_order (IW-TXT-1)
            ContextRow("&Edit...", "Enter", lambda: self._on_edit(None), chosen),
            ContextRow("&Copy Expansion", "Ctrl+C", self._copy_expansion, chosen),
            ContextRow("D&uplicate", "Ctrl+D", self._duplicate, chosen),
            ContextRow(toggle, "Alt+B", lambda: self._on_toggle(None), chosen),
            ContextRow("De&lete", "Delete", lambda: self._on_delete(None), chosen),
            *self.order_rows(chosen),  # Move Up, Move Down, Move to Category, Sort A to Z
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
            self.dialog,
            twin,
            categories=self._categories(),
            title="Duplicate Abbreviation",
            library=self._library,
        )
        try:
            result = edit_dlg.show()
            if result == wx.ID_OK and edit_dlg.trigger_text and edit_dlg.expansion_text:
                from quill.core.expansion.library_order import insert_in_order

                edit_dlg.apply_to(twin)
                insert_in_order(self._library.abbreviations, twin)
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
        if self.order_key(key, modifiers):  # type: ignore[attr-defined]
            return
        event.Skip()
