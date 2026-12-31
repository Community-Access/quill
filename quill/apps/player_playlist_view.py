"""Build Player playlist presentation separately from persistent playlist state."""

from __future__ import annotations

from typing import Any


def create_main_playlist(self: Any, parent: Any, sizer: Any) -> None:
    import wx

    from quill.ui.dpi import dip_size
    from quill.ui.media.playlist_view import PlaylistView

    view = PlaylistView(parent)
    if getattr(self, "_classic_start_requested", False):
        view.MoveAfterInTabOrder(self._deck)
    view.SetMinSize(dip_size(parent, -1, 110))
    view.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda e: self._play_display_row(e.GetIndex()))
    view.Bind(wx.EVT_CONTEXT_MENU, self._on_playlist_context_menu)
    self._playlist_view = view
    # Directly after Deck (before the playback transport), even when materialized later.
    children = list(sizer.GetChildren())
    deck_position = next(i for i, child in enumerate(children) if child.GetWindow() is self._deck)
    sizer.Insert(deck_position + 1, view, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
    # Up Next (player.md 10.3) goes here, after the Playlist in the Tab order.
