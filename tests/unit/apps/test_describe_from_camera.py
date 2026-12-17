"""Describe from Camera in QuillBeacon and QUILL Studio (issue #2285), in the real windows.

A fake camera throughout -- ``camera_describe.available_cameras`` and
``camera_opener`` are replaced -- so nothing here turns a camera on, and the AI
is a stand-in on the real service, so nothing leaves the machine. What is held:
Safe Mode keeps the camera off, the question comes every time with No as the
default and declining it keeps the camera off, the capture cue and the shutter
are said, a camera that will not start says why and sends nothing, the picture
goes with the camera's question, and nothing reaches the disk unless Save the
Picture is pressed.
"""

from __future__ import annotations

from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

from tests.unit.apps import test_beacon_ai, test_studio_ai  # noqa: E402

#: The real windows, from their own test modules: one fixture each, not a copy.
beacon = test_beacon_ai.beacon
studio = test_studio_ai.studio

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


def _jpeg() -> bytes:
    import io

    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (640, 480), (200, 190, 170)).save(out, format="JPEG")
    return out.getvalue()


#: What the fake camera hands over: a real JPEG, as OpenCvCamera.still gives.
PICTURE = _jpeg()


class FakeHandle:
    def __init__(self, picture: bytes | None = PICTURE) -> None:
        self.picture = picture
        self.closed = 0

    def still(self):
        return self.picture

    def close(self):
        self.closed += 1


class FakeCameras:
    """Which cameras there are, and what opening one gives (None: it will not start)."""

    def __init__(self, labels=("Integrated Webcam",), handle: FakeHandle | None = None) -> None:
        from types import SimpleNamespace

        self.cameras = [SimpleNamespace(label=label) for label in labels]
        self.handle = handle if handle is not None else FakeHandle()
        self.starts = 0
        self.works = True

    def opener(self, camera):
        def open_it():
            self.starts += 1
            return self.handle if self.works else None

        return open_it


