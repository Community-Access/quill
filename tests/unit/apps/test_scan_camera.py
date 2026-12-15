"""The Camera window without a camera: guidance, auto-capture, pages, selfies (qs.md 12)."""

from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
import wx

# OpenCV comes with the ocr extra; the unit-test CI installs only .[dev].
pytest.importorskip("cv2")

from quill.apps import scan_camera  # noqa: E402
from quill.apps import scan_camera_notes as notes  # noqa: E402
from quill.io.scanning import camera_devices as devices  # noqa: E402
from quill.io.scanning import camera_frames as cf  # noqa: E402


def scan_camera_platform_is_windows():
    import sys

    return sys.platform.startswith("win")


def test_a_camera_that_will_not_start_says_why():
    assert "Privacy and security, Camera" in scan_camera.camera_problem("Camera 1", "off")
    sentence = scan_camera.camera_problem("Integrated Webcam", "on")
    assert sentence.startswith("Integrated Webcam could not be started.")


def test_a_selfie_is_named_by_date_in_pictures_selfies(tmp_path):
    path = scan_camera.selfie_path(datetime(2026, 12, 8, 21, 5, 3), tmp_path)
    assert path == tmp_path / "Selfies" / "Selfie 2026-12-08 21-05-03.jpg"


class Scan(wx.Frame):
    def __init__(self, folder):
        super().__init__(None)
        self.settings_path = folder / "scanner.json"
        self.said, self.cues, self.added, self.captions = [], [], [], []

    def say(self, message):
        self.said.append(message)

    def cue(self, event):
        self.cues.append(event)

    def add_pictures(self, paths, origin="", then=None, read=True, caption=""):
        self.added.append(([Path(p) for p in paths], origin, read))
        self.captions.append(caption)
        if then is not None:
            then()
        return True


class FakePlayer:
    """Stands in for the sound device: records what the tone was asked to do."""

    works = True

    def __init__(self):
        self.aims, self.ducks, self.playing = [], [], False

    def start(self):
        self.playing = self.works
        return self.works

    def stop(self):
        self.playing = False

    def aim(self, target):
        self.aims.append(target)

    def duck(self, seconds):
        self.ducks.append(seconds)


CAMERAS = (
    devices.Camera("Integrated Webcam", (("msmf", 0), ("dshow", 0)), "Integrated Webcam"),
    devices.Camera("Document Camera", (("dshow", 1),), "Document Camera"),
)


@pytest.fixture
def window(wx_session_app, tmp_path, monkeypatch):
    monkeypatch.setattr(scan_camera.CameraDialog, "watch", lambda *a: None)
    monkeypatch.setattr(scan_camera, "GuideTonePlayer", FakePlayer)
    monkeypatch.setattr(scan_camera, "list_cameras", lambda: list(CAMERAS))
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


def test_a_view_that_stays_good_is_taken_once_not_again_and_again(window):
    # The first real-camera test: a face held still took 10 selfies in 13 seconds.
    frame = page_frame()
    view = cf.look_at_page(frame)
    window.latest, window.view = frame, view
    for step in range(40):  # ten seconds of the same good, still page
        window.seen(view, cf.page_guidance(view), step * 0.25, window.stop)
    assert len(window.scan.added) == 1 and window.taken == 1


def test_the_next_picture_is_taken_once_the_view_has_changed(window):
    frame = page_frame()
    view = cf.look_at_page(frame)
    window.latest, window.view = frame, view
    for now in (0.0, 0.5, 1.2, 2.0, 3.0):
        window.seen(view, cf.page_guidance(view), now, window.stop)
    for now in (3.5, 4.2, 5.1):  # the page is taken away, for more than a flicker
        window.seen(cf.PageView(), "No page found.", now, window.stop)
    for now in (5.5, 6.0, 6.7):  # and the next one put in view
        window.seen(view, cf.page_guidance(view), now, window.stop)
    assert len(window.scan.added) == 2


def test_a_view_flickering_at_the_edge_of_good_takes_one_picture_and_one_chime(window):
    # A face at the edge of big enough: good, then small, a sixth of a second each.
    window.face = True
    window.latest = page_frame()
    good = cf.FaceView(count=1, x=0.5, y=0.45, size=0.20)
    small = cf.FaceView(count=1, x=0.5, y=0.45, size=0.17)
    frames = [good] * 8 + [small, good] * 30  # still enough for one picture, then ten seconds
    for step, view in enumerate(frames):  # of flicker at the edge, as in the log
        window.view = view
        sentence = "Face centred." if view.good else "Face is small; move closer."
        window.seen(view, sentence, step / 6, window.stop)
    assert window.taken == 1
    assert window.scan.cues.count(scan_camera.SoundEvent.SCAN_CAMERA_LOCKED) == 1


