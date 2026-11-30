"""Pinned views, Inbox folders and playlists must be found again from the tree.

``TreeItemId.GetID()`` returns a fresh ``sip.voidptr`` every call, and two of
them for the same item never compare equal. The phase-4 maps were keyed by the
raw voidptr, so every ``_selected_*`` lookup missed and these views showed an
empty list (the same defect #1189 fixed for shows and folders).
"""

from __future__ import annotations

import pytest
import wx

from quill.core.podcasts.models_playlists import Playlist
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts.manager_phase4 import ManagerPhase4Mixin
from tests.wx_session import shared_wx_app


class _Host(ManagerPhase4Mixin):
    def __init__(self, tree: wx.TreeCtrl, library: PodcastLibrary) -> None:
        self._tree = tree
        self._library = library
        self.filled: list[str] = []

    def _fill_episodes_from_pairs(self, pairs, *, view_label: str) -> None:
        self.filled.append(view_label)


@pytest.fixture
def tree_host():
    shared_wx_app()
    frame = wx.Frame(None)
    tree = wx.TreeCtrl(frame)
    root = tree.AddRoot("Library")
    library = PodcastLibrary()
    library.add_playlist(Playlist(id="p1", name="Road trip"))
    host = _Host(tree, library)
    host._add_virtual_view_nodes(root)
    yield host
    frame.Destroy()


def _child_by_prefix(tree: wx.TreeCtrl, prefix: str):
    root = tree.GetRootItem()
    item, cookie = tree.GetFirstChild(root)
    while item.IsOk():
        if tree.GetItemText(item).startswith(prefix):
            return item
        item, cookie = tree.GetNextChild(root, cookie)
    raise AssertionError(f"no tree node starting {prefix!r}")


def test_selecting_a_pinned_view_node_is_recognised(tree_host) -> None:
    tree = tree_host._tree
    tree.SelectItem(_child_by_prefix(tree, "Favorites"))

    assert tree_host._selected_virtual_view() == "favorites"
    assert tree_host._maybe_fill_virtual_selection() is True
    assert tree_host.filled


def test_selecting_the_playlists_root_and_a_playlist_is_recognised(tree_host) -> None:
    tree = tree_host._tree
    parent = _child_by_prefix(tree, "Playlists")

    tree.SelectItem(parent)
    assert tree_host._selected_playlists_root() is True

    child, _cookie = tree.GetFirstChild(parent)
    tree.SelectItem(child)
    playlist = tree_host._selected_playlist()
    assert playlist is not None and playlist.id == "p1"
    assert tree_host._selected_playlists_root() is False
