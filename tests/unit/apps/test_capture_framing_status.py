"""The camera framing result stays in the status bar (Capture PRD, Face in View)."""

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
    from quill.core.capture_devices import CaptureDevice
    from quill.core.speech import ffmpeg
    from quill.ui import studio_demo_camera

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.said = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: window.said.append(text))
    window._device_inventory = [
        CaptureDevice("camera", "@cam1", "Surface Camera"),
        CaptureDevice("camera", "@cam2", "Logitech C920"),
    ]
    window._apply_device_visibility()
    window.mode.SetSelection(1)  # a mode with video
    window.camera.SetSelection(1)

    class _Dialog:
        def __init__(self, *_a, mirrored=False, **_k):
            self.mirrored = mirrored
            self.advice = SimpleNamespace(GetValue=lambda: "Your face is centred.")

        def Destroy(self):
            pass

    monkeypatch.setattr(studio_demo_camera, "CameraCheckDialog", _Dialog)
    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: "ffmpeg.exe")
    monkeypatch.setattr(window, "_show_modal_dialog", lambda dialog, title: 0)
    yield window
    window.frame.Close()


def test_the_result_shows_in_sources_and_can_be_heard_again(capture):
    capture._camera_check()
    sources = capture._source_status()
    assert sources.endswith("camera Logitech C920; framing: Your face is centred")
    cell = next(c for c in capture._capture_status._cells if c.key == "source")
    rows = dict(cell.menu())
    rows["Say the framing result again"]()
    assert capture.said[-1] == "Last framing check: Your face is centred."


def test_another_camera_does_not_inherit_the_result(capture):
    capture._camera_check()
    capture.camera.SetSelection(2)
    assert "framing" not in capture._source_status()
    cell = next(c for c in capture._capture_status._cells if c.key == "source")
    assert "Say the framing result again" not in dict(cell.menu())