def test_a_selfie_page_says_what_it_is_in_the_main_window(window, monkeypatch, tmp_path):
    monkeypatch.setattr(scan_camera, "selfie_path", lambda *_a: tmp_path / "Selfies" / "s.jpg")
    window.face = True
    window.latest = page_frame()
    window.view = cf.FaceView(count=1, x=0.5, y=0.45, size=0.35)
    window.capture()
    lines = window.scan.captions[-1].split("\n")
    assert lines[0] == "Selfie" and lines[2] == "Face centred, well lit and sharp."
    assert lines[-2:] == ["Saved in Pictures, Selfies, as s.jpg", "Ctrl+D describes it."]


def test_the_selfie_caption_names_the_day_and_time():
    from datetime import datetime as dt

    caption = notes.selfie_caption(Path("Selfie.jpg"), None, dt(2026, 12, 8, 13, 30, 59))
    assert caption.split("\n") == [  # one fact a line
        "Selfie",
        "8 December 2026, 1:30 PM",
        "Saved in Pictures, Selfies, as Selfie.jpg",
        "Ctrl+D describes it.",
    ]


def test_space_still_takes_a_picture_while_waiting_for_the_view_to_change(window):
    frame = page_frame()
    view = cf.look_at_page(frame)
    window.latest, window.view = frame, view
    for now in (0.0, 0.5, 1.2):
        window.seen(view, cf.page_guidance(view), now, window.stop)
    assert window.waiting
    window.capture()
    assert len(window.scan.added) == 2


def test_after_a_selfie_it_says_how_to_take_another(window, monkeypatch, tmp_path):
    monkeypatch.setattr(scan_camera, "selfie_path", lambda *_a: tmp_path / "Selfies" / "s.jpg")
    window.face = True
    window.latest = page_frame()
    window.capture()
    assert window.scan.said[-1].endswith("move out of view and back, or press Space.")
    assert window.waiting


def test_what_was_taken_stays_in_the_box_until_the_view_changes(window, monkeypatch, tmp_path):
    monkeypatch.setattr(scan_camera, "selfie_path", lambda *_a: tmp_path / "Selfies" / "s.jpg")
    window.face = True
    good = cf.FaceView(count=1, x=0.5, y=0.45, size=0.35)
    window.latest, window.view = page_frame(), good
    window.capture()
    taken = window.guidance.GetValue()
    assert taken.startswith("Selfie taken. Face centred, well lit and sharp.")
    window.seen(good, "Hold still.", 1.0, window.stop)
    assert window.guidance.GetValue() == taken  # not replaced while the view stays good
    window.seen(cf.FaceView(), "No face in view.", 2.0, window.stop)
    assert window.guidance.GetValue() == taken  # a moment out of view is not a change
    window.seen(cf.FaceView(), "No face in view.", 3.6, window.stop)
    assert window.guidance.GetValue() == "No face in view." and not window.waiting


@pytest.mark.parametrize(
    ("view", "face", "note"),
    [
        (cf.FaceView(count=1, size=0.35), True, " Face centred, well lit and sharp."),
        (
            cf.FaceView(count=1, dark=True, sharp=False),
            True,
            " It may be a little dark and a little blurred.",
        ),
        (cf.FaceView(count=1, cut=("top",)), True, " It may be cut off at the top."),
        (cf.FaceView(count=2), True, " No single face was in view, so check it."),
        (cf.PageView(found=True), False, " Page whole, well lit and sharp."),
        (
            cf.PageView(found=True, glare="top left"),
            False,
            " There is glare at the top left.",
        ),
        (cf.PageView(), False, " No page was found in it, so it is the whole picture."),
        (None, True, ""),
    ],
)
def test_the_quality_note_says_what_scan_saw_in_the_picture(view, face, note):
    assert notes.quality_note(view, face) == note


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
    monkeypatch.setattr(scan_camera, "selfie_path", lambda *_a: target)
    window.face = True
    window.latest = np.full((480, 640, 3), 120, np.uint8)
    window.capture()
    assert target.is_file()
    assert window.scan.added == [([target], "from the camera", False)]
    assert window.scan.said[-1].startswith("Selfie taken.")
    assert "Saved in Pictures, Selfies." in window.scan.said[-1]


def test_nothing_to_capture_before_the_first_frame(window):
    window.capture()
    assert window.scan.said[-1] == "The camera has not shown a picture yet."


class Asked(list):
    answer = wx.NO


