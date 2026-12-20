"""The Podcast Manager's folder tree keeps your place across a rebuild.

Row 45 of #4709: ``refresh_tree`` rebuilt every node with no Freeze, left
nothing selected, and let the rebuild's own selection events refill the
episode list. It now freezes, puts the selection back on the same node
(the same copy of a podcast filed in two folders), leaves the episode list
alone when that node survives, and returns focus where it was.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import wx

from quill.core.podcasts.models import PodcastFolder, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts.manager_dialog import PodcastManagerDialog
from quill.ui.podcasts.manager_lookups import item_key


@pytest.fixture
def manager(wx_session_app):
    frame = wx.Frame(None)
    tree = wx.TreeCtrl(frame)
    episodes = wx.ListCtrl(frame, style=wx.LC_REPORT)
    library = PodcastLibrary(
        shows=[
            PodcastShow(id="shared", title="Shared", folder_id="primary"),
            PodcastShow(id="other", title="Other", folder_id="primary"),
        ],
        folders=[PodcastFolder("primary", "Primary"), PodcastFolder("copied", "Copied")],
        show_folder_copies={"shared": ["copied"]},
    )
    dialog = object.__new__(PodcastManagerDialog)
    dialog._wx = wx
    dialog._tree = tree
    dialog._episodes = episodes
    dialog._library = library
    dialog._tree_item_show = {}
    dialog._tree_item_folder = {}
    dialog._status = SimpleNamespace(SetLabel=lambda _text: None)
    dialog._announce = lambda _text: None
    dialog._add_virtual_view_nodes = lambda _root: None
    dialog._apply_show_filter = lambda shows: list(shows)
    dialog._selected_show_sort_mode = lambda: "title_az"
    # The real selection handler runs; its episode-list fill is what is counted.
    selections: list[str] = []
    dialog._maybe_fill_virtual_selection = lambda: selections.append("fill") or True
    dialog._sync_episode_sort_choice = lambda: None
    tree.Bind(wx.EVT_TREE_SEL_CHANGED, dialog._on_tree_selection)
    PodcastManagerDialog.refresh_tree(dialog)
    try:
        yield dialog, selections, frame
    finally:
        frame.Destroy()
        wx_session_app.ProcessPendingEvents()


def _show_item(dialog, show_id, folder_id):
    tree = dialog._tree
    for key, value in dialog._tree_item_show.items():
        if value != show_id:
            continue
        stack = [tree.GetRootItem()]
        while stack:
            current = stack.pop()
            if item_key(current) == key:
                parent = tree.GetItemParent(current)
                if dialog._tree_item_folder.get(item_key(parent)) == folder_id:
                    return current
            child, cookie = tree.GetFirstChild(current)
            while child.IsOk():
                stack.append(child)
                child, cookie = tree.GetNextChild(current, cookie)
    raise AssertionError(f"{show_id} not in {folder_id}")


def test_refresh_keeps_the_same_copy_selected_and_the_list_untouched(manager, monkeypatch):
    dialog, selections, _frame = manager
    dialog._tree.SelectItem(_show_item(dialog, "shared", "copied"))
    selections.clear()
    frozen: list[str] = []
    monkeypatch.setattr(dialog._tree, "Freeze", lambda: frozen.append("freeze"))
    monkeypatch.setattr(dialog._tree, "Thaw", lambda: frozen.append("thaw"))

    dialog._library.shows[0].title = "Renamed"
    dialog.refresh_tree()

    assert frozen == ["freeze", "thaw"]
    selected = dialog._tree.GetSelection()
    assert selected.IsOk()
    assert dialog._tree_item_show[item_key(selected)] == "shared"
    parent = dialog._tree.GetItemParent(selected)
    assert dialog._tree_item_folder[item_key(parent)] == "copied"
    assert dialog._tree.GetItemText(selected).startswith("Renamed")
    # The rebuild's own selection events never reached the episode-list fill.
    assert selections == []


def test_selected_node_gone_runs_the_selection_handler_once(manager):
    dialog, selections, _frame = manager
    dialog._tree.SelectItem(_show_item(dialog, "other", "primary"))
    selections.clear()

    dialog._library.shows.pop()
    dialog.refresh_tree()

    assert selections == ["fill"]


def test_focus_stays_where_it_was(manager):
    dialog, _selections, frame = manager
    frame.Show()
    dialog._episodes.SetFocus()
    before = wx.Window.FindFocus()
    dialog.refresh_tree()
    assert wx.Window.FindFocus() is before