@pytest.fixture
def cameras(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> FakeCameras:
    from quill.ui import camera_describe

    fake = FakeCameras()
    monkeypatch.setattr(camera_describe, "available_cameras", lambda: fake.cameras)
    monkeypatch.setattr(camera_describe, "camera_opener", fake.opener)
    monkeypatch.setattr(camera_describe, "HOLD_SECONDS", 0.0)
    monkeypatch.setattr("quill.io.scanning.camera_devices.camera_access", lambda: "on")
    # Nothing may be written anywhere a person keeps pictures.
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    # Studio's capture cue comes back from the worker through wx.CallAfter.
    monkeypatch.setattr(
        "quill.ui.audio_studio.studio_ai_camera._call_after", lambda func, *args: func(*args)
    )
    return fake


def _questions(boxes, start: str):
    return [b for b in boxes if b.startswith(start)]


# -- the shared parts -------------------------------------------------------------------------


def test_the_capture_cue_says_what_to_do_and_how_long_there_is(monkeypatch) -> None:
    from quill.ui import camera_describe

    assert camera_describe.capture_cue().endswith("Taking the picture in 3 seconds.")
    monkeypatch.setattr(camera_describe, "HOLD_SECONDS", 1.0)
    assert camera_describe.capture_cue().endswith("in 1 second.")


def test_the_suggested_name_is_dated_and_a_jpeg() -> None:
    from datetime import datetime

    from quill.ui.camera_describe import picture_name

    when = datetime(2026, 12, 9, 21, 5, 3)
    assert picture_name(when) == "Camera picture 2026-12-09 21-05-03.jpg"


def test_an_opened_opencv_camera_hands_over_a_jpeg_and_releases(monkeypatch) -> None:
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    from quill.io.scanning import camera_devices

    class Capture:
        released = False

        def read(self):
            return True, np.zeros((8, 8, 3), np.uint8)

        def release(self):
            self.released = True

    capture = Capture()
    camera = camera_devices.OpenCvCamera(capture)
    assert camera.still()[:2] == b"\xff\xd8"  # a JPEG, in memory
    camera.close()
    assert capture.released


# -- QuillBeacon --------------------------------------------------------------------------------


def _beacon_answers(beacon, answers):
    """Message boxes answered in turn: first-picture consent, then the camera question."""
    asked: list[str] = []

    def box(message, caption, style):
        asked.append(str(message))
        return answers.pop(0) if answers else wx.ID_NO

    beacon._show_message_box = box
    return asked


def test_beacon_menu_row_and_key(beacon) -> None:
    bar = beacon.GetMenuBar()
    assist = bar.GetMenu(bar.FindMenu("Assist"))
    labels = [i.GetItemLabel() for i in assist.GetMenuItems() if not i.IsSeparator()]
    row = next(label for label in labels if label.startswith("Describe from Ca&mera"))
    assert row.endswith("...\tCtrl+Alt+C")


def test_beacon_safe_mode_keeps_the_camera_off(beacon, cameras) -> None:
    beacon._safe_mode = True
    beacon.cmd_beacon_describe_camera()
    assert cameras.starts == 0 and beacon.sent == []
    assert beacon.said == ["AI is off in Safe Mode."]


def test_beacon_asks_every_time_and_no_keeps_the_camera_off(beacon, cameras) -> None:
    asked = _beacon_answers(beacon, [wx.ID_YES, wx.ID_NO])
    beacon.cmd_beacon_describe_camera()
    question = _questions(asked, "Describe from Camera turns on Integrated Webcam")
    assert len(question) == 1
    assert "Nothing is kept on this computer unless you choose Save the Picture" in question[0]
    assert cameras.starts == 0 and beacon.sent == []
    assert beacon.said[-1] == "The camera stayed off. Nothing was sent."


def test_beacon_takes_the_picture_with_a_cue_and_describes_it(beacon, cameras, tmp_path) -> None:
    from quill.core.ai.app_requests import camera_picture_question

    asked = _beacon_answers(beacon, [wx.ID_YES, wx.ID_YES])
    beacon.cmd_beacon_describe_camera()
    assert cameras.starts == 1 and cameras.handle.closed == 1
    assert any(s.startswith("Camera on. Hold the page or package steady") for s in beacon.said)
    assert "Picture taken. The camera is off." in beacon.said
    assert [entry[:3] for entry in beacon.sent] == [
        ("describe", camera_picture_question(), ("text", "pictures"))
    ]
    window = beacon.shown[-1]
    assert window.GetTitle() == "Describe from Camera"
    assert "A red sale poster." in window._text and "Described by" in window._text
    assert not any(q.startswith("Add this to the beacon") for q, _c in beacon.questions)
    # Asked again: the question again, every time.
    beacon.cmd_beacon_describe_camera()
    assert len(_questions(asked, "Describe from Camera turns on")) == 2
    # Nothing reached the disk.
    assert not (tmp_path / "home").exists()


def test_beacon_a_camera_that_will_not_start_says_why_and_sends_nothing(beacon, cameras) -> None:
    _beacon_answers(beacon, [wx.ID_YES, wx.ID_YES])
    cameras.works = False

    def submit(name, work, ok, bad):
        try:
            result = work()
        except Exception as error:  # noqa: BLE001 - delivered like the real one
            bad(name, error)
            return
        ok(name, result)

    beacon._beacon_ai_submit = submit
    beacon.cmd_beacon_describe_camera()
    assert beacon.sent == []
    assert beacon.said[-1] == (
        "Integrated Webcam could not be started. It may be in use by another program, or "
        "not connected. Choose another camera, or close the other program. Nothing was sent."
    )


def test_beacon_save_the_picture_is_the_only_way_it_reaches_the_disk(
    beacon, cameras, monkeypatch, tmp_path
) -> None:
    from quill.ui import camera_describe

    _beacon_answers(beacon, [wx.ID_YES, wx.ID_YES])
    beacon.cmd_beacon_describe_camera()
    target = tmp_path / "saved" / "Letter from the bank"

    class FileDialog:
        def __init__(self, parent, message, **kwargs):
            self.kwargs = kwargs

        def GetPath(self):
            return str(target)

        def Destroy(self):
            pass

    monkeypatch.setattr(camera_describe.wx, "FileDialog", FileDialog)
    monkeypatch.setattr(camera_describe, "_modal", lambda host, dialog, label: wx.ID_OK)
    saved = camera_describe.save_picture(beacon, PICTURE)
    assert saved == target.with_name("Letter from the bank.jpg")
    assert saved.read_bytes() == PICTURE
    assert beacon.said[-1] == "Saved as Letter from the bank.jpg."


def test_the_answer_window_has_save_the_picture(beacon, cameras) -> None:
    _beacon_answers(beacon, [wx.ID_YES, wx.ID_YES])
    beacon.cmd_beacon_describe_camera()
    window = beacon.shown[-1]
    labels = [c.GetLabel() for c in window.GetChildren()[0].GetChildren()]
    assert "&Save the Picture..." in labels


# -- QUILL Studio --------------------------------------------------------------------------------


def test_studio_menu_row_and_key(studio) -> None:
    bar = studio.frame.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu("AI"))
    labels = [i.GetItemLabel() for i in menu.GetMenuItems() if not i.IsSeparator()]
    row = next(label for label in labels if label.startswith("Describe from Ca&mera"))
    assert row.endswith("\tCtrl+Alt+C")


