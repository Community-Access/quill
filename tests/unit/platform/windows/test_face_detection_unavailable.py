"""A missing Windows face detector is said, once, and is never "no face" (#3409).

Windows answers a missing ``Windows.Media.FaceAnalysis`` component with an
error code and a NULL factory rather than an exception. Calling through that
NULL raised ``ValueError``, which the face watcher did not catch, so the
watcher thread ended without a word and the camera check sat on "Starting the
camera." for as long as it was open. Every test here fakes the missing
component: no camera, no FFmpeg and no recording.
"""

from __future__ import annotations

from ctypes import c_void_p

import pytest

from quill.core.demo_camera import NO_FACE, FirstFrameGrace, Framing, FramingAnnouncer
from quill.core.demo_recording_ffmpeg import FACE_FRAME_SIZE
from quill.platform.windows import demo_media, face_detect


class _MissingComponentRuntime:
    """Windows without the face-analysis component: every factory is NULL."""

    def factory(self, _class_name, _iid):
        return c_void_p()


@pytest.fixture
def missing_component(monkeypatch):
    monkeypatch.setattr(face_detect, "_Runtime", _MissingComponentRuntime)


def test_a_null_factory_is_a_coded_unavailable_error_not_a_value_error(missing_component):
    with pytest.raises(face_detect.FaceDetectionError) as caught:
        face_detect.FaceDetector()
    assert "not available" in str(caught.value)
    assert caught.value.code == "QUILL-STUDIO-FACE-UNAVAILABLE"


def _watch(on_framing) -> demo_media.FaceWatcher:
    watcher = demo_media.FaceWatcher(on_framing, grace=FirstFrameGrace())
    watcher.start()
    width, height = FACE_FRAME_SIZE
    watcher.feed(bytes(width * height))
    watcher._thread.join(3)
    assert not watcher._thread.is_alive()
    return watcher


def test_the_watcher_reports_the_missing_component_instead_of_dying(missing_component):
    results: list[Framing] = []
    watcher = _watch(results.append)

    assert len(results) == 1
    result = results[0]
    assert result.sentence == demo_media.FACE_DETECTION_UNAVAILABLE
    assert result.final
    assert result.sentence != NO_FACE
    assert "not available" in watcher.error


def test_any_other_start_up_failure_is_the_same_actionable_state(monkeypatch):
    class Broken:
        def __init__(self) -> None:
            raise ValueError("NULL pointer access")

    monkeypatch.setattr(face_detect, "FaceDetector", Broken)
    results: list[Framing] = []
    _watch(results.append)
    assert [r.sentence for r in results] == [demo_media.FACE_DETECTION_UNAVAILABLE]


def test_a_final_state_is_spoken_at_once_even_before_any_frame_arrives():
    announcer = FramingAnnouncer(grace=FirstFrameGrace())  # no frame read at all
    gone = Framing(0, demo_media.FACE_DETECTION_UNAVAILABLE, final=True)
    assert announcer.feed(gone) == gone.sentence
    assert announcer.feed(gone) is None  # never repeated


def test_a_final_state_during_a_recording_says_what_happened_not_face_left():
    announcer = FramingAnnouncer(coarse=True)
    gone = Framing(0, demo_media.FACE_DETECTION_STOPPED, final=True)
    assert announcer.feed(gone) == demo_media.FACE_DETECTION_STOPPED


def test_no_face_is_still_held_by_the_grace_and_the_stability_count():
    announcer = FramingAnnouncer(grace=FirstFrameGrace())
    none = Framing(0, NO_FACE)
    assert [announcer.feed(none), announcer.feed(none)] == [None, None]


def test_the_capture_camera_check_shows_and_speaks_the_missing_component(
    missing_component, monkeypatch, wx_session_app, wx_call_after
):
    """The QUILL Capture entry point: Sources > Check camera framing."""
    import wx

    from quill.ui.studio_demo_camera import CameraCheckDialog

    class FakeCheck:
        """CameraCheck with the real face watcher and no FFmpeg behind it."""

        def __init__(self, _ffmpeg, _device, on_framing, *, mirrored):
            self.grace = FirstFrameGrace()
            self.watcher = demo_media.FaceWatcher(on_framing, mirrored=mirrored, grace=self.grace)

        def start(self) -> None:
            self.watcher.start()
            self.watcher._thread.join(3)

        def stop(self) -> None:
            self.watcher.stop()

        failure = ""

    monkeypatch.setattr(demo_media, "CameraCheck", FakeCheck)
    queued = []
    wx_call_after(lambda fn, *a, **k: queued.append((fn, a, k)))
    spoken: list[str] = []
    frame = wx.Frame(None)
    try:
        dialog = CameraCheckDialog(
            frame,
            "ffmpeg.exe",
            "video=Fake",
            mirrored=False,
            announce=spoken.append,
            app_name="QUILL Capture",
        )
        try:
            for fn, args, kwargs in queued:
                fn(*args, **kwargs)
            assert dialog.advice.GetValue() == demo_media.FACE_DETECTION_UNAVAILABLE
            assert spoken == [demo_media.FACE_DETECTION_UNAVAILABLE]
        finally:
            dialog._timer.Stop()
            dialog.Destroy()
    finally:
        frame.Destroy()
