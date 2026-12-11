"""Elapsed time in Capture's status bar: shown, never spoken (missing.md, PRD)."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.said = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: window.said.append(text))
    yield window
    window._session = None
    window.frame.Close()


def _session(seconds):
    return SimpleNamespace(
        elapsed=lambda: seconds["now"], paused=False, picture_hidden=lambda: False
    )


def test_the_time_cell_appears_only_during_a_take_and_counts(capture):
    bar = capture._capture_status
    assert "time" not in [c.key for c in bar.visible_cells()]
    seconds = {"now": 192.7}
    capture._session = _session(seconds)
    capture._tick()
    assert bar._buttons["time"].GetName() == "Time, 3:12"
    seconds["now"] = 3725
    capture._tick()
    assert bar._buttons["time"].GetName() == "Time, 1:02:05"
    assert capture.said == []  # shown, never spoken


def test_a_focused_clock_is_not_rewritten_under_the_reader(capture):
    bar = capture._capture_status
    seconds = {"now": 5}
    capture._session = _session(seconds)
    capture._tick()
    button = bar._buttons["time"]
    bar.enter(capture.mode)
    button.SetFocus()
    seconds["now"] = 6
    import wx

    original = wx.Window.FindFocus
    try:
        wx.Window.FindFocus = staticmethod(lambda: button)
        capture._tick()
        assert button.GetName() == "Time, 0:05"  # held while focused
        wx.Window.FindFocus = staticmethod(lambda: capture.mode)
        capture._tick()
        assert button.GetName() == "Time, 0:06"  # current again once focus moves
    finally:
        wx.Window.FindFocus = original
