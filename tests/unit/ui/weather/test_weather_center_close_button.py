"""The Weather Center's Close button closes it when it runs as a modeless frame.

A ``wx.Frame`` does not answer ``ID_CANCEL`` the way a ``wx.Dialog`` does, so a
Close button wired to nothing did nothing in the standalone apps (only Escape
or Ctrl+W worked).
"""

from __future__ import annotations

import wx

from quill.ui.weather.weather_center_dialog import WeatherCenterDialog
from quill.ui.window_menu import WindowManager
from tests.wx_session import shared_wx_app


class _Tasks:
    def submit(self, _name, _work, *, on_success=None, on_failure=None):
        return None


def _close_button(window: wx.Window) -> wx.Button:
    for child in window.GetChildren():
        if isinstance(child, wx.Button) and child.GetLabel().replace("&", "") == "Close":
            return child
        found = _close_button(child) if child.GetChildren() else None
        if found is not None:
            return found
    return None  # type: ignore[return-value]


def test_close_button_closes_the_modeless_weather_center(tmp_path) -> None:
    shared_wx_app()
    closed: list[bool] = []
    center = WeatherCenterDialog(
        None,
        data_dir=tmp_path,
        task_manager=_Tasks(),
        safe_mode=False,
        announce_cb=lambda _m: None,
        windows=WindowManager(wx),
    )
    center._win.Bind(wx.EVT_CLOSE, lambda e: (closed.append(True), e.Skip()), id=wx.ID_ANY)
    button = _close_button(center._win)
    assert button is not None
    try:
        button.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
        assert closed, "activating Close must close the modeless window"
    finally:
        if center._win:
            center._win.Destroy()