def test_studio_safe_mode_keeps_the_camera_off(studio, cameras) -> None:
    studio._safe_mode = True
    studio.cmd_studio_describe_camera()
    assert cameras.starts == 0
    assert studio.said == ["AI is off in Safe Mode."]


def test_studio_no_keeps_the_camera_off(studio, cameras, monkeypatch) -> None:
    answers = [wx.YES, wx.NO]  # the first-picture consent, then the camera question
    monkeypatch.setattr(
        studio,
        "_show_message_box",
        lambda message, caption, style=None, parent=None: (
            studio.boxes.append(str(message)) or answers.pop(0)
        ),
    )
    sent: list = []
    studio._ai_service().describe_image = lambda *a, **k: sent.append(a)
    studio.cmd_studio_describe_camera()
    assert _questions(studio.boxes, "Describe from Camera turns on Integrated Webcam")
    assert cameras.starts == 0 and sent == []
    assert studio.said[-1] == "The camera stayed off. Nothing was sent."


def test_studio_takes_describes_and_keeps_it_for_describe_again(studio, cameras, tmp_path) -> None:
    from quill.core.ai.app_requests import camera_picture_question

    shown: list = []
    studio._show_ai_window = lambda frame: shown.append(frame)
    asked: list = []

    def describe(path, question, *, on_done, on_error, requires):
        asked.append((question, requires, Path(path).exists()))
        on_done("A letter from the gas company. Amount due 42 dollars.")

    studio._ai_service().describe_image = describe
    studio.cmd_studio_describe_camera()
    assert cameras.starts == 1 and cameras.handle.closed == 1
    assert any(s.startswith("Camera on.") for s in studio.said)
    assert "Picture taken. The camera is off." in studio.said
    assert asked == [(camera_picture_question(), ("text", "pictures"), True)]
    assert shown[-1].GetTitle() == "Describe from Camera"
    assert "Amount due 42 dollars." in shown[-1]._text
    assert studio._studio_last_picture[0] == PICTURE  # in memory, for Describe Again
    assert not (tmp_path / "home").exists()
    for frame in shown:
        frame.Destroy()


def test_studio_several_cameras_are_asked_once_per_session(studio, cameras, monkeypatch) -> None:
    from quill.ui import camera_describe

    cameras.cameras = cameras.cameras + [type(cameras.cameras[0])(label="Document Camera")]
    chosen: list[str] = []

    def modal(host, dialog, label):
        chosen.append(label)
        dialog.SetSelection(1)
        return wx.ID_OK

    monkeypatch.setattr(camera_describe, "_modal", modal)
    studio.box_answer = wx.NO  # the first-picture consent: declined, so nothing is asked
    assert camera_describe.choose_camera(studio).label == "Document Camera"
    assert camera_describe.choose_camera(studio).label == "Document Camera"
    assert chosen == ["Describe from Camera"]
