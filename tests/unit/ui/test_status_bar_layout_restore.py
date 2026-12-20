"""Status Bar Layout: Restore Defaults is an editable draft (#4522).

Restore Defaults used to set a hidden flag without touching the list, so any
reorder or hide the user made afterwards was discarded on OK in favour of the
factory layout. Now the button shows the defaults in the list, and OK saves
exactly what is shown; Cancel still leaves the saved layout alone.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from quill.core.settings import Settings
from quill.ui.main_frame import MainFrame


def _click(wx: Any, button: Any) -> None:
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


def _button(wx: Any, dialog: Any, label: str) -> Any:
    for child in dialog.GetChildren():
        if isinstance(child, wx.Button) and child.GetLabel() == label:
            return child
    raise AssertionError(f"no {label} button")


def _chooser(wx: Any, dialog: Any) -> Any:
    for child in dialog.GetChildren():
        if isinstance(child, wx.CheckListBox):
            return child
    raise AssertionError("no chooser")


def _run(
    monkeypatch: pytest.MonkeyPatch, script: Callable[[Any, Any], int]
) -> tuple[MainFrame, list[Settings], list[str]]:
    import wx

    frame = MainFrame.__new__(MainFrame)
    frame._wx = wx
    frame.frame = wx.Frame(None)
    frame.settings = Settings()
    frame.settings.status_bar_order = list(reversed(Settings().status_bar_order))
    frame.settings.status_bar_hidden = []
    statuses: list[str] = []
    saved: list[Settings] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]
    frame._apply_statusbar_layout = lambda: None  # type: ignore[method-assign]
    frame._show_modal_dialog = lambda dialog, _title: script(wx, dialog)  # type: ignore[method-assign]
    monkeypatch.setattr("quill.ui.main_frame_statusbar.save_settings", saved.append)
    try:
        frame.open_status_bar_settings()
    finally:
        frame.frame.Destroy()
    return frame, saved, statuses


def test_moves_after_restore_defaults_are_kept(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    defaults = Settings()

    def script(wx: Any, dialog: Any) -> int:
        _click(wx, _button(wx, dialog, "Restore Defaults"))
        chooser = _chooser(wx, dialog)
        # The list now shows the defaults, as a draft.
        assert [chooser.GetString(i) for i in range(chooser.GetCount())][0].startswith(
            MainFrame._STATUS_BAR_LABELS.get(defaults.status_bar_order[0], "")
        )
        chooser.SetSelection(1)
        _click(wx, _button(wx, dialog, "Move Up"))
        chooser.Check(0, False)
        return wx.ID_OK

    frame, saved, statuses = _run(monkeypatch, script)
    expected = list(defaults.status_bar_order)
    expected[0], expected[1] = expected[1], expected[0]
    assert frame.settings.status_bar_order == expected
    assert expected[0] in frame.settings.status_bar_hidden
    assert saved
    assert "Status bar defaults restored. Press OK to keep them." in statuses


def test_restore_defaults_then_ok_saves_the_defaults(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def script(wx: Any, dialog: Any) -> int:
        _click(wx, _button(wx, dialog, "Restore Defaults"))
        return wx.ID_OK

    frame, _saved, _statuses = _run(monkeypatch, script)
    defaults = Settings()
    assert frame.settings.status_bar_order == defaults.status_bar_order
    assert frame.settings.status_bar_hidden == [
        item for item in defaults.status_bar_order if item in defaults.status_bar_hidden
    ]


def test_cancel_after_restore_defaults_keeps_the_original_layout(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def script(wx: Any, dialog: Any) -> int:
        _click(wx, _button(wx, dialog, "Restore Defaults"))
        return wx.ID_CANCEL

    frame, saved, _statuses = _run(monkeypatch, script)
    assert frame.settings.status_bar_order == list(reversed(Settings().status_bar_order))
    assert frame.settings.status_bar_hidden == []
    assert saved == []
