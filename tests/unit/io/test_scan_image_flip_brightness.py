"""Flip and brightness in QUILL Scan's working-image engine (Image menu, wv.md).

A flip is recorded as an EXIF-style orientation step, so the page's geometry
keeps mapping a recognized line back to the original picture; brightness is a
percentage either way. Neither ever writes to the original file.
"""

import pytest
from PIL import Image

from quill.io.scanning.geometry import ImageGeometry
from quill.io.scanning.image_correction import (
    BRIGHTNESS_LIMIT,
    FLIP_ORIENTATION,
    CorrectionOptions,
    apply_correction,
)


def _marked(path, size=(40, 30)):
    """A white picture with one black pixel near the top left."""
    image = Image.new("RGB", size, "white")
    image.putpixel((2, 3), (0, 0, 0))
    image.save(path)


@pytest.mark.parametrize(
    ("axis", "expected"),
    [("horizontal", (37, 3)), ("vertical", (2, 26))],
)
def test_flip_mirrors_the_picture_and_records_its_orientation(tmp_path, axis, expected):
    source, target = tmp_path / "source.png", tmp_path / "flipped.png"
    _marked(source)
    original = source.read_bytes()
    steps = apply_correction(source, 0, target, CorrectionOptions(inversion="off", flip=axis))
    assert steps == (("orientation", FLIP_ORIENTATION[axis]),)
    with Image.open(target) as flipped:
        assert flipped.size == (40, 30)
        assert flipped.getpixel(expected) == (0, 0, 0)
        assert flipped.getpixel((2, 3)) == (255, 255, 255)
    assert source.read_bytes() == original


def test_a_flip_step_maps_points_back_to_the_original():
    geometry = ImageGeometry("a" * 32, (40, 30)).append((
        "orientation",
        FLIP_ORIENTATION["horizontal"],
    ))
    assert geometry.size == (40, 30)
    assert geometry.point((2, 3)) == (38, 3)
    assert geometry.point((38, 3), inverse=True) == (2, 3)


def test_flip_happens_after_the_quarter_turn(tmp_path):
    source, target = tmp_path / "source.png", tmp_path / "flipped.png"
    _marked(source, (40, 30))
    apply_correction(source, 1, target, CorrectionOptions(inversion="off", flip="horizontal"))
    with Image.open(target) as flipped:
        assert flipped.size == (30, 40)  # turned first, then mirrored


def test_brightness_lightens_and_darkens(tmp_path):
    source = tmp_path / "source.png"
    Image.new("L", (10, 10), 100).save(source)
    lighter, darker = tmp_path / "lighter.png", tmp_path / "darker.png"
    apply_correction(source, 0, lighter, CorrectionOptions(inversion="off", brightness=50))
    apply_correction(source, 0, darker, CorrectionOptions(inversion="off", brightness=-50))
    with Image.open(lighter) as up, Image.open(darker) as down:
        assert up.getpixel((5, 5)) == 150
        assert down.getpixel((5, 5)) == 50


def test_brightness_keeps_transparency(tmp_path):
    source, target = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("RGBA", (6, 6), (100, 100, 100, 40)).save(source)
    apply_correction(source, 0, target, CorrectionOptions(inversion="off", brightness=20))
    with Image.open(target) as result:
        assert result.getpixel((1, 1)) == (120, 120, 120, 40)


def test_progress_names_flip_and_brightness_in_order(tmp_path):
    source, target = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("RGB", (8, 8), "white").save(source)
    said = []
    apply_correction(
        source,
        0,
        target,
        CorrectionOptions(inversion="off", flip="vertical", brightness=10),
        progress=said.append,
    )
    assert said == [
        "Flipping the image vertically.",
        "Changing image brightness.",
        "Saving the corrected working image.",
    ]


@pytest.mark.parametrize(
    "options",
    [
        {"flip": "diagonal"},
        {"brightness": BRIGHTNESS_LIMIT + 1},
        {"brightness": -BRIGHTNESS_LIMIT - 1},
        {"brightness": 1.5},
        {"brightness": True},
    ],
)
def test_out_of_range_options_are_refused(options):
    with pytest.raises(ValueError):
        CorrectionOptions(**options)


def test_changes_anything_counts_flip_and_brightness():
    assert not CorrectionOptions(inversion="off").changes_anything
    assert CorrectionOptions(inversion="off", flip="horizontal").changes_anything
    assert CorrectionOptions(inversion="off", brightness=-5).changes_anything
    assert CorrectionOptions().changes_anything  # automatic inversion is a change
