"""Cast and Radio require a positive answer to the shared permission prompt."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.ui import quillin_ui_bridge
from quill.ui.app_quillins import QuillinsAppMixin


def _host(answer, *, on_ui=True, dispatch=None):
    dialog = Mock()
    wx = SimpleNamespace(
        MessageDialog=Mock(return_value=dialog),
        IsMainThread=lambda: on_ui,
        CallAfter=dispatch,
        YES_NO=1,
        NO_DEFAULT=2,
        ICON_QUESTION=4,
        CANCEL=8,
        ID_YES=11,
        ID_NO=12,
        ID_CANCEL=13,
        ID_CLOSE=14,
    )
    host = QuillinsAppMixin()
    host.frame = object()
    host._wx = wx

    def show(window, title):
        assert window is dialog and title == "Quillin Permission Request"
        if answer == "escape":
            return window.SetEscapeId.call_args.args[0]
        return getattr(wx, answer, None)

    host._show_modal_dialog = show
    return host, dialog


@pytest.mark.parametrize(
    "answer", ["ID_YES", "ID_NO", "ID_CANCEL", "ID_CLOSE", "escape", "unknown"]
)
def test_only_the_yes_button_can_authorize_a_request(answer):
    host, dialog = _host(answer)
    assert host._quillin_consent("sample", "Example action") is (answer == "ID_YES")
    wx = host._wx
    style = wx.MessageDialog.call_args.args[3]
    assert style & wx.NO_DEFAULT and style & wx.CANCEL
    dialog.SetAffirmativeId.assert_called_once_with(wx.ID_YES)
    dialog.SetEscapeId.assert_called_once_with(wx.ID_NO)
    dialog.Destroy.assert_called_once()


def test_timeout_does_not_show_a_late_prompt_or_grant_consent(monkeypatch):
    pending = []
    host, _ = _host("ID_YES", on_ui=False, dispatch=pending.append)
    monkeypatch.setattr(quillin_ui_bridge, "UI_DIALOG_TIMEOUT", 0)
    assert not host._quillin_consent("sample", "Example action")
    pending.pop()()
    host._wx.MessageDialog.assert_not_called()


def test_worker_without_a_dispatcher_denies_without_showing_a_dialog():
    host, _ = _host("ID_YES", on_ui=False)
    assert not host._quillin_consent("sample", "Example action")
    host._wx.MessageDialog.assert_not_called()


def test_worker_request_is_answered_on_the_ui_thread():
    def dispatch(callback):
        host._wx.IsMainThread = lambda: True
        callback()

    host, dialog = _host("ID_YES", on_ui=False, dispatch=dispatch)
    assert host._quillin_consent("sample", "Example action")
    host._wx.MessageDialog.assert_called_once()
    dialog.Destroy.assert_called_once()
