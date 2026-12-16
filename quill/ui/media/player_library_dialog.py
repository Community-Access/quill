"""Browse Player's local listening history and edit saved playlists."""

from __future__ import annotations

from typing import Any

import wx

from quill.core.media.up_next_entry import UpNextEntry
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip_size


class PlayerLibraryDialog(wx.Dialog):
    def __init__(self, host: Any, category: str, *, is_playlists: bool) -> None:
        super().__init__(
            host.frame, title="Player Library", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._host, self._category = host, category
        self._playlists = is_playlists
        self._rows: list[UpNextEntry] = []
        root = wx.BoxSizer(wx.VERTICAL)
        text = (
            "Enter plays. Ctrl+N saves this Playlist. F2 renames. Delete removes a list."
            if is_playlists
            else "Enter plays the selected item. Q queues it in Up Next. Shift+Q plays it next."
        )
        root.Add(wx.StaticText(self, label=f"{category}. {text}"), 0, wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Items:"), 0, wx.LEFT | wx.RIGHT, 8)
        self._list = wx.ListBox(self, name=category)
        set_accessible_name(self._list, category)
        self._list.SetHelpText(
            "Up and Down review the list. Enter plays the selection. Escape returns to Player. "
            "In Playlists, Ctrl+N saves the current list, F2 renames and Delete removes a name. "
            "In the other lists, Q queues the item and Shift+Q puts it first."
        )
        self._list.SetMinSize(dip_size(self, 490, 220))
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_key)
        apply_listbox_activation(self._list, self._accept)
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        if is_playlists:
            new = wx.Button(self, label="&New...")
            new.SetHelpText("Save the current Playlist with its own name and play order. Ctrl+N.")
            new.Bind(wx.EVT_BUTTON, lambda _e: self._edit("new"))
            rename = wx.Button(self, label="&Rename...")
            rename.SetHelpText("Give the selected playlist a new name. F2.")
            rename.Bind(wx.EVT_BUTTON, lambda _e: self._edit("rename"))
            delete = wx.Button(self, label="&Delete...")
            delete.SetHelpText(
                "Remove a saved playlist after confirmation. The files stay on disk."
            )
            delete.Bind(wx.EVT_BUTTON, lambda _e: self._edit("delete"))
            for button in (new, rename, delete):
                buttons.Add(button, 0, wx.RIGHT, 6)
        else:
            queue = wx.Button(self, label="&Queue")
            queue.SetHelpText("Add the item to Up Next, or take it off again. Q.")
            queue.Bind(wx.EVT_BUTTON, lambda _e: self._queue(False))
            first = wx.Button(self, label="Play Ne&xt")
            first.SetHelpText("Put this item first in Up Next. Shift+Q.")
            first.Bind(wx.EVT_BUTTON, lambda _e: self._queue(True))
            buttons.Add(queue, 0, wx.RIGHT, 6)
            buttons.Add(first, 0, wx.RIGHT, 6)
            if category == "Favourites":
                remove = wx.Button(self, label="Re&move")
                remove.SetHelpText("Take this item out of Favourites. The file stays. Delete.")
                remove.Bind(wx.EVT_BUTTON, lambda _e: self._remove_favourite())
                buttons.Add(remove, 0, wx.RIGHT, 6)
        root.Add(buttons, 0, wx.LEFT | wx.RIGHT, 8)
        root.Add(self.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizerAndFit(root)
        apply_modal_ids(
            self, affirmative_id=wx.ID_OK, affirmative_label="Play", cancel_id=wx.ID_CANCEL
        )
        self.Bind(wx.EVT_BUTTON, self._accept, id=wx.ID_OK)
        self._refresh()

    def _refresh(self, key: str = "") -> None:
        self._rows = self._host._library_entries(self._category)
        labels = []
        for entry in self._rows:
            label = entry.title
            if entry.in_progress:
                from quill.core.media.player_info import spoken_duration

                label += ", " + spoken_duration(entry.position_ms)
            labels.append(label)
        empty = (
            "No playlists yet. Press Ctrl+N to save the current one."
            if self._playlists
            else f"{self._category} is empty."
        )
        self._list.Set(labels or [empty])
        self._list.SetSelection(
            next((i for i, item in enumerate(self._rows) if item.path == key), 0)
        )
        self._list.SetFocus()

    def selected(self) -> UpNextEntry | None:
        index = self._list.GetSelection()
        return self._rows[index] if 0 <= index < len(self._rows) else None

    def _accept(self, _event: Any) -> None:
        if self.selected() is None:
            self._host._announce("Choose an item first.")
            return
        self.EndModal(wx.ID_OK)

    def _on_key(self, event: Any) -> None:
        code = event.GetKeyCode()
        if event.AltDown():
            event.Skip()
        elif self._playlists and event.ControlDown() and code == ord("N"):
            self._edit("new")
        elif event.ControlDown():
            event.Skip()
        elif self._playlists and code in (wx.WXK_DELETE, wx.WXK_F2):
            self._edit("delete" if code == wx.WXK_DELETE else "rename")
        elif self._category == "Favourites" and code == wx.WXK_DELETE:
            self._remove_favourite()
        elif not self._playlists and code == ord("Q"):
            self._queue(bool(event.ShiftDown()))
        else:
            event.Skip()

    def _remove_favourite(self) -> None:
        entry = self.selected()
        if entry:
            self._host._change_favourite(entry)
            self._refresh()
        else:
            self._host._announce("There are no favourites to remove.")

    def _queue(self, next_item: bool) -> None:
        entry = self.selected()
        if entry:
            self._host._queue_library_item(self._category, entry, next_item)
        else:
            self._host._announce("Nothing to queue.")

    def _edit(self, action: str) -> None:
        entry = self.selected()
        if not entry and action != "new":
            self._host._announce("Press Ctrl+N to save the current Playlist first.")
            return
        old = entry.path if entry else ""
        lib = self._host._list_library
        try:
            if action == "delete":
                if (
                    self._host._show_message_box(
                        f"Delete the playlist {old}? The files stay on disk.",
                        "Delete Playlist",
                        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                        parent=self,
                    )
                    != wx.YES
                ):
                    return
                lib.delete(old)
                self._refresh()
                self._host._announce("Playlist deleted. The files are unchanged.")
                return
            title = "New Playlist" if action == "new" else "Rename Playlist"
            with wx.TextEntryDialog(
                self, "Playlist &name:", title, "" if action == "new" else old
            ) as picker:
                picker.SetHelpText("Type a unique playlist name. Enter saves it. Escape cancels.")
                if self._host._show_modal_dialog(picker, title) != wx.ID_OK:
                    return
                name = picker.GetValue()
            if action == "new":
                key = lib.create(name, self._host._playlist_record())
            else:
                key = lib.rename(old, name)
            self._refresh(key)
            self._host._announce("Playlist saved. Changes to the active list save automatically.")
        except ValueError as error:
            self._host._announce(str(error))
        except OSError:
            self._host._announce("Playlist could not be saved. Retry in Activity.")
