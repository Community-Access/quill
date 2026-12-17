"""The picture a sighted helper sees: the page, the made picture, the camera's view.

Synthetic pictures only. The preview is never in the Tab order and never
spoken; what it shows must follow the window's own choice exactly.
"""

from __future__ import annotations

import os

import numpy as np
import pytest
from PIL import Image

wx = pytest.importorskip("wx")

from quill.ui.picture_preview import PicturePreview  # noqa: E402


@pytest.fixture
def preview(wx_session_app):
    frame = wx.Frame(None, size=(800, 600))
    panel = PicturePreview(frame, "Page picture", (320, 240))
    panel.SetSize((400, 200))
    yield panel
    frame.Destroy()


def picture(path, size=(60, 30), colour="navy"):
    Image.new("RGB", size, colour).save(path)
    return path


def test_it_is_never_a_stop_for_the_keyboard(preview):
    assert not preview.AcceptsFocus() and not preview.AcceptsFocusFromKeyboard()
    assert preview.GetName() == "Page picture"


def test_a_file_is_shown_whole_and_keeps_its_shape(preview, tmp_path):
    preview.show_file(picture(tmp_path / "wide.png", (60, 30)))
    assert preview.image is not None
    x, y, w, h = preview.fitted()
    room_w, room_h = preview.GetClientSize()
    assert w <= room_w and h <= room_h
    assert abs(w / h - 2.0) < 0.05  # 60 by 30 stays twice as wide as it is tall
    assert x >= 0 and y >= 0


def test_a_turned_page_is_shown_turned(preview, tmp_path):
    path = picture(tmp_path / "page.png", (60, 30))
    preview.show_file(path, turns=1)
    assert (preview.image.GetWidth(), preview.image.GetHeight()) == (30, 60)
    preview.show_file(path, turns=4)  # a full turn is no turn
    assert (preview.image.GetWidth(), preview.image.GetHeight()) == (60, 30)


def test_the_same_file_is_not_read_again_until_it_changes(preview, tmp_path):
    path = picture(tmp_path / "page.png")
    preview.show_file(path)
    first = preview.image
    preview.show_file(path)  # the main window asks on every keystroke
    assert preview.image is first
    picture(path, (80, 40), "red")
    stamp = path.stat().st_mtime + 5
    os.utime(path, (stamp, stamp))
    preview.show_file(path)
    assert preview.image is not first and preview.image.GetWidth() == 80


def test_nothing_or_an_unreadable_file_shows_nothing_and_says_nothing(preview, tmp_path):
    preview.show_file(picture(tmp_path / "page.png"))
    preview.show_file(None)
    assert preview.image is None and preview.fitted() is None
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not a picture")
    preview.show_file(broken)  # no message box: wx's log is silenced
    assert preview.image is None
    preview.show_file(tmp_path / "gone.png")
    assert preview.image is None


def test_a_camera_frame_is_shown_in_its_true_colours(preview):
    frame = np.zeros((20, 40, 3), np.uint8)
    frame[:, :, 2] = 255  # pure red, in OpenCV's blue-green-red order
    preview.show_frame(frame)
    assert (preview.image.GetRed(5, 5), preview.image.GetBlue(5, 5)) == (255, 0)
    preview.show_frame(None)  # no frame yet: keep what is there
    assert preview.image is not None


def test_the_camera_preview_is_a_small_copy():
    cv2 = pytest.importorskip("cv2")
    del cv2
    from quill.io.scanning import camera_frames as cf

    small = cf.preview_of(np.zeros((1080, 1920, 3), np.uint8))
    assert small.shape[:2] == (270, 480)
    tiny = np.zeros((100, 200, 3), np.uint8)
    assert cf.preview_of(tiny) is tiny and cf.preview_of(None) is None


def test_the_picture_maker_shows_the_chosen_version(wx_session_app, tmp_path):
    from quill.ui.studio_picture_maker import PictureMakerDialog

    parent = wx.Frame(None)
    dialog = PictureMakerDialog(
        parent, request=lambda *a, **k: None, make_video=None, announce=lambda _s: None
    )
    try:
        assert dialog.preview.image is None  # nothing made yet
        one = picture(tmp_path / "one.png", (60, 30))
        two = picture(tmp_path / "two.png", (30, 60), "red")
        dialog._append_version(one, "Version one")
        dialog._append_version(two, "Version two")
        dialog._sync()
        assert dialog.preview.key[0] == str(two)
        dialog.list.SetSelection(0)
        dialog._on_version(None)
        assert dialog.preview.key[0] == str(one)
        assert not dialog.preview.AcceptsFocusFromKeyboard()
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_grey_and_four_channel_frames_are_shown_too(preview):
    preview.show_frame(np.full((20, 40), 200, np.uint8))
    assert preview.image.GetRed(3, 3) == 200
    bgra = np.zeros((20, 40, 4), np.uint8)
    bgra[:, :, 0] = 255  # blue
    preview.show_frame(bgra)
    assert (preview.image.GetBlue(3, 3), preview.image.GetRed(3, 3)) == (255, 0)


def test_a_picture_in_memory_is_shown_and_junk_shows_nothing(preview):
    """Converter's frames are PNG bytes, never a file (2026-12-09)."""
    import io

    from PIL import Image

    data = io.BytesIO()
    Image.new("RGB", (60, 30), "red").save(data, format="PNG")
    preview.show_bytes(data.getvalue())
    assert preview.image is not None and preview.image.GetWidth() == 60
    key = preview.key
    preview.show_bytes(data.getvalue())  # the same picture is not decoded again
    assert preview.key == key
    preview.show_bytes(b"not a picture")
    assert preview.image is None
    preview.show_bytes(None)
    assert preview.image is None
