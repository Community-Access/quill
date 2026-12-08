"""The Camera window without a camera: guidance, auto-capture, pages, selfies (qs.md 12)."""

from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
import wx

# OpenCV comes with the ocr extra; the unit-test CI installs only .[dev].
pytest.importorskip("cv2")

from quill.apps import scan_camera  # noqa: E402
from quill.io.scanning import camera_frames as cf  # noqa: E402


def test_a_camera_that_will_not_start_says_why():
    assert "Privacy and security, Camera" in scan_camera.camera_problem(0, "off")
    assert scan_camera.camera_problem(1, "on").startswith("Camera 2 could not be started.")


def test_a_selfie_is_named_by_date_in_pictures_selfies(tmp_path):
    path = scan_camera.selfie_path(datetime(2026, 12, 8, 21, 5, 3), tmp_path)
    assert path == tmp_path / "Selfies" / "Selfie 2026-12-08 21-05-03.jpg"


class Scan(wx.Frame):
    def __init__(self, folder):
        super().__init__(None)
        self.settings_path = folder / "scanner.json"
        self.said, self.cues, self.added = [], [], []

    def say(self, message):
        self.said.append(message)

    def cue(self, event):
        self.cues.append(event)

    def add_pictures(self, paths, origin="", then=None, read=True):
        self.added.append(([Path(p) for p in paths], origin, read))
        if then is not None:
            then()
        return True


@pytest.fixture
def window(wx_session_app, tmp_path, monkeypatch):
    monkeypatch.setattr(scan_camera.CameraDialog, "watch", lambda *a: None)
    monkeypatch.setattr(scan_camera, "gettempdir", lambda: str(tmp_path))
    scan = Scan(tmp_path)
    dialog = scan_camera.CameraDialog(scan)
    dialog.mode_changed()
    yield dialog
    dialog.finish()
    dialog.Destroy()
    scan.Destroy()


def page_frame():
    image = np.full((480, 640, 3), 60, np.uint8)
    image[90:390, 170:470] = 235
    image[110:370:14, 190:450] = 40
    return image


def test_guidance_is_shown_and_said_only_when_it_changes(window):
    stop = window.stop
    window.seen(cf.PageView(), "No page found.", 0.0, stop)
    window.seen(cf.PageView(), "No page found.", 3.0, stop)
    assert window.guidance.GetValue() == "No page found."
    assert window.scan.said == ["No page found."]


def test_a_good_still_page_is_captured_straightened_and_read(window):
    frame = page_frame()
    view = cf.look_at_page(frame)
    window.latest, window.view = frame, view
    for now in (0.0, 0.5, 1.2):
        window.seen(view, cf.page_guidance(view), now, window.stop)
    ((paths, origin, read),) = window.scan.added
    assert origin == "from the camera" and read and paths[0].is_file()
    assert window.scan.cues and window.taken == 1


def test_with_auto_capture_off_only_space_takes_the_picture(window):
    window.auto.SetValue(False)
    frame = page_frame()
    view = cf.look_at_page(frame)
    window.latest, window.view = frame, view
    for now in (0.0, 0.5, 1.2, 2.0):
        window.seen(view, cf.page_guidance(view), now, window.stop)
    assert window.scan.added == []
    window.capture()
    assert len(window.scan.added) == 1


def test_uncertain_corners_leave_the_page_whole_and_say_so(window):
    window.latest, window.view = page_frame(), cf.PageView(found=True)
    window.capture()
    assert window.scan.said[-1] == "The corners were not certain, so the page is not cropped."


def test_a_selfie_is_saved_and_added_without_reading(window, monkeypatch, tmp_path):
    target = tmp_path / "Selfies" / "Selfie.jpg"
    monkeypatch.setattr(scan_camera, "selfie_path", lambda: target)
    window.face = True
    window.latest = np.full((480, 640, 3), 120, np.uint8)
    window.capture()
    assert target.is_file()
    assert window.scan.added == [([target], "from the camera", False)]
    assert window.scan.said[-1] == "Selfie taken. Saved in Pictures, Selfies."


def test_nothing_to_capture_before_the_first_frame(window):
    window.capture()
    assert window.scan.said[-1] == "The camera has not shown a picture yet."


def test_declining_the_face_model_goes_back_to_pages(window, monkeypatch):
    monkeypatch.setattr(scan_camera.face_model, "installed", lambda: False)
    monkeypatch.setattr(scan_camera, "show_message_box", lambda *a, **k: wx.NO)
    window.mode.SetSelection(1)
    window.mode_changed()
    assert window.mode.GetSelection() == 0 and not window.face


def test_a_picture_taken_plays_the_camera_shutter(window):
    frame = page_frame()
    window.take_page(frame, cf.look_at_page(frame))
    assert window.scan.cues == [scan_camera.SoundEvent.SCAN_CAMERA_SHUTTER]


@pytest.mark.parametrize(
    ("closeness", "step"), [(0.0, 0), (0.05, 0), (0.5, 4), (0.95, 9), (1.0, 9), (1.4, 9)]
)
def test_the_position_tone_is_a_scan_sound_one_step_per_tenth(window, closeness, step):
    window.play_tone(closeness)
    assert window.scan.cues == [f"scan_camera_position_{step}"]
