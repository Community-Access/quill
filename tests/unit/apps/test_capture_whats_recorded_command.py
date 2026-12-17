"""Capture's What's Being Recorded? command, before and during a take."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


def app(pid, name):
    from quill.core.demo_recording import SoundSource

    return SoundSource(
        "application",
        name,
        f"app-{pid}",
        True,
        process_id=pid,
        process_name=f"{name.lower()}.exe",
        process_created=1.0,
    )


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.said = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: window.said.append(text))
    window.mode.SetSelection(0)
    window._app_rows_refreshed([app(10, "Music"), app(20, "Browser"), app(30, "Game")], set())
    for row in (0, 1, 2):
        window.app_audio.Select(row)
        window._toggle_app()
    yield window
    window.frame.Close()


def test_before_a_take_each_app_says_playing_quiet_or_not_running(capture, monkeypatch):
    import psutil

    from quill.platform.windows import quick_capture

    monkeypatch.setattr(quick_capture, "playing_process_ids", lambda: frozenset({20}))
    monkeypatch.setattr(psutil, "pid_exists", lambda pid: pid != 30)
    capture._whats_recorded()
    assert capture.said[-1] == (
        "Not recording. When you record: Browser, playing now; Music, quiet; "
        "Game, not running; screen reader out."
    )


def test_during_a_take_it_reports_the_recorder(capture):
    from quill.core.capture_whats_recorded import SourceState

    capture._session = SimpleNamespace(
        request=capture._request(),
        source_states=lambda: [SourceState("Music", "contributing"), SourceState("Game", "quiet")],
        paused=False,
    )
    try:
        capture._whats_recorded()
    finally:
        capture._session = None
    assert capture.said[-1] == "Recording: Music, contributing; Game, quiet; screen reader out."


def test_it_is_in_the_recording_menu_on_alt_shift_a(capture):
    labels = [
        item.GetItemLabel()
        for menu, _title in capture.frame.GetMenuBar().GetMenus()
        for item in menu.GetMenuItems()
    ]
    assert any(label.startswith("What's &Being Recorded?\tAlt+Shift+A") for label in labels)
