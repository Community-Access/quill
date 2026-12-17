"""Camera guidance on drawn frames: no photo, and no person, is ever a fixture (qs.md 7.1, 7.4)."""

import numpy as np
import pytest

# OpenCV comes with the ocr extra; the unit-test CI installs only .[dev].
cv2 = pytest.importorskip("cv2")

from quill.io.scanning import camera_frames as cf  # noqa: E402


def frame(page=None, angle=0, background=60, texture=True):
    """A 480x640 grey desk with an optional white page given as (x, y, w, h),
    printed with lines of "text" and turned *angle* degrees about its centre."""
    image = np.full((480, 640, 3), background, np.uint8)
    noise = np.random.default_rng(7).integers(0, 12, image.shape[:2], dtype=np.uint8)
    image = cv2.add(image, cv2.merge([noise] * 3))
    if page is None:
        return image
    x, y, w, h = page
    sheet = np.zeros_like(image)
    cv2.rectangle(sheet, (x, y), (x + w, y + h), (235, 235, 235), cv2.FILLED)
    if texture:
        for row in range(y + 20, y + h - 20, 14):
            cv2.line(sheet, (x + 20, row), (x + w - 20, row), (40, 40, 40), 2)
    if angle:
        turn = cv2.getRotationMatrix2D((x + w / 2, y + h / 2), angle, 1.0)
        sheet = cv2.warpAffine(sheet, turn, (640, 480))
    inside = cv2.cvtColor(sheet, cv2.COLOR_BGR2GRAY) > 0
    image[inside] = sheet[inside]
    return image


def test_no_page_and_too_dark_are_said():
    assert cf.page_guidance(cf.look_at_page(frame())) == "No page found."
    assert cf.page_guidance(cf.look_at_page(frame(background=10))) == "Too dark."


def test_a_page_fully_in_view_is_good_and_has_corners():
    view = cf.look_at_page(frame((170, 90, 300, 300)))
    assert cf.page_guidance(view) == "Page fully in view."
    assert view.good and len(view.corners) == 4


def test_cut_edges_are_named():
    view = cf.look_at_page(frame((170, 0, 300, 300)))
    assert cf.page_guidance(view) == "Page found, top edge cut off."
    view = cf.look_at_page(frame((0, 0, 300, 300)))
    assert cf.page_guidance(view) == "Page found, top and left edges cut off."


def test_an_off_centre_page_is_moved_and_a_tilted_one_is_measured():
    assert cf.page_guidance(cf.look_at_page(frame((330, 100, 250, 250)))) == "Move the page left."
    view = cf.look_at_page(frame((200, 120, 240, 240), angle=15))
    assert cf.page_guidance(view) == "Tilted about 15 degrees."


def test_a_blurred_page_asks_to_hold_still():
    blurred = cv2.GaussianBlur(frame((170, 90, 300, 300)), (31, 31), 0)
    assert cf.page_guidance(cf.look_at_page(blurred)) == "Hold still."


def test_straighten_squares_up_the_page():
    image = frame((170, 90, 300, 300))
    out = cf.straighten(image, cf.look_at_page(image).corners)
    assert out is not None and abs(out.shape[0] - out.shape[1]) < 15
    assert cf.straighten(image, ()) is None


def faces(*boxes):
    return lambda _frame: [np.array(box, dtype=np.float32) for box in boxes]


def test_face_guidance_from_where_the_face_is():
    image = frame(background=120)
    look = cf.look_at_faces
    assert cf.face_guidance(look(image, faces())) == "No face in view."
    assert (
        cf.face_guidance(look(image, faces((0, 0, 9, 9), (50, 50, 9, 9)))) == "Two faces in view."
    )
    assert cf.face_guidance(look(image, faces((300, 200, 40, 40)))) == "Face is small; move closer."
    assert cf.face_guidance(look(image, faces((250, 0, 160, 160)))) == "Face is cut off at the top."
    left = cf.face_guidance(look(image, faces((40, 140, 160, 160))))
    assert left == "Face near the left of the picture. Move the camera to your right."
    centred = look(image, faces((240, 130, 160, 170)))
    assert cf.face_guidance(centred) == "Face centered." and centred.good


def test_the_speaker_says_only_changes_and_not_too_often():
    speaker = cf.Speaker(gap=1.5)
    assert speaker.next("No page found.", 0.0) == "No page found."
    assert speaker.next("No page found.", 5.0) == ""
    assert speaker.next("Move the page left.", 1.0) == ""
    assert speaker.next("Move the page left.", 2.0) == "Move the page left."


def test_steady_needs_a_good_still_view_for_a_second():
    steady = cf.Steady(hold=1.0)
    assert not steady.update(True, (0.5, 0.5), 0.0)
    assert not steady.update(True, (0.5, 0.5), 0.6)
    assert steady.update(True, (0.5, 0.5), 1.1)
    assert not steady.update(True, (0.6, 0.5), 1.2)  # moved: the second starts again
    assert not steady.update(False, (0.6, 0.5), 3.0)


def test_closeness_rises_as_the_view_improves():
    far = cf.closeness(cf.look_at_page(frame((0, 0, 300, 300))))
    near = cf.closeness(cf.look_at_page(frame((170, 90, 300, 300))))
    assert cf.closeness(cf.PageView()) == 0.0 and far < near == 1.0


def ragged_room():
    """A lit wall seen past the person: a bright patch touching three edges, with
    dark shapes (a doorway, furniture, a head) bitten out of it -- no page at all."""
    image = frame()
    image[:, :] = 70
    image[0:400, 0:640] = 200  # the lit wall, from the top, left and right edges
    cv2.circle(image, (320, 330), 150, (70, 70, 70), cv2.FILLED)  # a head and shoulders
    image[60:400, 60:160] = 70  # a doorway
    image[150:400, 500:600] = 70  # a bookcase
    return image


def test_a_ragged_bright_patch_is_not_taken_for_a_page():
    # Nothing held up once said "Page found, top, bottom and right edges cut off"
    # and pulled the guiding tone hard right (2026-12-08).
    view = cf.look_at_page(ragged_room())
    assert not view.found
    assert cf.page_guidance(view) == "No page found."
    assert cf.nothing_in_view(view)


def test_a_page_cut_off_by_the_edges_is_still_a_page():
    for page in ((0, 0, 640, 400), (0, 100, 300, 380), (200, 0, 440, 300)):
        view = cf.look_at_page(frame(page))
        assert view.found and view.cut, page
        assert not cf.nothing_in_view(view)


def test_help_comes_after_a_while_of_nothing_then_now_and_then():
    helper = cf.EmptyHelp(wait=4.0, again=15.0)
    said = [t for t in range(0, 40) if helper.next(True, float(t), cf.PAGE_HELP)]
    assert said == [4, 19, 34]


def test_anything_found_starts_the_help_over():
    helper = cf.EmptyHelp(wait=4.0, again=15.0)
    assert helper.next(True, 0.0, "help") == ""
    assert helper.next(True, 4.0, "help") == "help"
    assert helper.next(False, 5.0, "help") == ""  # a page arrived
    assert helper.next(True, 6.0, "help") == ""
    assert helper.next(True, 10.0, "help") == "help"


def test_too_dark_is_not_nothing_in_view():
    assert not cf.nothing_in_view(cf.look_at_page(frame(background=10)))
    assert not cf.nothing_in_view(cf.FaceView(dark=True))
    assert cf.nothing_in_view(cf.FaceView())
    assert not cf.nothing_in_view(cf.FaceView(count=1))
