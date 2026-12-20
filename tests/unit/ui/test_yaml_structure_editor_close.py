"""YAML Structure Editor: Close with staged edits asks first, and the dialog is destroyed.

#4690 row 16.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import wx

from quill.ui.main_frame import MainFrame

_YAML = "a: 1\nb: 2\n"


def _walk(window):
    for child in window.GetChildren():
        yield child
        yield from _walk(child)


def _host(parent, answers: list[int], on_show=None):
    host = MainFrame.__new__(MainFrame)
    host._wx = wx
    host.frame = parent
    host.editor = SimpleNamespace(GetValue=lambda: _YAML)
    shown: list[object] = []
    asked: list[str] = []

    def modal(dialog, _title):
        shown.append(dialog)
        if on_show:
            on_show(dialog, len(shown))
        return wx.ID_CANCEL

    host._show_modal_dialog = modal
    host._show_message_box = lambda msg, title, style=None, parent=None: (
        asked.append(msg) or answers.pop(0)
    )
    host._shown, host._asked = shown, asked
    return host


def _delete_first_node(dialog, count: int) -> None:
    if count != 1:
        return
    button = next(c for c in _walk(dialog) if isinstance(c, wx.Button) and c.GetLabel() == "Delete")
    button.Command(wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId()))


def test_close_without_changes_does_not_ask_and_destroys(
    wx_session_app, monkeypatch: pytest.MonkeyPatch
) -> None:
    destroyed: list[bool] = []
    original = wx.Dialog.Destroy
    monkeypatch.setattr(wx.Dialog, "Destroy", lambda self: destroyed.append(True) or original(self))
    parent = wx.Frame(None)
    host = _host(parent, [])
    assert MainFrame._show_yaml_structure_editor(host) is None
    assert host._asked == []
    assert destroyed == [True]
    parent.Destroy()


@pytest.mark.parametrize(("answer", "expected_shows"), [(wx.NO, 2), (wx.YES, 1)])
def test_close_with_staged_changes_asks(wx_session_app, answer: int, expected_shows: int) -> None:
    parent = wx.Frame(None)
    # The first answer confirms the Delete itself; the second answers Close.
    host = _host(parent, [wx.YES, answer, wx.YES], on_show=_delete_first_node)
    result = MainFrame._show_yaml_structure_editor(host)
    assert len(host._asked) >= 2
    assert len(host._shown) == expected_shows
    assert result is None
    parent.Destroy()
