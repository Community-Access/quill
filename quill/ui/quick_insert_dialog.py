"""Quick Insert -- pick an abbreviation and insert its expansion.

The way to use an abbreviation without remembering it, and the only way to
reach an entry whose trigger mode is "manual". Type to filter, arrow to choose,
Enter to insert; the list starts in most-used order so the everyday entries are
one keystroke away.

Hardened dialog (A11Y-4): exposes show() and close(); callers never touch the
inner wx.Dialog.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.abbreviations import (
    Abbreviation,
    AbbreviationLibrary,
    quick_insert_order,
)
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip, dip_size
from quill.ui.spoken_name import set_spoken_name


class QuickInsertDialog:
    """A type-to-filter picker over the abbreviation library."""

    def __init__(self, parent: object, library: AbbreviationLibrary, announce: Any = None) -> None:
        # Says "no matches" -- the list emptying is not something the reader
        # announces while focus is in Find (#4698 row 21).
        self._announce = announce or (lambda _message: None)
        self._entries = quick_insert_order(library)
        self._visible: list[Abbreviation] = list(self._entries)
        self._chosen: Abbreviation | None = None
        self._had_matches = True

        self.dialog = wx.Dialog(
            parent,
            title="Quick Insert",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 520, 380))

        root = wx.BoxSizer(wx.VERTICAL)

        filter_row = wx.BoxSizer(wx.HORIZONTAL)
        filter_row.Add(
            wx.StaticText(self.dialog, label="&Find:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4
        )
        self._filter_ctrl = wx.TextCtrl(self.dialog, style=wx.TE_PROCESS_ENTER)
        self._filter_ctrl.SetName("Filter abbreviations by name or text")
        filter_row.Add(self._filter_ctrl, 1, wx.EXPAND)
        root.Add(filter_row, 0, wx.EXPAND | wx.ALL, 8)

        self._list = wx.ListCtrl(
            self.dialog, style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_SUNKEN
        )
        self._list.SetName("Abbreviations")
        set_spoken_name(self._list, "Abbreviations")
        self._list.SetHelpText(
            "The abbreviations that match Find, most used first. Enter inserts the "
            "selected one; Ctrl+C copies what it expands to; the Applications key "
            "or Shift+F10 opens a menu with both."
        )
        self._list.InsertColumn(0, "Abbreviation", width=dip(self._list, 130))
        self._list.InsertColumn(1, "Expands to", width=dip(self._list, 290))
        self._list.InsertColumn(2, "Category", width=dip(self._list, 90))
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        self._preview = wx.TextCtrl(
            self.dialog, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self.dialog, -1, 70)
        )
        self._preview.SetName("Full expansion of the selected abbreviation")
        set_spoken_name(self._preview, "Full expansion of the selected abbreviation")
        root.Add(self._preview, 0, wx.EXPAND | wx.ALL, 8)

        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            ok_btn = self.dialog.FindWindowById(wx.ID_OK)
            if ok_btn is not None:
                ok_btn.SetLabel("&Insert")
                ok_btn.SetDefault()
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)

        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Insert",
            cancel_id=wx.ID_CANCEL,
        )

        self._filter_ctrl.Bind(wx.EVT_TEXT, self._on_filter)
        # Down from the filter field moves into the list, so the whole dialog is
        # usable without leaving the keyboard's home position.
        self._filter_ctrl.Bind(wx.EVT_KEY_DOWN, self._on_filter_key)
        self._filter_ctrl.Bind(wx.EVT_TEXT_ENTER, self._on_accept)
        self._list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_selected)
        self._list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._on_accept)
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        from quill.ui.list_context_menu import bind_list_context_menu

        bind_list_context_menu(self._list, self._context_rows)

        self._rebuild()
        self._filter_ctrl.SetFocus()

    # -- public API --------------------------------------------------------------

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    @property
    def chosen(self) -> Abbreviation | None:
        """The entry the user picked, or None when they cancelled."""
        return self._chosen

    # -- internals ---------------------------------------------------------------

    def _rebuild(self) -> None:
        query = self._filter_ctrl.GetValue().strip().lower()
        if query:
            self._visible = [
                a
                for a in self._entries
                if query in a.abbreviation.lower()
                or query in a.expansion.lower()
                or query in a.description.lower()
            ]
        else:
            self._visible = list(self._entries)
        self._list.DeleteAllItems()
        for i, entry in enumerate(self._visible):
            self._list.InsertItem(i, entry.abbreviation)
            self._list.SetItem(i, 1, entry.expansion.replace("\n", " ")[:60])
            self._list.SetItem(i, 2, entry.category)
        window = getattr(self, "dialog", None)
        ok_btn = window.FindWindowById(wx.ID_OK) if window is not None else None
        if ok_btn is not None:
            # Dimmed with nothing to insert; Enter still says why (_on_accept).
            ok_btn.Enable(bool(self._visible))
        if self._visible:
            self._list.Select(0)
            self._list.EnsureVisible(0)
            self._update_preview(0)
        else:
            self._preview.SetValue("")
            if query and self._had_matches:
                self._announce(f"No abbreviations match {query}.")
        self._had_matches = bool(self._visible)

    def _update_preview(self, index: int) -> None:
        if 0 <= index < len(self._visible):
            self._preview.SetValue(self._visible[index].expansion)

    def _on_filter(self, _event: object) -> None:
        self._rebuild()

    def _on_filter_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_DOWN and self._visible:
            self._list.SetFocus()
            return
        event.Skip()

    def _on_selected(self, event: wx.ListEvent) -> None:
        self._update_preview(event.GetIndex())
        event.Skip()

    def _selected_entry(self) -> Abbreviation | None:
        index = self._list.GetFirstSelected()
        return self._visible[index] if 0 <= index < len(self._visible) else None

    def _context_rows(self) -> list[Any]:
        from quill.ui.list_context_menu import ContextRow

        chosen = self._selected_entry() is not None
        return [
            ContextRow("&Insert", "Enter", lambda: self._on_accept(None), chosen),
            ContextRow("&Copy Expansion", "Ctrl+C", self.copy_selected, chosen),
        ]

    def copy_selected(self) -> None:
        """Ctrl+C on the list: what the selected abbreviation expands to."""
        from quill.ui.say_commands import set_clipboard_text

        entry = self._selected_entry()
        if entry is None:
            self._announce("No abbreviation selected.")
        elif set_clipboard_text(entry.expansion):
            self._announce(f"Copied what {entry.abbreviation} expands to.")
        else:
            self._announce("The clipboard is busy. Try again in a moment.")

    def _on_list_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == ord("C") and event.GetModifiers() == wx.MOD_CONTROL:
            self.copy_selected()
            return
        event.Skip()

    def _on_accept(self, _event: object) -> None:
        index = self._list.GetFirstSelected()
        if index < 0 and self._visible:
            index = 0
        if 0 <= index < len(self._visible):
            self._chosen = self._visible[index]
            self.dialog.EndModal(wx.ID_OK)
            return
        # Enter with nothing matching inserts nothing, and says so, rather than
        # doing nothing at all (#4698 row 21).
        self._chosen = None
        self._announce("Nothing matches, so there is nothing to insert.")
