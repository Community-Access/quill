"""One Reset to Factory Defaults refreshes every Customize Menus tab."""

from __future__ import annotations

from typing import Any

from quill.core.menu_customization import TOP_MENU_DEFS, MenuCustomization
from quill.ui.main_frame_menu_editor import MenuEditorMixin


class _Host(MenuEditorMixin):
    def __init__(self, wx: Any) -> None:
        self._wx = wx
        self.status: list[str] = []

    def _set_status(self, text: str) -> None:
        self.status.append(text)


def _click(wx: Any, button: Any) -> None:
    button.Command(wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId()))


def test_reset_refreshes_top_level_and_menu_items_tabs(wx_session_app: Any) -> None:
    import wx

    keys = [key for key, _ in TOP_MENU_DEFS]
    labels = dict(TOP_MENU_DEFS)
    items = {"file": [("file.save", "Save"), ("file.open", "Open")]}
    working = MenuCustomization()
    working.rename_top("file", "Papers")
    working.rename_item("file.save", "Keep")

    frame = wx.Frame(None)
    try:
        host = _Host(wx)
        top = wx.Panel(frame)
        pane = wx.Panel(frame)
        listeners: list[Any] = []
        host._build_top_menu_editor_tab(top, wx, working, keys, labels, frame, listeners)
        host._build_menu_items_editor_tab(pane, wx, working, keys, labels, items, frame, listeners)
        top_list = top.FindWindowByName("Top-level menus")
        item_list = pane.FindWindowByName("Menu items")
        assert top_list.GetString(0) == "Papers"
        assert item_list.GetString(0) == "Keep"

        reset = top.FindWindowByLabel("Reset to &Factory Defaults")
        _click(wx, reset)

        assert top_list.GetString(0) == "File"
        assert item_list.GetString(0) == "Save"
        assert not working.is_customized()
        assert host.status[-1].startswith("Menus reset to factory defaults")
    finally:
        frame.Destroy()
