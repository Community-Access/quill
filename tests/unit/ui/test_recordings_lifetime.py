"""Recordings shares the app frame, but only its page owns the refresh timer (#3812)."""

from unittest.mock import Mock

import pytest

from quill.ui.main_frame_radio import RadioMixin
from quill.ui.radio import recordings_manager_dialog as recordings

wx = pytest.importorskip("wx")


@pytest.fixture
def host(monkeypatch):
    # Exercise the normal opener and constructor. Keep files and native controls out.
    for name in (
        "BoxSizer",
        "StaticText",
        "ListCtrl",
        "Button",
        "Timer",
        "Frame",
        "Panel",
        "Dialog",
    ):
        monkeypatch.setattr(wx, name, Mock(side_effect=lambda *a, **kw: Mock()))
    monkeypatch.setattr(recordings, "dip_size", lambda *_: (760, 520))
    manager = recordings.RecordingsManagerDialog
    monkeypatch.setattr(manager, "_build_columns", Mock())
    monkeypatch.setattr(manager, "_build_surface_menu_bar", Mock())
    monkeypatch.setattr(manager, "_refresh", Mock())
    return Mock(frame=Mock(), _windows=Mock())


def _binding(window, event):
    [args] = [call.args for call in window.Bind.call_args_list if call.args[0] is event]
    return args


def _destroy(window, event_id):
    event = Mock(GetId=lambda: event_id)
    _binding(window, wx.EVT_WINDOW_DESTROY)[1](event)
    event.Skip.assert_called_once_with()


def test_embedded_recordings_dispose_only_the_owning_page(host):
    for page_id in range(20):
        page = Mock(GetTopLevelParent=lambda: host.frame, GetId=Mock(return_value=page_id))
        surface = RadioMixin.open_radio_recordings(host, embed_in=page)
        assert surface.dialog is host.frame  # child dialogs still need the top-level parent
        host.frame.Bind.assert_not_called()
        timer = surface._timer
        assert wx.Timer.call_args.args == (page,)
        _, refresh, source = _binding(page, wx.EVT_TIMER)
        assert source is timer
        timer.Start.assert_called_once_with(recordings._REFRESH_MS)
        page.Hide()
        _destroy(page, 1000)  # child control
        timer.Stop.assert_not_called()
        refresh(Mock())
        surface._refresh.assert_called_with(say_gone=True)
        _destroy(page, page_id)
        timer.Stop.assert_called_once_with()
    # A modal Close button on this page would close the entire Radio app.
    assert all(wx.ID_CANCEL not in call.args for call in wx.Button.call_args_list)


@pytest.mark.parametrize("modeless", [False, True])
def test_separate_recordings_window_keeps_its_own_close_handler(host, modeless):
    manager = recordings.RecordingsManagerDialog(
        host.frame,
        recorder=Mock(),
        settings=Mock(),
        scheduler=Mock(),
        controller=Mock(),
        windows=host._windows if modeless else None,
    )
    owner = manager.dialog
    assert wx.Timer.call_args.args == (owner,)
    assert _binding(owner, wx.EVT_TIMER)[2] is manager._timer
    assert any(wx.ID_CANCEL in call.args for call in wx.Button.call_args_list) is not modeless
    assert _binding(owner, wx.EVT_CLOSE)[1] == manager._on_close
    _destroy(owner, owner.GetId())  # direct Destroy can bypass Close
    manager._timer.Stop.assert_called_once_with()
