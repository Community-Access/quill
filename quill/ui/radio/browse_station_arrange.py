"""Browse tree arrangement for loaded leaf-only station buckets.

The original children are cached, not fetched or recomputed while arranging.
A bucket with subfolders, actions, or unresolved rows is left untouched.
"""

from __future__ import annotations

from quill.core.radio.arrange_station import (
    arrangeable_station_children,
    arranged_station_children,
    station_view_key,
)


def enabled(host) -> bool:
    return (
        bool(getattr(host, "_modeless", False))
        or getattr(getattr(host, "_download_host", None), "_app_sounds_id", "") == "radio"
    )


def project(host, parent, children, *, failed: bool):
    if not enabled(host):
        return children
    node_id = str((host._node_data(parent) or {}).get("node_id") or "")
    if not node_id or node_id.startswith("favorites"):
        return children
    cache = getattr(host, "_arrange_station_buckets", None)
    if cache is None:
        cache = host._arrange_station_buckets = {}
    cache.pop(node_id, None)
    if failed or not arrangeable_station_children(children):
        return children
    cache[node_id] = list(children)
    if len(cache) > 48:
        cache.pop(next(iter(cache)))
    return arranged_station_children(children, host._favorites.station_views.active)


class _Adapter:
    def __init__(self, host, parent, children):
        self.host = host
        self.parent = parent
        self.children = children
        self._all_results = [node.station for node in children]
        self._win = host._win
        self._announce = host._announce

    @property
    def _favorites(self):
        return self.host._favorites

    def _arrange_valid(self) -> bool:
        if not self.parent.IsOk():
            return False
        ident = str((self.host._node_data(self.parent) or {}).get("node_id") or "")
        return getattr(self.host, "_arrange_station_buckets", {}).get(ident) is self.children

    def _selected_station(self):
        data = self.host._node_data(self.host._tree.GetSelection()) or {}
        station = data.get("station")
        if station is None:
            return None
        key = station_view_key(station)
        return next((item for item in self._all_results if station_view_key(item) == key), None)

    def _selected_key(self):
        data = self.host._node_data(self.host._tree.GetSelection()) or {}
        return str(data.get("node_id") or "")

    def _on_favorites_changed(self):
        self.host._on_favorites_changed()

    def _render_results(self):
        tree = self.host._tree
        if not self.parent.IsOk():
            self.host._announce("The folder changed. Open it again.")
            return
        # Only a leaf-only bucket is eligible, so no loaded descendant is lost.
        self.host._add_children(self.parent, self.children, quiet=True)
        child, cookie = tree.GetFirstChild(self.parent)
        while child.IsOk():
            data = self.host._node_data(child) or {}
            if data.get("node_id") == self._results_keep:
                tree.SelectItem(child)
                tree.EnsureVisible(child)
                return
            child, cookie = tree.GetNextChild(self.parent, cookie)
        tree.SelectItem(self.parent)


def adapter(host):
    if not enabled(host):
        return None
    tree = host._tree
    node = tree.GetSelection()
    if not node.IsOk():
        return None
    data = host._node_data(node) or {}
    parent = (
        tree.GetItemParent(node)
        if data.get("station") is not None or data.get("kind") == "placeholder"
        else node
    )
    if not parent.IsOk():
        return None
    ident = str((host._node_data(parent) or {}).get("node_id") or "")
    children = getattr(host, "_arrange_station_buckets", {}).get(ident)
    if not children:
        return None
    return _Adapter(host, parent, children)


def menu(host):
    from quill.ui.radio.station_arrange_ui import arrange_action

    target = adapter(host)
    if target is None:
        host._announce(
            "Open a folder of loaded stations first. "
            "Mixed folders and unresolved results keep their directory order."
        )
        return
    wx = host._wx
    popup = wx.Menu()
    for label, verb in (
        ("Pin or Unpin in View", "pin"),
        ("Hide or Restore Station", "hide"),
        ("Show or Hide Hidden Stations", "show"),
        ("Station Display Name...", "name"),
        ("Save View...", "save"),
        ("Switch View...", "switch"),
        ("Reset View", "reset"),
    ):
        item = popup.Append(wx.ID_ANY, label)
        popup.Bind(wx.EVT_MENU, lambda _e, action=verb: arrange_action(target, action), item)
    host._tree.PopupMenu(popup)
    popup.Destroy()