@pytest.fixture
def no_face_model(window, monkeypatch):
    monkeypatch.setattr(scan_camera.face_model, "installed", lambda: False)
    asked = Asked()
    monkeypatch.setattr(
        scan_camera, "show_message_box", lambda *a, **k: asked.append(a) or asked.answer
    )
    window.mode.SetSelection(1)
    window.mode_changed()
    return asked


def test_arrowing_onto_face_in_view_asks_nothing_and_says_what_is_needed(window, no_face_model):
    assert no_face_model == []  # no dialog on selection: arrowing past it is not a choice
    assert window.face and window.needs_model and window.stop.is_set()
    assert window.scan.said[-1].endswith("Press Space to get it, or choose A page.")


def test_space_asks_for_the_model_and_declining_stays_put(window, no_face_model):
    window.capture()
    assert len(no_face_model) == 1
    assert window.mode.GetSelection() == 1 and window.needs_model
    assert window.scan.said[-1].startswith("The face model was not downloaded.")


def test_an_agreed_download_is_not_cancelled_by_the_stopped_camera(
    window, no_face_model, monkeypatch
):
    seen = []

    def download(should_cancel):
        seen.append(should_cancel())
        return Path("model.onnx")

    monkeypatch.setattr(scan_camera.face_model, "download", download)
    monkeypatch.setattr(scan_camera.CameraDialog, "restart", lambda self: seen.append("restart"))
    no_face_model.answer = wx.YES
    window.capture()
    window.fetch_future.result(timeout=5)
    assert seen == [False]  # the camera's stop is set; the download's own cancel is not
    window.model_fetched(window.fetch_future)
    assert seen == [False, "restart"] and not window.needs_model
    assert window.scan.said[-1] == "Face in View is ready."


def test_a_failed_download_says_why_and_space_tries_again(window, no_face_model, monkeypatch):
    def download(should_cancel):
        raise OSError("no internet")

    monkeypatch.setattr(scan_camera.face_model, "download", download)
    no_face_model.answer = wx.YES
    window.capture()
    future = window.fetch_future
    assert isinstance(future.exception(timeout=5), OSError)
    window.model_fetched(future)
    assert window.needs_model and window.fetching is None
    assert window.scan.said[-1].endswith("Press Space to try again.")


def test_closing_the_window_cancels_the_download(window, no_face_model):
    window.finish()
    assert window.fetch_cancel.is_set()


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


# -- the guiding tone (C:/QS/sound.md, 2026-12-08) --------------------------------------


def test_the_guiding_tone_is_the_position_sound_unless_another_was_chosen(window):
    assert window.sound_mode == "guide"
    assert window.player.playing
    assert window.sound.GetStringSelection() == "Guiding tone (best with headphones)"


@pytest.mark.parametrize(
    ("saved", "mode"),
    [
        ({}, "guide"),
        ({"tone": True}, "beeps"),  # the old Play a position tone check box, on
        ({"tone": False}, "off"),
        ({"sound": "off", "tone": True}, "off"),
        ({"sound": "nonsense"}, "guide"),
    ],
)
def test_the_saved_choice_and_the_old_check_box_are_both_read(saved, mode):
    assert scan_camera.saved_sound(saved) == mode


def test_the_choice_is_saved_by_name(window):
    window.sound.SetSelection(1)
    window.set_sound_mode("beeps")
    window.save_settings()
    import json

    assert json.loads(window.settings.read_text(encoding="utf-8"))["sound"] == "beeps"
    assert not window.player.playing


def test_with_no_sound_device_the_guiding_tone_falls_back_to_beeps_and_says_so(window, monkeypatch):
    window.set_sound_mode("off")
    monkeypatch.setattr(FakePlayer, "works", False)
    window.set_sound_mode("guide")
    assert window.sound_mode == "beeps"
    assert window.sound.GetStringSelection() == "Rising beeps"
    assert window.scan.said[-1].startswith("The guiding tone could not start")


def test_the_chime_plays_once_when_the_view_lines_up(window):
    stop = window.stop
    good = cf.PageView(True, corners=((0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)))
    window.auto.SetValue(False)
    window.seen(cf.PageView(True, cut=("left",)), "Page found, left edge cut off.", 0.0, stop)
    window.seen(good, "Page fully in view.", 2.0, stop)
    window.seen(good, "Page fully in view.", 2.2, stop)
    assert window.scan.cues.count(scan_camera.SoundEvent.SCAN_CAMERA_LOCKED) == 1


