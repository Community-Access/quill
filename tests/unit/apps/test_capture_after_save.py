"""Edit in Studio and Record again after a save (Capture PRD, step 6)."""

from __future__ import annotations

import os
import sys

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
    window.frame.Close()


def test_nothing_to_edit_before_a_save(capture):
    capture._enable_controls()
    assert not capture.studio_btn.IsEnabled()
    assert not capture.again_btn.IsEnabled()


def test_edit_in_studio_opens_the_saved_file(capture, tmp_path, monkeypatch):
    from quill.core import app_launcher

    saved = tmp_path / "Capture 1.m4a"
    saved.write_bytes(b"x")
    capture._path = saved
    capture._enable_controls()
    assert capture.studio_btn.IsEnabled()
    launched = []
    monkeypatch.setattr(
        app_launcher,
        "launch_app",
        lambda key, extra_args=(): launched.append((key, extra_args)) or True,
    )
    capture._edit_in_studio()
    assert launched == [("studio", ("--open", str(saved)))]
    assert capture.said[-1] == "Opening Capture 1.m4a in QUILL Studio."


def test_without_studio_it_says_where_to_get_it(capture, tmp_path, monkeypatch):
    from quill.core import app_launcher

    capture._path = tmp_path / "take.m4a"
    capture._path.write_bytes(b"x")
    monkeypatch.setattr(app_launcher, "launch_app", lambda *_a, **_k: False)
    capture._edit_in_studio()
    assert "QUILL Studio is not installed" in capture.details.GetValue()


def test_a_rehearsal_is_played_not_sent_to_studio(capture, tmp_path):
    rehearsal = tmp_path / "rehearsal-1"
    rehearsal.mkdir()
    capture._last_rehearsal = rehearsal
    capture._path = rehearsal / "take.m4a"
    capture._enable_controls()
    assert capture.play_btn.IsEnabled()
    assert not capture.studio_btn.IsEnabled()


def test_record_again_starts_another_take(capture, tmp_path, monkeypatch):
    started = []
    monkeypatch.setattr(capture, "_start", lambda rehearsal=False: started.append(rehearsal))
    capture._record_again()
    assert started == [False]


def test_both_are_in_the_file_menu(capture):
    titles = [
        item.GetItemLabelText() for item in capture.frame.GetMenuBar().GetMenu(0).GetMenuItems()
    ]
    assert "Edit last file in Studio" in titles
    assert "Record again" in titles
