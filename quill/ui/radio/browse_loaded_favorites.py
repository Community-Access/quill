"""Extracted arrangement commands; the host owns state and widgets."""

from __future__ import annotations

from typing import Any


class BrowseLoadedFavoritesMixin:
    def _loaded_stations_under(self, node: Any) -> list[Any]:
        """The stations already loaded under *node*, in tree order.

        Only what is loaded, deliberately -- exactly like Add All to Favorites.
        A folder nobody has opened has no children to read, and fetching them to
        decide whether a context menu should carry an item would make opening a
        menu a network request.
        """
        tree = self._tree
        rows: list[Any] = []
        if not node.IsOk():
            return rows
        child, cookie = tree.GetFirstChild(node)
        while child.IsOk():
            data = self._node_data(child)
            station = data.get("station") if data else None
            if station is not None:
                rows.append(station)
            child, cookie = tree.GetNextChild(node, cookie)
        return rows

    def _favorite_folder(self, node: Any) -> None:
        """Add every loaded station under a folder to Favorites in one go.

        Only the stations already loaded into the tree are added; if the folder
        has not been opened yet, ask the listener to open it first, so a huge
        genre is not fetched-and-favorited blind.
        """
        tree = self._tree
        if not node.IsOk():
            return
        added = 0
        loaded_any = False
        child, cookie = tree.GetFirstChild(node)
        while child.IsOk():
            data = self._node_data(child)
            station = data.get("station") if data else None
            if station is not None:
                loaded_any = True
                if not self._favorites.contains(station):
                    self._favorites.add(station)
                    added += 1
            child, cookie = tree.GetNextChild(node, cookie)
        if not loaded_any:
            self._announce("Open the folder first to load its stations, then try again.")
            return
        if added:
            self._on_favorites_changed()
            self._refresh_favorites_branch()
        self._announce(
            f"Added {added} station{'' if added == 1 else 's'} to Favorites."
            if added
            else "Those stations are already in Favorites."
        )
