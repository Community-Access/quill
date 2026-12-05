from types import SimpleNamespace
from unittest.mock import Mock

from quill.apps import scan_tray
from quill.apps.scan_tray import ScanTray


def _tray(monkeypatch, *, start=False, installed=True):
    frame = SimpleNamespace(
        closed=False,
        current=None,
        editor=Mock(),
        scanners=Mock(),
        page_list=Mock(),
        say=Mock(),
        Show=Mock(),
        Hide=Mock(),
    )
    tray = ScanTray.__new__(ScanTray)
    tray.frame, tray.icon, tray.last_focus = frame, None, None
    tray.minimize, tray.start = False, start
    tray.timer = Mock()
    tray.install = Mock(return_value=installed)
    restored = []
    monkeypatch.setattr(scan_tray, "restore_window", lambda win, focus: restored.append(win))
    monkeypatch.setattr(scan_tray.wx.Window, "FindFocus", staticmethod(lambda: frame.editor))
    return tray, frame, restored


def test_launch_shows_the_window_unless_start_in_tray_is_chosen(monkeypatch):
    tray, frame, _restored = _tray(monkeypatch)
    tray.launch()
    frame.Show.assert_called_once_with()
    tray.install.assert_not_called()

    tray, frame, _restored = _tray(monkeypatch, start=True)
    tray.launch()
    frame.Hide.assert_called_once_with()
    frame.Show.assert_not_called()
    assert tray.last_focus is frame.editor


def test_tray_failure_never_leaves_a_hidden_process(monkeypatch):
    tray, frame, restored = _tray(monkeypatch, start=True, installed=False)
    tray.launch()
    frame.Hide.assert_not_called()
    assert restored == [frame]
    frame.say.assert_called_once_with("Notification area unavailable. QUILL Scan is open.")


def test_repeated_activation_restores_the_same_window_and_never_hides(monkeypatch):
    tray, frame, restored = _tray(monkeypatch)
    tray.restore()
    tray.restore()
    assert restored == [frame, frame]
    frame.Hide.assert_not_called()
    frame.closed = True
    tray.restore()
    assert restored == [frame, frame]


def test_single_and_double_click_both_restore_the_window(wx_session_app):
    import wx.adv

    owner = SimpleNamespace(restore=Mock())
    icon = scan_tray.ScanIcon(owner)
    try:
        for kind in (wx.adv.wxEVT_TASKBAR_LEFT_UP, wx.adv.wxEVT_TASKBAR_LEFT_DCLICK):
            icon.ProcessEvent(wx.adv.TaskBarIconEvent(kind, icon))
    finally:
        icon.Destroy()
    assert owner.restore.call_count == 2
