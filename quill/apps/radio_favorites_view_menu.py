"""Radio Favorites view menu rows."""

from __future__ import annotations

import wx


def append_favorites_view(host, view_menu):
    show_hidden_id = wx.NewIdRef()
    view_menu.Append(show_hidden_id, "Show or Hide Hidden Stations")
    host.frame.Bind(wx.EVT_MENU, lambda _e: host._toggle_show_hidden_favorites(), id=show_hidden_id)
    host._keep_menu_ids(show_hidden_id)
    for label, handler in (
        ("Station Display Name...", host._rename_favorite_in_view),
        ("Save Favorites View...", host._save_favorites_view),
        ("Switch Favorites View...", host._switch_favorites_view),
        ("Reset Favorites View", host._reset_favorites_view),
    ):
        ref = wx.NewIdRef()
        view_menu.Append(ref, label)
        host.frame.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=ref)
        host._keep_menu_ids(ref)