def test_no_chime_when_the_position_sound_is_off(window):
    window.set_sound_mode("off")
    good = cf.PageView(True, corners=((0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)))
    window.auto.SetValue(False)
    window.seen(good, "Page fully in view.", 0.0, window.stop)
    assert scan_camera.SoundEvent.SCAN_CAMERA_LOCKED not in window.scan.cues


def test_the_tone_steps_back_while_guidance_is_spoken(window):
    window.seen(cf.PageView(), "No page found.", 0.0, window.stop)
    assert window.player.ducks == [scan_camera.DUCK_SECONDS]


def test_the_tone_fades_when_the_picture_is_taken(window):
    frame = page_frame()
    with window.lock:
        window.latest, window.view = frame, cf.look_at_page(frame)
    window.capture()
    assert window.player.aims[-1] is None


# -- which cameras, and opening one ----------------------------------------------------------


def test_each_camera_is_listed_once_by_name_with_both_ways_to_open_it():
    cameras = devices.cameras_from(["Integrated Webcam"], ["Integrated Webcam"])
    assert [c.label for c in cameras] == ["Integrated Webcam"]
    assert cameras[0].ways == (("msmf", 0), ("dshow", 0))


def test_routes_that_number_cameras_differently_are_matched_by_name():
    # Phone Link's virtual camera is Media Foundation's only; the order differs.
    cameras = devices.cameras_from(
        ["Windows Virtual Camera", "Integrated Webcam"], ["Integrated Webcam", "OBS Camera"]
    )
    assert [(c.label, c.ways) for c in cameras] == [
        ("Windows Virtual Camera", (("msmf", 0),)),
        ("Integrated Webcam", (("msmf", 1), ("dshow", 0))),
        ("OBS Camera", (("dshow", 1),)),
    ]


def test_two_cameras_with_one_name_are_told_apart_and_matched_in_order():
    cameras = devices.cameras_from(["USB Camera", "USB Camera"], ["USB Camera", "USB Camera"])
    assert [c.label for c in cameras] == ["USB Camera", "USB Camera 2"]
    assert cameras[1].ways == (("msmf", 1), ("dshow", 1))
    assert cameras[0].key != cameras[1].key


def test_the_private_pearl_is_left_out_when_the_bridge_lists_pearl_proxy():
    # FS's own "PEARL" device opens only for OpenBook and JAWS; the bridge's does.
    cameras = devices.cameras_from(
        ["Integrated Webcam"], ["PEARL", "Integrated Webcam", "PEARL Proxy"]
    )
    assert [(c.label, c.ways) for c in cameras] == [
        ("Integrated Webcam", (("msmf", 0), ("dshow", 1))),
        ("PEARL Proxy", (("dshow", 2),)),
    ]


def test_without_the_bridge_the_pearl_stays_and_says_what_to_install():
    cameras = devices.cameras_from([], ["PEARL"])
    assert len(cameras) == 1
    assert cameras[0].label == devices.PEARL_NEEDS_BRIDGE
    assert "Document Camera Driver" in cameras[0].label
    assert cameras[0].ways == (("dshow", 0),)
    assert cameras[0].key == "PEARL"


def test_when_windows_names_no_camera_the_numbered_rows_remain():
    cameras = devices.cameras_from([], [])
    assert cameras[0].label.startswith("Camera 1")
    assert cameras[2].ways == (("msmf", 2), ("dshow", 2))
    assert cameras[0].key == "#0"


@pytest.mark.skipif(not scan_camera_platform_is_windows(), reason="Windows camera lists")
def test_windows_own_camera_lists_are_read_without_failing():
    for names in (devices.media_foundation_names(), devices.directshow_names()):
        assert all(isinstance(name, str) for name in names)


def test_the_way_that_worked_last_time_is_tried_first():
    camera = CAMERAS[0]
    assert devices.ordered_ways(camera, "dshow") == (("dshow", 0), ("msmf", 0))
    assert devices.ordered_ways(camera, None) == camera.ways


class FakeCapture:
    def __init__(self, index, route, works, big_ok=True):
        self.index, self.route = index, route
        self.opened, self.released, self.big_ok = route in works, False, big_ok
        self.asked = {}

    def isOpened(self):
        return self.opened

    def release(self):
        self.released = True

    def set(self, prop, value):
        self.asked[prop] = value

    def get(self, prop):
        return self.asked.get(prop, 0)

    def read(self):
        return (self.big_ok, np.zeros((4, 4, 3), np.uint8) if self.big_ok else None)


