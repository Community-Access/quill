"""Native in-place Inbox tree and filter, independent of filing."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from quill.core.podcasts.inbox_browse import filter_pairs, plan

if TYPE_CHECKING:
    from collections.abc import Iterable

    from quill.core.podcasts.inbox_browse import EpisodePair


def install_filter(host: Any, parent: Any, column: Any, wx: Any) -> None:
    """Do not add any native children to the main pane until Inbox is visible."""
    host._inbox_filter_parent = (parent, column, wx)

    def frame_visibility(event: Any) -> None:
        event.Skip()
        if event.IsShown() and getattr(host, "_current_place", "") == "inbox":
            wx.CallAfter(show_filter, host, True)

    host.frame.Bind(wx.EVT_SHOW, frame_visibility)


def add_filter(host: Any, parent: Any, column: Any, wx: Any) -> None:
    # No access key, by GATE-14's last resort. Alt+F is Add to Favorites (family
    # rule 3: that button is in every place and far down the Tab order, while this
    # box exists only in the Inbox, one Shift+Tab above the list it filters), and
    # every other letter of "Filter episodes" is taken by the menu bar or a
    # control in the same window.
    label = wx.StaticText(parent, label="Filter episodes:")
    field = wx.TextCtrl(parent)
    field.SetName("Filter episodes")
    field.SetHelpText("Filter Inbox by episode title or podcast name. Clear to show all episodes.")
    host._inbox_filter_widgets = (label, field)
    column.Insert(0, label, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 4)
    column.Insert(1, field, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 4)
    parent.Layout()

    def change(_event: Any) -> None:
        previous = getattr(host, "_inbox_filter_timer", None)
        if previous is not None:
            previous.Stop()

        def update() -> None:
            if (
                not getattr(host, "_cast_closed", False)
                and not getattr(host, "_cast_closing", False)
                and host._current_place == "inbox"
            ):
                host._place_opened_inbox_folder = ""
                host._refresh_place(keep=True)

        host._inbox_filter_timer = wx.CallLater(180, update)

    field.Bind(wx.EVT_TEXT, change)


def show_filter(host: Any, visible: bool) -> None:
    build = getattr(host, "_inbox_filter_parent", None)
    if build is None:
        return
    visible = visible and host.frame.IsShown() and host._current_place == "inbox"
    widgets = getattr(host, "_inbox_filter_widgets", ())
    if not widgets:
        if visible:
            add_filter(host, *build)
        return
    if widgets[0].IsShown() != visible:
        for widget in widgets:
            widget.Show(visible)
        widgets[0].GetParent().Layout()


def query(host: Any) -> str:
    widgets = getattr(host, "_inbox_filter_widgets", ())
    return widgets[1].GetValue() if widgets else ""


def has_folder_view(library: Any) -> bool:
    return bool(library.extra_settings.get("cast_show_inbox_folders") and library.inbox_folders)


def add_view_menu_item(host: Any, menu: Any, wx: Any) -> None:
    item_id = wx.NewIdRef()
    menu.AppendCheckItem(item_id, "Inbox Folder &Mode")

    def sync(event: Any) -> None:
        event.Check(bool(host._podcast_library.extra_settings.get("cast_show_inbox_folders")))

    def toggle(event: Any) -> None:
        host._podcast_library.extra_settings["cast_show_inbox_folders"] = event.IsChecked()
        host._save_podcast_library()
        if host._current_place == "inbox":
            host._place_opened_inbox_folder = ""
            host._refresh_place(keep=True)

    host.frame.Bind(wx.EVT_UPDATE_UI, sync, id=item_id)
    host.frame.Bind(wx.EVT_MENU, toggle, id=item_id)
    host._keep_menu_ids(item_id)


def fill(
    host: Any, pairs: Iterable[EpisodePair], *, keep: Any = None, prepared: bool = False
) -> None:
    library = host._podcast_library
    pane = host._content
    term = query(host)
    from quill.core.podcasts import archive_arrange

    matches = list(
        archive_arrange.pairs(library, "inbox", pairs if prepared else filter_pairs(pairs, term))
    )
    if not has_folder_view(library):
        pane.show(pane.LIST)
        host._fill_episodes_from_pairs(matches)
        return
    pane.show(pane.TREE)
    tree = host._shows_tree
    episodes, children = plan(library, matches, matching_only=bool(term.strip()))
    root = tree.GetRootItem()
    expanded: set[str] = set()
    if root.IsOk():
        todo = [root]
        while todo:
            item = todo.pop()
            data = tree.GetItemData(item)
            if data and data[0] == "inbox_browse_folder" and tree.IsExpanded(item):
                expanded.add(data[1])
            child, cookie = tree.GetFirstChild(item)
            while child.IsOk():
                todo.append(child)
                child, cookie = tree.GetNextChild(item, cookie)
    selected = None
    first = None
    tree.Freeze()
    try:
        tree.DeleteAllItems()
        root = tree.AddRoot("Inbox")
        pending: list[tuple[Any, str | None]] = [(root, None)]
        while pending:
            parent, folder_id = pending.pop()
            nested = []
            for key, label in children.get(folder_id, []):
                if not archive_arrange.showing_hidden(
                    library, "inbox"
                ) and f"inbox_browse_folder:{key}" in archive_arrange.hidden(library, "inbox"):
                    continue
                item = tree.AppendItem(parent, label)
                data = ("inbox_browse_folder", key)
                tree.SetItemData(item, data)
                nested.append((item, key))
                first = first or item
                if data == keep:
                    selected = item
            pending.extend(reversed(nested))
            for show, episode in episodes.get(folder_id, []):
                item = tree.AppendItem(parent, f"{episode.title} -- {show.title}")
                data = ("episode", f"{show.id}\x00{episode.guid}")
                tree.SetItemData(item, data)
                first = first or item
                if data == keep:
                    selected = item
            if folder_id is not None and (folder_id in expanded or term.strip()):
                tree.Expand(parent)
        if first is None:
            label = "No matching Inbox episodes" if term.strip() else "Inbox is empty"
            first = tree.AppendItem(root, label)
        tree.SelectItem(selected or first)
        if selected is not None:
            tree.EnsureVisible(selected)
    finally:
        tree.Thaw()
