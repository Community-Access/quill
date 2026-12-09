"""One still from a camera, with time limits on every step (issue #2285).

A fake camera throughout: nothing here opens a real one.
"""

from __future__ import annotations

import threading

import pytest

from quill.core import camera_snapshot as cs


class FakeCamera:
    """An opened camera: hands over *pictures* in turn, then the last one again."""

    def __init__(self, pictures=(b"JPEG-1",), *, stuck: threading.Event | None = None):
        self.pictures = list(pictures)
        self.stuck = stuck
        self.reads = 0
        self.closed = 0

    def still(self):
        self.reads += 1
        if self.stuck is not None:
            self.stuck.wait(5)
        if not self.pictures:
            return None
        return self.pictures.pop(0) if len(self.pictures) > 1 else self.pictures[0]

    def close(self):
        self.closed += 1


def test_a_picture_is_taken_and_the_camera_is_turned_off():
    camera = FakeCamera([b"the letter"])
    opened = []
    picture = cs.take_still(lambda: camera, on_open=lambda: opened.append(1), hold_seconds=0)
    assert picture == b"the letter"
    assert opened == [1]  # the capture cue's moment
    assert camera.closed == 1


def test_the_hold_reads_and_drops_pictures_until_it_ends():
    camera = FakeCamera([b"a", b"b", b"c", b"last"])
    assert cs.take_still(lambda: camera, hold_seconds=0.35) == b"last"
    assert camera.reads >= 3 and camera.closed == 1


def test_a_camera_that_will_not_start_says_why_in_the_callers_words():
    with pytest.raises(cs.CameraNotStarted) as caught:
        cs.take_still(lambda: None, not_started=lambda: "Integrated Webcam is in use.")
    assert caught.value.args[0] == "Integrated Webcam is in use."


def test_a_driver_error_while_opening_is_a_camera_that_did_not_start():
    def broken():
        raise OSError("device lost")

    with pytest.raises(cs.CameraNotStarted) as caught:
        cs.take_still(broken, name="Document Camera")
    assert caught.value.args[0] == "Document Camera could not be started."


def test_opening_that_hangs_times_out_and_the_camera_is_closed_when_it_arrives():
    release = threading.Event()
    camera = FakeCamera()

    def slow_open():
        release.wait(5)
        return camera

    with pytest.raises(cs.CameraOpenTimeout) as caught:
        cs.take_still(slow_open, name="Integrated Webcam", open_seconds=0.05)
    assert caught.value.args[0].startswith("Integrated Webcam did not start within 0 seconds.")
    assert "Nothing was taken" in caught.value.args[0]
    assert camera.closed == 0  # still opening
    release.set()
    for _ in range(100):
        if camera.closed:
            break
        threading.Event().wait(0.02)
    assert camera.closed == 1  # turned off as soon as the driver let go


def test_a_camera_that_opens_and_sends_nothing_in_time_times_out():
    stuck = threading.Event()
    camera = FakeCamera(stuck=stuck)
    with pytest.raises(cs.CameraCaptureTimeout) as caught:
        cs.take_still(lambda: camera, hold_seconds=0, capture_seconds=0.05)
    assert "came on but gave no picture" in caught.value.args[0]
    stuck.set()
    for _ in range(100):
        if camera.closed:
            break
        threading.Event().wait(0.02)
    assert camera.closed == 1


def test_a_camera_that_answers_with_no_picture_says_so():
    camera = FakeCamera(pictures=())
    with pytest.raises(cs.CameraNoPicture):
        cs.take_still(lambda: camera, hold_seconds=0)
    assert camera.closed == 1


def test_a_camera_that_fails_while_reading_is_closed_and_said_plainly():
    class Failing(FakeCamera):
        def still(self):
            raise RuntimeError("driver")

    camera = Failing()
    with pytest.raises(cs.CameraNoPicture) as caught:
        cs.take_still(lambda: camera, name="Integrated Webcam", hold_seconds=0)
    assert caught.value.args[0] == "Integrated Webcam stopped sending pictures. Nothing was taken."
    assert camera.closed == 1


def test_every_failure_is_one_coded_family():
    for error in (
        cs.CameraNotStarted,
        cs.CameraOpenTimeout,
        cs.CameraCaptureTimeout,
        cs.CameraNoPicture,
    ):
        assert issubclass(error, cs.CameraSnapshotError)
        assert error.code.startswith("QUILL-CORE-CAMERA-")
    codes = {e.code for e in (cs.CameraNotStarted, cs.CameraOpenTimeout, cs.CameraNoPicture)}
    assert len(codes) == 3
