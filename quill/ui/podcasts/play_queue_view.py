"""Native folder presentation for the Play Queue, with a ListBox-shaped adapter."""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import queue as queue_ops
from quill.core.podcasts.queue_view import queue_view_rows
from quill.ui.podcasts.queue_catch_up import queue_keys


class TreeRows:
    def __init__(self, tree: Any, wx: Any) -> None:
        self.tree, self.wx = tree, wx
        self.items: list[Any] = []

    def __getattr__(self, attr: str) -> Any:
        return getattr(self.tree, attr)

    def visible(self, item: Any) -> bool:
        parent = self.tree.GetItemParent(item)
        while parent.IsOk() and parent != self.tree.GetRootItem():
            if not self.tree.IsExpanded(parent):
                return False
            parent = self.tree.GetItemParent(parent)
        return True

    def GetSelections(self) -> list[int]:  # noqa: N802 - ListBox adapter
        selection = self.tree.GetSelections()
        return [i for i, item in enumerate(self.items) if item in selection and self.visible(item)]

    def SetSelection(self, row: int) -> None:  # noqa: N802 - ListBox adapter
        if 0 <= row < len(self.items) and self.visible(self.items[row]):
            self.tree.SelectItem(self.items[row])
            self.tree.SetFocusedItem(self.items[row])

    def Deselect(self, row: int) -> None:  # noqa: N802 - ListBox adapter
        self.tree.SelectItem(self.items[row], False)

    def GetCount(self) -> int:  # noqa: N802 - ListBox adapter
        return len(self.items)

    def HitTest(self, position: Any) -> int:  # noqa: N802 - ListBox adapter
        item, _flags = self.tree.HitTest(position)
        return self.items.index(item) if item in self.items else self.wx.NOT_FOUND

    def GetTopItem(self) -> int:  # noqa: N802 - ListBox adapter
        item = self.tree.GetFirstVisibleItem()
        return self.items.index(item) if item in self.items else 0

    def SetFirstItem(self, row: int) -> None:  # noqa: N802 - ListBox adapter
        if 0 <= row < len(self.items) and self.visible(self.items[row]):
            self.tree.ScrollTo(self.items[row])


