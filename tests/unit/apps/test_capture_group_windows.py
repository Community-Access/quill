"""Choose which windows of an app Capture records (missing.md, app groups)."""

from __future__ import annotations

import os
import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)

TITLES = ("Report - Word", "Notes - Word", "Draft - Word")


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame
    from quill.core.capture_window_group import WindowIdentity
    from quill.core.studio_capture import CaptureTarget

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.said = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: window.said.append(text))
    windows = tuple(WindowIdentity(100 + i, 42, 1.0, r"C:\Office\WINWORD.EXE") for i in range(3))
    window._targets = [
        CaptureTarget("window", "All windows from WINWORD (3 reviewed)", (0, 0, 9, 9), 100, 42)
    ]
    window._window_groups = {0: (windows, TITLES)}
    window.target.Set(["No screen", window._targets[0].label])
    window.target.SetSelection(1)
    window.mode.SetSelection(1)
    window._enable_controls()
    yield window
    window.frame.Close()


def test_choose_windows_is_offered_only_for_an_app_group(capture):
    assert capture.group_btn.IsEnabled()
    capture.target.SetSelection(0)
    capture._choose_target()
    capture._enable_controls()
    assert not capture.group_btn.IsEnabled()


def test_left_out_windows_are_not_recorded(capture, monkeypatch):
    import wx

    def answer(dialog, _title):
        dialog.recorded.SetSelection(1)  # Notes - Word
        dialog._move(dialog.recorded, include=False)
        return wx.ID_OK

    monkeypatch.setattr(capture, "_show_modal_dialog", answer)
    capture._choose_group_windows()
    assert capture.said[-1] == "Left out: Notes - Word. 2 windows recorded."
    request = capture._request()
    assert [w.hwnd for w in request.group.windows] == [100, 102]
    capture._show_selection()
    assert "Report - Word, Draft - Word (1 left out)" in capture.details.GetValue()


def test_cancel_keeps_every_window_and_the_last_one_stays(capture, monkeypatch):
    def answer(dialog, _title):
        for _ in range(2):
            dialog.recorded.SetSelection(0)
            dialog._move(dialog.recorded, include=False)
        assert not dialog.leave_out.IsEnabled()  # one window always stays recorded
        dialog._move(dialog.recorded, include=False)
        assert capture.said[-1] == "At least one window stays recorded."
        return 0  # cancelled

    monkeypatch.setattr(capture, "_show_modal_dialog", answer)
    capture._choose_group_windows()
    assert len(capture._request().group.windows) == 3


def test_another_screen_choice_records_every_window_again(capture):
    capture._group_left_out = {0, 1}
    capture._choose_target()
    assert len(capture._request().group.windows) == 3
