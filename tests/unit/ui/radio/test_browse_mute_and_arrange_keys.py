"""In Browse Stations, Ctrl+Shift+O is Mute and Arrange Stations is Ctrl+Shift+F12.

Ctrl+Shift+O is Mute in every window of Quill Radio (the transport table,
``radio_main_keys``). On 2026-12-23 Browse > Arrange Stations... was put on the
same key, so the Browse window's menu advertised a key that only ever muted:
the window's own accelerator table answers before its menu bar's. Arrange
moved to Ctrl+Shift+F12, through the keymap (``radio.arrange_stations``).

These pin both halves on a real modeless Browse window, without pressing keys
(nothing machine-global): the accelerator entry for Ctrl+Shift+O dispatches
Mute, no menu row on the Browse bar claims Ctrl+Shift+O, and the Arrange row
carries Ctrl+Shift+F12 and runs Arrange.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.app_keymaps import APP_KEYMAPS  # noqa: E402
from quill.core.radio import transport_commands  # noqa: E402
from quill.core.radio.favorites import RadioFavoritesStore  # noqa: E402
from quill.ui.radio import surface_app_menu  # noqa: E402
from quill.ui.radio.browse_tree_dialog import ARRANGE_ROW, BrowseTreeDialog  # noqa: E402
from quill.ui.window_menu import WindowManager  # noqa: E402
from tests.wx_session import shared_wx_app  # noqa: E402

_CTRL_SHIFT = wx.ACCEL_CTRL | wx.ACCEL_SHIFT


class _Controller:
    def __init__(self) -> None:
        self.state = SimpleNamespace(volume_percent=100, muted=False)
        self.calls: list[str] = []

    def toggle_mute(self) -> None:
        self.calls.append("mute")


def _menu_items(menu: Any) -> list[Any]:
    found = []
    for item in menu.GetMenuItems():
        found.append(item)
        if item.GetSubMenu() is not None:
            found.extend(_menu_items(item.GetSubMenu()))
    return found


def _accel_of(item: Any) -> tuple[int, int] | None:
    accel = item.GetAccel()
    return None if accel is None else (accel.GetFlags(), accel.GetKeyCode())


@pytest.fixture
def browse(monkeypatch: pytest.MonkeyPatch) -> Any:
    shared_wx_app()
    tables: list[list[Any]] = []
    real_table = wx.AcceleratorTable

    def _recording_table(entries: Any) -> Any:
        tables.append(list(entries))
        return real_table(entries)

    monkeypatch.setattr(wx, "AcceleratorTable", _recording_table)
    controller = _Controller()
    dlg = BrowseTreeDialog(
        None,
        controller=controller,
        favorites_store=RadioFavoritesStore(),
        task_manager=SimpleNamespace(),
        safe_mode=True,  # no live source fetches during construction
        announce_cb=lambda _m: None,
        windows=WindowManager(wx),
    )
    arranged: list[str] = []
    dlg._arrange_station_bucket = lambda: arranged.append("arrange")
    try:
        yield SimpleNamespace(dlg=dlg, controller=controller, tables=tables, arranged=arranged)
    finally:
        dlg._win.Destroy()


def _fire(window: Any, command_id: int) -> None:
    event = wx.CommandEvent(wx.wxEVT_MENU, command_id)
    event.SetEventObject(window)
    window.GetEventHandler().ProcessEvent(event)


def test_ctrl_shift_o_in_browse_is_mute(browse: Any) -> None:
    assert browse.tables, "Browse installed no accelerator table"
    entries = [
        entry
        for entry in browse.tables[-1]
        if entry.GetFlags() == _CTRL_SHIFT and entry.GetKeyCode() == ord("O")
    ]
    assert len(entries) == 1, "Ctrl+Shift+O must be in Browse's table exactly once"
    _fire(browse.dlg._win, entries[0].GetCommand())
    assert browse.controller.calls == ["mute"]
    assert browse.arranged == []


def test_no_browse_menu_row_claims_ctrl_shift_o(browse: Any) -> None:
    bar = browse.dlg._win.GetMenuBar()
    claims = [
        item.GetItemLabelText()
        for index in range(bar.GetMenuCount())
        for item in _menu_items(bar.GetMenu(index))
        if _accel_of(item) == (_CTRL_SHIFT, ord("O"))
    ]
    assert claims == []


def test_arrange_stations_is_ctrl_shift_f12_and_runs_arrange(browse: Any) -> None:
    bar = browse.dlg._win.GetMenuBar()
    rows = [
        item
        for item in _menu_items(bar.GetMenu(0))
        if item.GetItemLabelText() == "Arrange Stations..."
    ]
    assert len(rows) == 1
    assert rows[0].GetItemLabel().split("\t")[1] == "Ctrl+Shift+F12"
    assert _accel_of(rows[0]) == (_CTRL_SHIFT, wx.WXK_F12)
    _fire(browse.dlg._win, rows[0].GetId())
    assert browse.arranged == ["arrange"]
    assert browse.controller.calls == []


def test_the_keymap_owns_arrange_and_keeps_it_off_mute() -> None:
    mute = transport_commands.command(transport_commands.MUTE)
    assert mute is not None and mute.key == "Ctrl+Shift+O"
    assert ARRANGE_ROW[1] == "radio.arrange_stations"
    assert APP_KEYMAPS["radio"]["radio.arrange_stations"] == "Ctrl+Shift+F12"


def test_arrange_label_follows_a_rebind() -> None:
    host = SimpleNamespace(
        keymap={"radio.arrange_stations": "Alt+Shift+F12"},
        _menu_label=lambda title, command_id: f"{title}\tAlt+Shift+F12",
    )
    assert surface_app_menu.radio_label(host, *ARRANGE_ROW) == "&Arrange Stations...\tAlt+Shift+F12"
    cleared = SimpleNamespace(keymap={"radio.arrange_stations": ""}, _menu_label=lambda t, _c: t)
    assert surface_app_menu.radio_label(cleared, *ARRANGE_ROW) == "&Arrange Stations..."
