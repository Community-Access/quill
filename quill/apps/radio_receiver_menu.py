"""Radio Receiver menu row, kept out of the large menu-bar module."""

from __future__ import annotations

from typing import Any

import wx


def append_receiver_item(station_menu: Any, host: Any) -> tuple[Any, Any, Any]:
    """Add the three rows and return their ids so the caller can keep them."""
    from quill.ui.pinned_playback_ui import open_pinned_playback
    from quill.ui.radio.live_moment_commands import mark_live_moment
    from quill.ui.radio.receiver_dialog import open_radio_receiver_dialog

    receiver_id = wx.NewIdRef()
    station_menu.Append(
        receiver_id,
        host._menu_label("&Radio Receivers...", "radio.receivers"),
    )
    host.frame.Bind(
        wx.EVT_MENU,
        lambda _event: open_radio_receiver_dialog(
            host.frame,
            host._task_manager,
            host._announce,
        ),
        id=receiver_id,
    )
    pinned_id = wx.NewIdRef()
    station_menu.Append(
        pinned_id,
        host._menu_label("Pinned &Listening...", "radio.pinned_playback"),
    )
    host.frame.Bind(
        wx.EVT_MENU,
        lambda _event: open_pinned_playback(host.frame, announce=host._announce),
        id=pinned_id,
    )
    moment_id = wx.NewIdRef()
    station_menu.Append(
        moment_id,
        host._menu_label("Mark &Live Moment", "radio.mark_live_moment"),
    )
    host.frame.Bind(
        wx.EVT_MENU,
        lambda _event: mark_live_moment(host),
        id=moment_id,
    )
    return receiver_id, pinned_id, moment_id
