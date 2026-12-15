"""Keyboard-first list of the transfers that have not started yet."""

from __future__ import annotations

from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size

_MOVES = (("Move &Up", "up"), ("Move &Down", "down"), ("Move to &Front", "front"))


def open_download_order(host: Any) -> None:
    order = DownloadOrderDialog(host)
    try:
        order.show()
    finally:
        order.dialog.Destroy()


class DownloadOrderDialog:
    def __init__(self, host: Any) -> None:
        self.host = host
        self.queue = host._podcast_download_queue
        self.dialog = wx.Dialog(
            host.frame,
            title="Download Queue Order",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 510, 320))
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(wx.StaticText(self.dialog, label="&Waiting downloads:"), 0, wx.ALL, 8)
        self.rows = wx.ListBox(self.dialog, name="Waiting downloads")
        self.rows.SetHelpText(
            "Waiting downloads in start order. Alt+F moves the selected download to the front. "
            "Downloads already in progress are not interrupted."
        )
        layout.Add(self.rows, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.move_buttons = []
        for title, action in _MOVES:
            button = wx.Button(self.dialog, label=title)
            button.SetHelpText(
                "Move the selected waiting download earlier, later, or to the front. "
                "An active download keeps running."
            )
            button.Bind(wx.EVT_BUTTON, lambda _event, move=action: self._move(move))
            buttons.Add(button, 0, wx.RIGHT, 5)
            self.move_buttons.append(button)
        refresh = wx.Button(self.dialog, label="&Refresh")
        refresh.SetHelpText("Update the list to see which downloads are still waiting.")
        refresh.Bind(wx.EVT_BUTTON, lambda _event: self._refresh())
        buttons.Add(refresh, 0, wx.RIGHT, 5)
        close = wx.Button(self.dialog, wx.ID_CANCEL, "Close")
        close.SetHelpText("Return to QUILL Cast. Your changes to the queue stay in effect.")
        apply_modal_ids(self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        bind_close_button(self.dialog, close, modeless=False)
        buttons.Add(close)
        layout.Add(buttons, 0, wx.ALL | wx.EXPAND, 8)
        self.rows.Bind(wx.EVT_CONTEXT_MENU, self._context_menu)
        self.rows.Bind(wx.EVT_LISTBOX, lambda _event: self._enable_actions())
        self.dialog.SetSizer(layout)
        self.dialog.CentreOnParent()
        self._ids: list[str] = []
        self._refresh()
        self.rows.SetFocus()

    def show(self) -> None:
        show_modal_dialog(self.dialog, "Download Queue Order", announce=self.host._announce)

    def _title(self, item: Any) -> str:
        show = self.host._podcast_library.find_show(item.show_id)
        if show is None:
            return item.destination.stem
        found = next((ep for ep in show.episodes if ep.guid == item.episode_guid), None)
        return f"{found.title}, {show.title}" if found is not None else item.destination.stem

    def _selected(self) -> str | None:
        cursor = self.rows.GetSelection()
        return self._ids[cursor] if 0 <= cursor < len(self._ids) else None

    def _refresh(self, selected: str | None = None) -> None:
        selected = selected or self._selected()
        entries = self.queue.waiting_items()
        self._ids = [entry.item_id for entry in entries]
        self.rows.Set([
            f"{i} of {len(entries)}, {self._title(entry)}" for i, entry in enumerate(entries, 1)
        ])
        if self._ids:
            self.rows.SetSelection(self._ids.index(selected) if selected in self._ids else 0)
        self._enable_actions()

    def _enable_actions(self) -> None:
        cursor = self.rows.GetSelection()
        for button, enabled in zip(
            self.move_buttons,
            (cursor > 0, 0 <= cursor < len(self._ids) - 1, cursor > 0),
            strict=True,
        ):
            button.Enable(enabled)

    def _move(self, action: str) -> None:
        item_id = self._selected()
        if item_id is None:
            self.host._announce("No waiting download is selected.")
            return
        item = self.queue.get(item_id)
        moved = self.queue.prioritize_waiting(item_id, action)
        self._refresh(item_id)
        self.rows.SetFocus()
        if moved is None:
            self.host._announce("That download is no longer waiting. The list was refreshed.")
        else:
            position, total = moved
            title = self._title(item) if item is not None else "Download"
            self.host._announce(f"{title}, {position} of {total} waiting.")

    def _context_menu(self, _event: Any) -> None:
        if self._selected() is None:
            return
        menu = wx.Menu()
        try:
            for (title, action), button in zip(_MOVES, self.move_buttons, strict=True):
                row = menu.Append(wx.ID_ANY, title)
                row.Enable(button.IsEnabled())
                menu.Bind(wx.EVT_MENU, lambda _e, move=action: self._move(move), row)
            self.rows.PopupMenu(menu)
        finally:
            menu.Destroy()
