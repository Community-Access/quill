"""Radio Favorites view menu rows."""

from __future__ import annotations

import wx


def append_favorites_view(host, view_menu):
    show_hidden_id = wx.NewIdRef()
    # Every row shows a key and a letter (the menu-accelerator gate). The View
    # menu's letters were nearly spent, hence Hidde&n, Dis&play and Vie&w.
    view_menu.Append(
        show_hidden_id,
        host._menu_label("Show or Hide Hidde&n Stations", "radio.favorites_show_hidden"),
    )
    host.frame.Bind(wx.EVT_MENU, lambda _e: host._toggle_show_hidden_favorites(), id=show_hidden_id)
    host._keep_menu_ids(show_hidden_id)
    for label, command_id, handler in (
        ("Station Dis&play Name...", "radio.favorites_display_name", host._rename_favorite_in_view),
        ("Save Favorites &View...", "radio.favorites_view_save", host._save_favorites_view),
        ("Switch Favo&rites View...", "radio.favorites_view_switch", host._switch_favorites_view),
        ("Reset Favorites Vie&w", "radio.favorites_view_reset", host._reset_favorites_view),
    ):
        ref = wx.NewIdRef()
        view_menu.Append(ref, host._menu_label(label, command_id))
        host.frame.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=ref)
        host._keep_menu_ids(ref)
