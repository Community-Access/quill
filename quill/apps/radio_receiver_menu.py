"""Radio Receiver menu row, kept out of the large menu-bar module."""

from __future__ import annotations

from typing import Any

import wx


def append_receiver_item(station_menu: Any, host: Any) -> None:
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