@pytest.fixture
def fake_cv2(monkeypatch):
    import cv2

    made = []
    state = {"works": set(), "big_ok": True}

    def capture(index, route):
        made.append(FakeCapture(index, route, state["works"], state["big_ok"]))
        return made[-1]

    monkeypatch.setattr(cv2, "VideoCapture", capture)
    monkeypatch.setattr(cv2, "CAP_MSMF", "msmf")
    monkeypatch.setattr(cv2, "CAP_DSHOW", "dshow")
    return made, state, cv2


def test_a_camera_media_foundation_will_not_open_is_opened_through_directshow(fake_cv2):
    made, state, _cv2 = fake_cv2
    state["works"] = {"dshow"}
    capture, route = devices.open_camera(CAMERAS[0].ways)
    assert route == "dshow" and capture.isOpened()
    assert [c.route for c in made] == ["msmf", "dshow"]
    assert made[0].released  # the failed attempt does not hold the camera


def test_media_foundation_is_kept_when_it_works(fake_cv2):
    made, state, _cv2 = fake_cv2
    state["works"] = {"msmf", "dshow"}
    assert devices.open_camera(CAMERAS[0].ways)[1] == "msmf"
    assert len(made) == 1


def test_every_camera_is_asked_for_a_full_size_picture(fake_cv2):
    made, state, cv2 = fake_cv2
    state["works"] = {"dshow"}
    devices.open_camera((("dshow", 0),))
    asked = made[-1].asked
    assert (asked[cv2.CAP_PROP_FRAME_WIDTH], asked[cv2.CAP_PROP_FRAME_HEIGHT]) == (1920, 1080)
    assert asked[cv2.CAP_PROP_FOURCC] == cv2.VideoWriter_fourcc(*"MJPG")  # smooth at that size
    assert devices.frame_size(made[-1]) == (1920, 1080)


def test_a_camera_that_cannot_give_the_size_asked_is_opened_again_as_it_was(fake_cv2):
    made, state, _cv2 = fake_cv2
    state["works"], state["big_ok"] = {"msmf"}, False
    capture, route = devices.open_camera((("msmf", 0),))
    assert route == "msmf" and capture is made[-1] and not capture.asked
    assert made[0].released and len(made) == 2


def test_no_way_leaves_an_unopened_camera_so_the_window_says_why(fake_cv2):
    capture, route = devices.open_camera(CAMERAS[0].ways)
    assert route is None and not capture.isOpened()


def test_the_window_lists_cameras_by_name_and_chooses_the_saved_one(window):
    assert [window.camera.GetString(i) for i in range(window.camera.GetCount())] == [
        "Integrated Webcam",
        "Document Camera",
    ]
    assert scan_camera.chosen_camera(CAMERAS, "Document Camera") == 1
    assert scan_camera.chosen_camera(CAMERAS, 1) == 1  # the number saved before names
    assert scan_camera.chosen_camera(CAMERAS, "Unplugged Camera") == 0
    assert scan_camera.chosen_camera(CAMERAS, None) == 0


def test_how_a_camera_opened_is_remembered_and_tried_first_next_time(window, monkeypatch):
    import json

    window.camera.SetSelection(1)
    window.camera_opened("Document Camera", "dshow", 1920, 1080)
    window.save_settings()
    saved = json.loads(window.settings.read_text(encoding="utf-8"))
    assert saved["camera"] == "Document Camera"
    assert saved["opened"]["Document Camera"] == {"route": "dshow", "width": 1920, "height": 1080}
    calls = []
    monkeypatch.setattr(scan_camera.CameraDialog, "watch", lambda self, *a: calls.append(a))
    window.restart()
    window.pool.shutdown(wait=True)
    camera, remembered, _face, _stop = calls[-1]
    assert camera.label == "Document Camera" and remembered == "dshow"


def test_check_this_pc_says_how_each_camera_last_opened():
    opened = {"route": "dshow", "width": 1920, "height": 1080}
    assert notes.opened_sentence("Integrated Webcam", opened) == (
        "Integrated Webcam (last opened through DirectShow, 1920 by 1080)"
    )
    assert notes.opened_sentence("Document Camera", None) == ("Document Camera (not opened yet)")


def test_nothing_in_view_for_a_while_says_how_to_start(window):
    stop = window.stop
    for now in (0.0, 1.0, 2.0, 3.0, 4.5, 6.0):
        window.seen(cf.PageView(), "No page found.", now, stop)
    assert window.scan.said == ["No page found.", cf.PAGE_HELP]
    assert window.guidance.GetValue() == "No page found."  # the box keeps the short form


def test_a_selfie_gets_its_own_help(window):
    window.face = True
    for now in (0.0, 4.5):
        window.seen(cf.FaceView(), "No face in view.", now, window.stop)
    assert window.scan.said == ["No face in view.", cf.FACE_HELP]
