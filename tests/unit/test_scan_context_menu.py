from types import SimpleNamespace
from unittest.mock import Mock

from quill.apps import scan_context
from quill.apps.scan_context import ScanContext, unique_access_keys


def test_popup_rows_never_advertise_one_access_key_twice():
    labels = unique_access_keys([
        "Quick &scan and read\tF5",
        "Save scan &session...",
        "&Undo",
        "Plain row",
    ])
    assert labels == ["Quick &scan and read\tF5", "Save scan session...", "&Undo", "Plain row"]


def _context(control, selected=None):
    frame = SimpleNamespace(
        scanners=object(),
        page_list=object(),
        editor=object(),
        devices=[],
        current=None,
        commands={},
    )
    frame.scanners = SimpleNamespace(GetSelection=lambda: -1)
    context = ScanContext.__new__(ScanContext)
    context.frame = frame
    control.GetPopupMenuSelectionFromUser = Mock(return_value=selected)
    control.SetFocus = Mock()
    return context


def test_dismissed_menu_returns_focus_to_the_control_it_opened_from(wx_session_app, monkeypatch):
    import wx

    control = SimpleNamespace()
    context = _context(control, selected=wx.ID_NONE)
    monkeypatch.setattr(scan_context.wx.Window, "FindFocus", staticmethod(lambda: None))
    context.popup(control, wx.DefaultPosition)
    control.GetPopupMenuSelectionFromUser.assert_called_once()
    control.SetFocus.assert_called_once_with()


def test_dismissed_menu_leaves_focus_alone_when_it_never_moved(wx_session_app, monkeypatch):
    import wx

    control = SimpleNamespace()
    context = _context(control, selected=wx.ID_NONE)
    monkeypatch.setattr(scan_context.wx.Window, "FindFocus", staticmethod(lambda: control))
    context.popup(control, wx.DefaultPosition)
    control.SetFocus.assert_not_called()