class QueueView:
    def __init__(self, dialog: Any, layout: Any) -> None:
        wx, window = dialog._wx, dialog.dialog
        self.dialog, self.layout, self.flat = dialog, layout, dialog._list
        self.groups: dict[int, list[int]] = {}
        self.folders: dict[str, Any] = {}
        self.collapsed: set[str] = set()
        self.filtered = False
        bar = wx.BoxSizer(wx.HORIZONTAL)
        bar.Add(wx.StaticText(window, label="&Filter episodes:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.filter = wx.TextCtrl(window, name="Filter episodes")
        self.filter.SetHelpText("Type part of an episode or podcast name. Clear it to show all.")
        bar.Add(self.filter, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        view_button = wx.Button(window, label="&View")
        view_button.SetHelpText(
            "Choose a flat list or folder tree and whether to copy podcast folders."
        )
        view_button.Bind(wx.EVT_BUTTON, lambda _event: self.open_menu(view_button))
        bar.Add(view_button)
        layout.Insert(1, bar, 0, wx.EXPAND | wx.ALL, 8)
        self.tree_label = wx.StaticText(window, label="Play Queue folders")
        self.tree = wx.TreeCtrl(
            window,
            name="Play Queue folders",
            style=wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_MULTIPLE,
        )
        self.tree.SetHelpText(
            "Left and Right open folders. Shift+F10 opens Play Queue row actions."
        )
        from quill.ui.podcasts.queue_row_context import show_dialog_menu

        self.tree.Bind(wx.EVT_CONTEXT_MENU, lambda event: show_dialog_menu(dialog, event))
        self.tree.Bind(wx.EVT_KEY_DOWN, dialog._on_list_key)
        self.filter.Bind(wx.EVT_TEXT, self._filter_changed)
        layout.Insert(3, self.tree_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        layout.Insert(4, self.tree, 1, wx.EXPAND | wx.ALL, 8)
        self.filter.MoveBeforeInTabOrder(self.flat)
        view_button.MoveAfterInTabOrder(self.filter)
        self.tree.MoveAfterInTabOrder(self.flat)
        self.adapter = TreeRows(self.tree, wx)
        self.update_visibility()

    @property
    def settings(self) -> Any:
        return self.dialog._library.settings

    def copied(self) -> bool:
        return bool(getattr(self.settings, "queue_copy_podcast_folders", False))

    def tree_active(self) -> bool:
        return self.dialog._list is self.adapter

    def update_visibility(self) -> None:
        active = (
            self.copied()
            and getattr(self.settings, "queue_use_folder_tree", True)
            and bool(self.dialog._library.folders)
        )
        self.dialog._list = self.adapter if active else self.flat
        self.layout.Show(self.flat, not active)
        self.layout.Show(self.tree_label, active)
        self.layout.Show(self.tree, active)
        self.dialog._group_choice.Enable(not self.copied())
        self.dialog.dialog.Layout()

    def flat_group(self, legacy: str) -> str:
        return "none" if self.copied() else legacy

    def match(self) -> set[int]:
        return {row.index for row in queue_view_rows(self.dialog._library, self.filter.GetValue())}

    def _refresh(self, selected: list[int]) -> None:
        self.update_visibility()
        self.dialog._reload(select_many=selected)

    def _filter_changed(self, _event: Any) -> None:
        self._refresh(self.dialog._selected_indexes())
        count = sum(index is not None for index, _label in self.dialog._rows)
        self.dialog._announce(f"{count} matching episode{'s' if count != 1 else ''}.")

    def _set(self, field: str, value: bool) -> None:
        selected = self.dialog._selected_indexes()
        if not selected and (heading := self.dialog._heading_group()) is not None:
            selected = heading[1]
        setattr(self.settings, field, value)
        self.dialog._on_library_changed()
        self._refresh(selected)
        self.dialog._announce("Folder tree." if self.tree_active() else "Flat Play Queue list.")

    def populate_menu(self, menu: Any) -> None:
        wx = self.dialog._wx
        copied = self.copied()
        choice = menu.AppendCheckItem(wx.ID_ANY, "Copy &Podcast Folder Structure")
        choice.Check(copied)
        menu.Bind(
            wx.EVT_MENU, lambda _e: self._set("queue_copy_podcast_folders", not copied), choice
        )
        menu.AppendSeparator()
        flat = menu.AppendRadioItem(wx.ID_ANY, "&Flat List")
        folders = menu.AppendRadioItem(wx.ID_ANY, "Folder &Tree")
        (folders if self.tree_active() else flat).Check(True)
        folders.Enable(copied and bool(self.dialog._library.folders))
        menu.Bind(wx.EVT_MENU, lambda _e: self._set("queue_use_folder_tree", False), flat)
        menu.Bind(wx.EVT_MENU, lambda _e: self._set("queue_use_folder_tree", True), folders)

    def open_menu(self, button: Any) -> None:
        menu = self.dialog._wx.Menu()
        try:
            self.populate_menu(menu)
            button.PopupMenu(menu)
        finally:
            menu.Destroy()

    def heading(self) -> tuple[str, list[int]] | None:
        rows = self.adapter.GetSelections()
        if len(rows) != 1 or rows[0] not in self.groups:
            return None
        return self.dialog._rows[rows[0]][1], self.groups[rows[0]]

    def fill(self) -> list[str]:
        dialog, tree = self.dialog, self.tree
        query = self.filter.GetValue()
        if not self.filtered:
            self.collapsed = {
                key for key, node in self.folders.items() if not tree.IsExpanded(node)
            }
        self.filtered = bool(query.strip())
        rows = queue_view_rows(dialog._library, query, folders=True)
        contents: dict[tuple[tuple[str, str], ...], list[int]] = {}
        for row in rows:
            for length in range(1, len(row.folders) + 1):
                contents.setdefault(row.folders[:length], []).append(row.index)
        labels: list[str] = []
        dialog._rows = []
        self.adapter.items = []
        self.groups, self.folders = {}, {}
        tree.Freeze()
        try:
            tree.DeleteAllItems()
            parents = {(): tree.AddRoot("Play Queue")}
            order = {
                folder.id: (folder.sort_order, folder.name.casefold(), folder.id)
                for folder in dialog._library.folders
            }
            for path in sorted(contents, key=lambda trail: [order[key] for key, _ in trail]):
                key, name = path[-1]
                self.groups[len(labels)] = contents[path]
                count = len(contents[path])
                label = f"{name}, {count} episode{'s' if count != 1 else ''}"
                item = tree.AppendItem(parents[path[:-1]], label)
                self.folders[key] = parents[path] = item
                labels.append(label)
                dialog._rows.append((None, name))
                self.adapter.items.append(item)
            for row in rows:
                label = dialog._slot_label(row.index)
                labels.append(label)
                dialog._rows.append((row.index, ""))
                self.adapter.items.append(tree.AppendItem(parents[row.folders], label))
            for key, node in self.folders.items():
                if self.filtered or key not in self.collapsed:
                    tree.Expand(node)
        finally:
            tree.Thaw()
        dialog._shown_keys = queue_keys(dialog._library)
        return labels


def fill_rows(self: Any) -> list[str]:
    """Draw the queue as it is now, and remember which queue that was (FUX-06)."""
    view = getattr(self, "_queue_view", None)
    if view is not None and view.tree_active():
        return view.fill()
    mode = queue_ops.GROUP_MODES[max(0, self._group_choice.GetSelection())]
    matches = None
    if view is not None:
        mode, matches = view.flat_group(mode), view.match()
    labels: list[str] = []
    self._rows: list[tuple[int | None, str]] = []
    for group_label, indices in queue_ops.group_queue_by(self._library, mode):
        if matches is not None:
            indices = [index for index in indices if index in matches]
        if not indices:
            continue
        if group_label:
            count = len(indices)
            labels.append(f"{group_label}, group, {count} episode{'' if count == 1 else 's'}")
            self._rows.append((None, group_label))
        for index in indices:
            labels.append(("    " if group_label else "") + self._slot_label(index))
            self._rows.append((index, group_label))
    self._list.Set(labels)
    self._shown_keys = queue_keys(self._library)
    return labels
