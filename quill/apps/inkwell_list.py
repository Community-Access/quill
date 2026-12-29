"""Quill Inkwell's main-window list, its context menu, and which commands can act.

Owner, 2026-12-28: "make sure menu items stay dimmed when they should or
enabled when they should", and "great use of context menus as well in the
list". Two halves, one rule each:

* **The list.** Enter edits the selected abbreviation in place (the same
  Edit Abbreviation window Manage Abbreviations opens); the Applications key,
  Shift+F10 or a right click opens its context menu
  (:mod:`quill.ui.list_context_menu`): Edit Abbreviation first, because it is
  what Enter does, then Copy Expansion, then the commands that make new ones.
* **Dimmed while the menu is open, answering while it is shut.** When a menu
  opens, each command that depends on something -- a selected abbreviation,
  text on the clipboard, expansion running -- is enabled or dimmed to match
  (:meth:`InkwellListMixin._sync_command_states`). When the menu closes they
  are all enabled again, because wx ignores the key of a disabled item: a key
  pressed when its command cannot act reaches the command, which says why in
  a few words ("No abbreviation selected.") rather than doing nothing.

Split from :mod:`quill.apps.inkwell` under GATE-11.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["NO_SELECTION", "InkwellListMixin"]

NO_SELECTION = "No abbreviation selected."


class InkwellListMixin:
    """On ``QuillInkwellFrame``: the list's commands and the menus' states."""

    frame: Any
    _list: Any
    _library: Any
    _settings: Any
    _safe_mode: bool
    #: attribute name of a menu id -> the test that says whether it can act.
    _STATEFUL: tuple[tuple[str, str], ...] = (
        ("_copy_expansion_id", "_can_copy_expansion"),
        ("_copy_unconfirmed_id", "_has_unconfirmed_text"),
        ("_edit_selected_id", "_can_edit_selected"),
        ("_new_from_clipboard_id", "_clipboard_has_text"),
        ("_expand_now_id", "_expansion_running"),
        ("_pause_item_id", "_can_toggle_expansion"),
    )

    # -- what can act --------------------------------------------------------- #

    def selected_abbreviation(self) -> Any:
        """The abbreviation selected in the main list, or None."""
        lst = getattr(self, "_list", None)
        if not lst:
            return None
        index = lst.GetFirstSelected()
        entries = self._library.abbreviations
        return entries[index] if 0 <= index < len(entries) else None

    def _can_copy_expansion(self) -> bool:
        return self.selected_abbreviation() is not None

    def _can_edit_selected(self) -> bool:
        return self.selected_abbreviation() is not None

    def _clipboard_has_text(self) -> bool:
        try:
            clipboard = wx.TheClipboard
            if not clipboard.Open():
                return True  # busy: let the command look and say
            try:
                return bool(clipboard.IsSupported(wx.DataFormat(wx.DF_UNICODETEXT)))
            finally:
                clipboard.Close()
        except Exception:  # noqa: BLE001 - unknown means "let it try"
            return True

    def _expansion_running(self) -> bool:
        hook = getattr(self, "_hook", None)
        return bool(
            not self._safe_mode
            and self._settings.expansion_enabled
            and hook is not None
            and getattr(hook, "installed", False)
        )

    def _can_toggle_expansion(self) -> bool:
        return not self._safe_mode

    # -- menu states ---------------------------------------------------------- #

    def _bind_command_states(self) -> None:
        """Dim what cannot act while a menu is open; enable all once it closes."""
        self.frame.Bind(wx.EVT_MENU_OPEN, self._on_menu_open_states)
        self.frame.Bind(wx.EVT_MENU_CLOSE, self._on_menu_close_states)

    def _on_menu_open_states(self, event: Any) -> None:
        self._sync_command_states()
        event.Skip()  # the Window menu has its own handler

    def _on_menu_close_states(self, event: Any) -> None:
        self._sync_command_states(all_on=True)
        event.Skip()

    def _sync_command_states(self, *, all_on: bool = False) -> dict[str, bool]:
        """Enable or dim each state-dependent row; returns ``{attribute: enabled}``."""
        from quill.apps.inkwell_clipboard_menu import CLIP_STATEFUL
        from quill.apps.inkwell_import import IMPORT_STATEFUL

        bar = self.frame.GetMenuBar()
        states: dict[str, bool] = {}
        for attribute, test in self._STATEFUL + CLIP_STATEFUL + IMPORT_STATEFUL:
            item_id = getattr(self, attribute, None)
            if item_id is None:
                continue
            enabled = True if all_on else bool(getattr(self, test)())
            states[attribute] = enabled
            if bar is not None:
                bar.Enable(int(item_id), enabled)
        return states

    # -- the list's commands -------------------------------------------------- #

    def _bind_list(self) -> None:
        from quill.ui.list_context_menu import bind_list_context_menu

        self._list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self.edit_selected_abbreviation())
        bind_list_context_menu(self._list, self.list_context_rows)

    def list_context_rows(self) -> list[Any]:
        """The context menu's rows for the selection now, default action first."""
        from quill.ui.list_context_menu import ContextRow

        chosen = self.selected_abbreviation() is not None
        return [
            ContextRow("&Edit Abbreviation...", "Enter", self.edit_selected_abbreviation, chosen),
            ContextRow("&Copy Expansion", "Ctrl+C", self.copy_selected_expansion, chosen),
            ContextRow(
                "New from C&lipboard...",
                "Ctrl+Shift+N",
                self.new_from_clipboard,  # type: ignore[attr-defined]
                self._clipboard_has_text(),
                separator_before=True,
            ),
            ContextRow(
                "&Manage Abbreviations...",
                "Ctrl+M",
                self.open_manager,  # type: ignore[attr-defined]
            ),
        ]

    def copy_selected_expansion(self) -> None:
        """Edit > Copy Expansion (Ctrl+C): the selected entry's text, to the clipboard.

        In a text box (the AI line) Ctrl+C copies that box's selection instead,
        as everywhere else.
        """
        focus = wx.Window.FindFocus()
        if isinstance(focus, wx.TextCtrl) and focus.CanCopy():
            focus.Copy()
            return
        entry = self.selected_abbreviation()
        if entry is None:
            self._announce(NO_SELECTION)  # type: ignore[attr-defined]
            return
        from quill.ui.say_commands import set_clipboard_text

        if set_clipboard_text(entry.expansion):
            self._announce(f"Copied what {entry.abbreviation} expands to.")  # type: ignore[attr-defined]
        else:
            self._announce("The clipboard is busy. Try again in a moment.")  # type: ignore[attr-defined]

    def edit_selected_abbreviation(self) -> None:
        """Abbreviations > Edit Abbreviation (Enter on the list): change it in place."""
        from quill.core.abbreviations import save_abbreviation_library
        from quill.ui.abbreviation_manager_dialog import _AbbreviationEditDialog

        entry = self.selected_abbreviation()
        if entry is None:
            self._announce(NO_SELECTION)  # type: ignore[attr-defined]
            return
        index = self._list.GetFirstSelected()
        dlg = _AbbreviationEditDialog(
            self.frame,
            entry,
            categories=sorted({a.category for a in self._library.abbreviations if a.category}),
        )
        try:
            result = self._show_modal_dialog(dlg.dialog, "Edit Abbreviation")  # type: ignore[attr-defined]
            if result == wx.ID_OK and dlg.trigger_text:
                dlg.apply_to(entry)
                self._library.abbreviations.sort(key=lambda a: a.abbreviation.lower())
                save_abbreviation_library(self._library, self._data_dir)  # type: ignore[attr-defined]
                self._library_stamp = None
                self._reload_list()  # type: ignore[attr-defined]
                index = self._library.abbreviations.index(entry)
        finally:
            dlg.close()
        self._select_row(index)

    def _select_row(self, index: int) -> None:
        """Put the selection and focus back on row *index* (clamped)."""
        count = self._list.GetItemCount()
        if count <= 0:
            return
        index = min(max(index, 0), count - 1)
        self._list.Select(index)
        self._list.Focus(index)
        self._list.SetFocus()
