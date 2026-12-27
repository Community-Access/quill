"""Quill Inkwell: closing the window keeps it in the tray; File > Exit quits.

Until 2026-12-26 File > Exit (and the tray's Exit) went through the same close
handler as the title bar's X, which hid the window to the tray whenever "close
to tray" was on -- so Exit never exited -- and nothing took the tray icon down,
whose live ``TaskBarIcon`` kept wx's main loop and the process running.
"""

from __future__ import annotations

from pathlib import Path

import pytest

wx = pytest.importorskip("wx")


@pytest.fixture
def inkwell(quill_data_dir: Path, wx_session_app):
    from quill.apps.inkwell import QuillInkwellFrame

    frame = QuillInkwellFrame(safe_mode=True)  # no keyboard hook
    try:
        yield frame
    finally:
        frame._preference_saver.flush()
        timer = getattr(frame, "_ipc_timer", None)
        if timer is not None:
            timer.Stop()
        frame._remove_tray_icon()
        frame.frame.Destroy()


def _close(app) -> wx.CloseEvent:
    event = wx.CloseEvent(wx.wxEVT_CLOSE_WINDOW, app.frame.GetId())
    event.SetCanVeto(True)
    app._on_close(event)
    return event


def test_the_window_close_goes_to_the_tray(inkwell, monkeypatch) -> None:
    inkwell._settings.close_to_tray = True
    trayed: list[bool] = []
    monkeypatch.setattr(inkwell, "toggle_window_to_tray", lambda: trayed.append(True))
    event = _close(inkwell)
    assert event.GetVeto()
    assert trayed == [True]
    assert inkwell._tray_icon is not None


def test_exit_quits_and_takes_down_the_tray_icon(inkwell, monkeypatch) -> None:
    inkwell._settings.close_to_tray = True
    trayed: list[bool] = []
    removed: list[bool] = []
    monkeypatch.setattr(inkwell, "toggle_window_to_tray", lambda: trayed.append(True))
    monkeypatch.setattr(inkwell, "_remove_tray_icon", lambda: removed.append(True))
    inkwell._exit_requested = True
    event = _close(inkwell)
    assert not event.GetVeto()
    assert trayed == []
    assert removed == [True]
