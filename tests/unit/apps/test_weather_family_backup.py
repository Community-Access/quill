"""Quill Weather's File > Back Up Family Settings and Restore Family Settings.

The rows reach the shared family backup (quill.ui.family_backup_commands) with
Weather's own window, announcer and modal path, and Restore names Weather as the
app asking; the labels show the keys bound in APP_KEYMAPS["weather"].
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.apps.weather_family import WeatherFamilyMixin  # noqa: E402
from quill.core.app_keymaps import APP_KEYMAPS  # noqa: E402
from quill.ui import family_backup_commands as fbc  # noqa: E402


class _Host(WeatherFamilyMixin):
    def __init__(self, frame: Any = None) -> None:
        self.frame = frame
        self.said: list[str] = []
        self.kept: list[Any] = []

    def _announce(self, text: str) -> None:
        self.said.append(text)

    def _show_modal_dialog(self, _dialog: Any, _label: str) -> int:
        return wx.ID_CANCEL

    def _menu_label(self, title: str, command_id: str) -> str:
        binding = APP_KEYMAPS["weather"].get(command_id)
        return f"{title}\t{binding}" if binding else title

    def _keep_menu_ids(self, *ids: Any) -> None:
        self.kept.extend(ids)


def test_back_up_hands_the_shared_command_weathers_window_and_announcer(monkeypatch) -> None:
    calls: list[tuple[Any, dict[str, Any]]] = []
    monkeypatch.setattr(
        fbc, "back_up_family_settings", lambda parent, **kw: calls.append((parent, kw)) or "made"
    )
    host = _Host(frame="the frame")
    assert host.back_up_family_settings() == "made"
    ((parent, kwargs),) = calls
    assert parent == "the frame"
    kwargs["announce"]("Backed up.")
    assert host.said == ["Backed up."]
    assert kwargs["show_modal"] == host._show_modal_dialog


def test_restore_names_quill_weather_as_the_app_asking(monkeypatch) -> None:
    calls: list[tuple[Any, dict[str, Any]]] = []
    monkeypatch.setattr(
        fbc, "restore_family_settings", lambda parent, **kw: calls.append((parent, kw)) or None
    )
    host = _Host(frame="the frame")
    assert host.restore_family_settings() is None
    ((parent, kwargs),) = calls
    assert parent == "the frame"
    assert kwargs["app_key"] == "weather" and kwargs["app_name"] == "Quill Weather"
    assert kwargs["show_modal"] == host._show_modal_dialog


def test_restore_cancelled_in_the_chooser_writes_nothing(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: None)
    host = _Host()
    assert host.restore_family_settings() is None
    assert list(tmp_path.iterdir()) == []


def test_file_menu_rows_show_the_bound_keys_and_run_the_handlers(
    wx_session_app, monkeypatch
) -> None:
    ran: list[str] = []
    monkeypatch.setattr(_Host, "back_up_family_settings", lambda self: ran.append("backup"))
    monkeypatch.setattr(_Host, "restore_family_settings", lambda self: ran.append("restore"))
    frame = wx.Frame(None)
    try:
        host = _Host(frame)
        menu = wx.Menu()
        host._append_family_backup_rows(menu)
        labels = [menu.FindItemByPosition(i).GetItemLabel() for i in range(2)]
        assert labels == [
            "Back &Up Family Settings...\tCtrl+Shift+F10",
            "&Restore Family Settings...\tCtrl+Shift+F11",
        ]
        assert len(host.kept) == 2
        for item_id in host.kept:
            event = wx.CommandEvent(wx.wxEVT_MENU, int(item_id))
            frame.GetEventHandler().ProcessEvent(event)
        assert ran == ["backup", "restore"]
    finally:
        frame.Destroy()


def test_the_weather_keys_match_the_other_apps() -> None:
    weather = APP_KEYMAPS["weather"]
    assert weather["weather.family_backup"] == "Ctrl+Shift+F10"
    assert weather["weather.family_restore"] == "Ctrl+Shift+F11"
