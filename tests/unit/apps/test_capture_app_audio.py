"""Several apps at once in Capture's Application audio list."""

from __future__ import annotations

import os
import sys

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
    window.mode.SetSelection(0)  # audio only
    window._app_rows_refreshed([app(10, "Music"), app(20, "Browser"), app(30, "Game")], {20})
    window._enable_controls()
    yield window
    window.frame.Close()


def rows(capture):
    return [
        tuple(capture.app_audio.GetItemText(r, c) for c in range(3))
        for r in range(capture.app_audio.GetItemCount())
    ]


def test_space_includes_several_apps_and_all_are_recorded(capture):
    capture.app_audio.Select(0)
    capture._toggle_app()
    capture.app_audio.Select(2)
    capture._toggle_app()
    assert rows(capture)[0][1] == "Recorded" and rows(capture)[2][1] == "Recorded"
    request = capture._request()
    assert [s.label for s in request.application_audio] == ["Music", "Game"]
    assert "Application audio: Music, Game." in capture.details.GetValue()


def test_playing_now_and_included_filters(capture):
    capture.app_filter.SetSelection(1)
    capture._fill_app_audio()
    assert rows(capture) == [("Browser", "Not recorded", "Playing")]
    capture.app_filter.SetSelection(2)
    capture._fill_app_audio()
    assert rows(capture)[0][0].startswith("No app is included yet")
    capture._toggle_app()  # the placeholder row is not an app
    assert capture._request().application_audio == ()


def test_leaving_an_app_out_under_included_keeps_its_row(capture):
    capture.app_audio.Select(1)
    capture._toggle_app()
    capture.app_filter.SetSelection(2)
    capture._fill_app_audio()
    capture._toggle_app()  # leave Browser out again
    assert rows(capture) == [("Browser", "Not recorded", "Playing")]  # still there
    assert capture._request().application_audio == ()


def test_a_refresh_keeps_the_focused_app_and_its_choice(capture):
    capture.app_audio.Select(1)
    capture._toggle_app()
    capture._app_rows_refreshed([app(30, "Game"), app(20, "Browser")], set())
    assert rows(capture) == [
        ("Browser", "Recorded", "Quiet"),
        ("Game", "Not recorded", "Quiet"),
    ]
    assert capture.app_audio.GetFirstSelected() == 0
