"""Keep the Podcast Manager's place across a folder-tree rebuild.

``refresh_tree`` rebuilds every node, so every native item handle changes.
Before this, a rebuild left nothing selected, repainted row by row, and (on
wxMSW) could clear the episode list through the selection-changed event the
deletion fires -- so renaming a podcast, or changing the podcast sort,
dropped a listener out of where they were.

:func:`rebuilding_tree` wraps a rebuild: it freezes the tree, records the
selected node by *what it is* (a show inside a given folder, a folder, a
pinned view, a playlist ...) rather than by handle, ignores the selection
events the rebuild itself causes, puts the selection back on the same node,
and returns keyboard focus to wherever it was. When that node is still there,
the episode list is left alone -- it already shows that node -- so only the
tree is redrawn. When it is gone, the selection handler runs once so the list
matches the empty selection, and the caller's own anchor (a neighbour after a
move or delete) takes it from there.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from quill.ui.podcasts.manager_lookups import item_key

#: Every key -> identity map the Manager's tree keeps, in lookup order.
_NODE_MAPS = (
    "_tree_item_show",
    "_tree_item_folder",
    "_tree_item_virtual",
    "_tree_item_inbox_folder",
    "_tree_item_virtual_show",
    "_tree_item_playlist",
)

NodePath = tuple[tuple[Any, ...], ...]


def _identity(dialog: Any, item: Any) -> tuple[Any, ...] | None:
    key = item_key(item)
    if key == getattr(dialog, "_tree_item_playlists_root", None):
        return ("playlists",)
    for name in _NODE_MAPS:
        value = getattr(dialog, name, {}).get(key)
        if value is not None:
            return (name, value)
    return None


def node_path(dialog: Any, item: Any) -> NodePath | None:
    """The identities from the top of the tree down to *item*, or None.

    A podcast filed in two folders appears twice; the path is what tells the
    two copies apart.
    """
    tree = dialog._tree
    root = tree.GetRootItem()
    if not item.IsOk() or not root.IsOk():
        return None
    root_key = item_key(root)
    path: list[tuple[Any, ...]] = []
    while item.IsOk() and item_key(item) != root_key:
        identity = _identity(dialog, item)
        if identity is None:
            return None
        path.append(identity)
        item = tree.GetItemParent(item)
    return tuple(reversed(path)) if path else None


def find_node(dialog: Any, path: NodePath) -> Any | None:
    """The item at *path* in the current tree, or None."""
    tree = dialog._tree
    current = tree.GetRootItem()
    for identity in path:
        if not current.IsOk():
            return None
        child, cookie = tree.GetFirstChild(current)
        while child.IsOk() and _identity(dialog, child) != identity:
            child, cookie = tree.GetNextChild(current, cookie)
        if not child.IsOk():
            return None
        current = child
    return current if current.IsOk() else None


@contextmanager
def rebuilding_tree(dialog: Any) -> Iterator[None]:
    """Freeze, rebuild, then restore the same node and the same focus."""
    tree = dialog._tree
    wx = dialog._wx
    selected = tree.GetSelection()
    path = node_path(dialog, selected) if selected.IsOk() else None
    had_selection = selected.IsOk()
    focused = wx.Window.FindFocus()
    dialog._tree_rebuilding = True
    tree.Freeze()
    restored = False
    try:
        yield
        if path is not None:
            item = find_node(dialog, path)
            if item is not None:
                tree.SelectItem(item)
                tree.EnsureVisible(item)
                restored = True
    finally:
        tree.Thaw()
        dialog._tree_rebuilding = False
    if had_selection and not restored:
        # The node is gone: the list must not keep showing it.
        dialog._on_tree_selection(None)
    if focused is not None and wx.Window.FindFocus() is not focused:
        if not focused.IsBeingDeleted():
            focused.SetFocus()
