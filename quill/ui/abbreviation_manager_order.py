"""Manage Abbreviations: Move Up, Move Down, Move to Category and Sort A to Z (IW-TXT-1).

On the list, **Alt+Up** and **Alt+Down** move the selected entry one place
among the entries shown, and the move is said with its new neighbour ("Moved
sig below addr."); **Ctrl+Shift+M** moves it to another category, and
**Ctrl+Shift+S** sorts the whole library A to Z. All four are on the list's
context menu too. The order is the library's own, so it is the order QUILL's
editor and QUILL Lite list it in as well. The rules and the sentences are
:mod:`quill.core.expansion.library_order`.

Split from :mod:`quill.ui.abbreviation_manager_list` under GATE-11.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["ManagerOrderMixin", "UNCATEGORISED_CHOICE"]

#: The first choice in Move to Category.
UNCATEGORISED_CHOICE = "Uncategorised"


class ManagerOrderMixin:
    """On :class:`~quill.ui.abbreviation_manager_dialog.AbbreviationManagerDialog`."""

    dialog: Any
    _library: Any
    _host: Any
    _visible: list[Any]

    def order_rows(self, chosen: bool) -> list[Any]:
        from quill.ui.list_context_menu import ContextRow

        return [
            ContextRow("Move U&p", "Alt+Up", lambda: self.move_selected(-1), chosen, True),
            ContextRow("Move Do&wn", "Alt+Down", lambda: self.move_selected(1), chosen),
            ContextRow("Move to Categor&y...", "Ctrl+Shift+M", self.move_to_category, chosen),
            ContextRow("Sort &A to Z", "Ctrl+Shift+S", self.sort_a_to_z),
        ]

    def order_key(self, key: int, modifiers: int) -> bool:
        """Handle one of the four keys on the list; False when it is none of them."""
        if modifiers == wx.MOD_ALT and key in (wx.WXK_UP, wx.WXK_DOWN):
            self.move_selected(-1 if key == wx.WXK_UP else 1)
            return True
        if modifiers == wx.MOD_CONTROL | wx.MOD_SHIFT and key == ord("M"):
            self.move_to_category()
            return True
        if modifiers == wx.MOD_CONTROL | wx.MOD_SHIFT and key == ord("S"):
            self.sort_a_to_z()
            return True
        return False

    def move_selected(self, step: int) -> str:
        """Move Up (-1) or Move Down (+1), said with the new neighbour."""
        from quill.core.expansion.library_order import move

        abbr = self._selected_abbreviation()  # type: ignore[attr-defined]
        if abbr is None:
            said = "No abbreviation selected."
        else:
            ids = [entry.id for entry in self._visible]
            said = move(self._library.abbreviations, abbr.id, ids, step)
            if said.startswith("Moved") and self._save_library():  # type: ignore[attr-defined]
                self._rebuild_list()  # type: ignore[attr-defined]
                self._select_id(abbr.id)  # type: ignore[attr-defined]
        self._say(said)  # type: ignore[attr-defined]
        return said

    def sort_a_to_z(self) -> str:
        from quill.core.expansion.library_order import sort_a_to_z

        abbr = self._selected_abbreviation()  # type: ignore[attr-defined]
        said = sort_a_to_z(self._library.abbreviations)
        if self._save_library():  # type: ignore[attr-defined]
            self._rebuild_list()  # type: ignore[attr-defined]
            if abbr is not None:
                self._select_id(abbr.id)  # type: ignore[attr-defined]
        self._say(said)  # type: ignore[attr-defined]
        return said

    def category_choices(self) -> list[str]:
        return [UNCATEGORISED_CHOICE, *self._categories()]  # type: ignore[attr-defined]

    def _ask_category(self, abbr: Any) -> str | None:
        """The category chosen for *abbr*, "" for Uncategorised, None on Cancel."""
        choices = self.category_choices()
        dialog = wx.SingleChoiceDialog(
            self.dialog,
            f"Move {abbr.abbreviation} to which category?",
            "Move to Category",
            choices,
        )
        current = abbr.category or UNCATEGORISED_CHOICE
        if current in choices:
            dialog.SetSelection(choices.index(current))
        try:
            show = getattr(self._host, "_show_modal_dialog", None)
            if callable(show):
                answer = show(dialog, "Move to Category")
            else:
                answer = dialog.ShowModal()  # GATE-42-OK: QUILL Lite's host has no wrapper
            if answer != wx.ID_OK:
                return None
            picked = choices[dialog.GetSelection()]
        finally:
            dialog.Destroy()
        return "" if picked == UNCATEGORISED_CHOICE else picked

    def move_to_category(self) -> str:
        from quill.core.expansion.library_order import move_to_category

        abbr = self._selected_abbreviation()  # type: ignore[attr-defined]
        if abbr is None:
            said = "No abbreviation selected."
        else:
            category = self._ask_category(abbr)
            if category is None:
                return ""
            said = move_to_category(abbr, category)
            if said.startswith("Moved") and self._save_library():  # type: ignore[attr-defined]
                self._refresh_categories()  # type: ignore[attr-defined]
                self._rebuild_list()  # type: ignore[attr-defined]
                self._select_id(abbr.id)  # type: ignore[attr-defined]
        self._say(said)  # type: ignore[attr-defined]
        return said
