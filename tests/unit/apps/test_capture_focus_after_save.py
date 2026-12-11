"""After saving, focus goes to Play; after a failed save, to the details (Capture PRD)."""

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
    monkeypatch.setattr(window, "_announce", lambda *_a, **_k: None)
    monkeypatch.setattr(window, "_capture_cue", lambda *_a, **_k: None)
    monkeypatch.setattr(
        window._task_manager,
        "submit",
        lambda _name, work, on_success, **_k: on_success(None, work()),
    )
    window.focused = []
    monkeypatch.setattr(window, "_focus_if_active", window.focused.append)
    yield window
    window._session = None
    window.frame.Close()


def _stop_with(capture, path):
    capture._session = SimpleNamespace(
        finish=lambda on_stopped: SimpleNamespace(path=str(path), sentence="Saved."),
        paused=False,
        picture_hidden=lambda: False,
    )
    capture._stop()


def test_a_saved_recording_puts_focus_on_play(capture, tmp_path):
    saved = tmp_path / "lesson.m4a"
    saved.write_bytes(b"x")
    _stop_with(capture, saved)
    assert capture.focused == [capture.play_btn] and capture.play_btn.IsEnabled()


def test_no_file_puts_focus_on_the_details_that_say_why(capture, tmp_path):
    _stop_with(capture, tmp_path / "missing.m4a")
    assert capture.focused == [capture.details]
