from dataclasses import replace

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageOps

from quill.io.scanning import image_correction
from quill.io.scanning.attempts import ScanRecognition, ScanRecognitionLine
from quill.io.scanning.card_crop import crop_side
from quill.io.scanning.document import ScanPage
from quill.io.scanning.geometry import (
    ImageGeometry,
    box_polygon,
    map_between,
    reading_line_location,
    working_geometry,
)
from quill.io.scanning.image_correction import CorrectionOptions, apply_correction


@pytest.mark.parametrize("orientation", range(2, 9))
def test_exif_maps_original_pixel_centers(tmp_path, orientation):
    source = tmp_path / "source.png"
    image = Image.new("L", (17, 11), 255)
    image.putpixel((3, 5), 0)
    exif = image.getexif()
    exif[274] = orientation
    image.save(source, exif=exif)
    page = ScanPage(source)
    geometry = working_geometry(page)
    assert geometry is not None
    with Image.open(source) as opened:
        normalized = ImageOps.exif_transpose(opened)
        mask = ImageChops.invert(normalized)
        box = mask.getbbox()
    predicted = geometry.point((3.5, 5.5))
    assert predicted == pytest.approx(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2))
    assert geometry.point(predicted, inverse=True) == pytest.approx((3.5, 5.5))


@pytest.mark.parametrize("turns", range(4))
def test_quarter_turn_maps_visible_pixels(tmp_path, turns):
    source = tmp_path / "source.png"
    image = Image.new("L", (17, 11), 255)
    image.putpixel((3, 5), 0)
    image.save(source)
    page = ScanPage(source, turns=turns)
    geometry = working_geometry(page)
    rotated = image.rotate(-90 * turns, expand=True)
    box = ImageChops.invert(rotated).getbbox()
    point = geometry.point((3.5, 5.5))
    assert point == pytest.approx(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2))
    assert geometry.point(point, inverse=True) == pytest.approx((3.5, 5.5))


@pytest.mark.parametrize("angle", [-8, -5, 5, 8])
def test_deskew_crop_and_turn_follow_actual_pixels(tmp_path, monkeypatch, angle):
    source, corrected, cropped = (tmp_path / name for name in ("source.png", "one.png", "two.png"))
    image = Image.new("L", (120, 80), 255)
    ImageDraw.Draw(image).rectangle((63, 38, 67, 42), fill=0)
    image.save(source)
    original = source.read_bytes()
    page = ScanPage(source)
    base = working_geometry(page)
    monkeypatch.setattr(image_correction, "_deskew_angle", lambda _image, _cancel=None: angle)
    monkeypatch.setattr(
        image_correction, "_content_box", lambda image: (5, 5, image.width - 5, image.height - 5)
    )
    steps = apply_correction(
        source, 0, corrected, CorrectionOptions(inversion="off", deskew=True, content_crop=True)
    )
    page.replacement = corrected
    page.geometry = base.append(*steps).with_working_image(corrected)
    page.turns = 1
    rotated = working_geometry(page)
    steps = crop_side(corrected, 1, cropped, (10, 10, 0, 0))
    geometry = rotated.append(*steps)
    expected = geometry.point((65.5, 40.5))
    with Image.open(cropped) as result:
        box = ImageChops.invert(result).getbbox()
    observed = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    assert expected == pytest.approx(observed, abs=1.0)
    assert geometry.point(expected, inverse=True) == pytest.approx((65.5, 40.5), abs=1e-6)
    assert source.read_bytes() == original


def test_mapping_rejects_clipped_padding_unknown_frames_and_changed_text(tmp_path):
    source, other = tmp_path / "source.png", tmp_path / "replacement.png"
    Image.new("L", (80, 60), 255).save(source)
    Image.new("L", (80, 60), 255).save(other)
    page = ScanPage(source, original="hello", corrected="hello")
    geometry = working_geometry(page)
    reading = ScanRecognition(
        "test",
        "test",
        "hello",
        lines=(ScanRecognitionLine("hello", 90, (10, 12, 20, 22)),),
        geometry=geometry,
    )
    page.reading = reading
    assert reading_line_location(page, 0, original=True) == box_polygon((10, 12, 20, 22))
    page.turns = 1
    assert reading_line_location(page, 0) == ((48, 10), (48, 20), (38, 20), (38, 10))
    page.corrected = "edited words"
    assert reading_line_location(page, 0) is None
    page.corrected = "hello"
    page.text_image_stale = True
    assert reading_line_location(page, 0) is None
    page.text_image_stale = False
    page.reading = replace(reading, geometry=None)
    assert reading_line_location(page, 0) is None
    page.reading = reading
    page.replacement = other
    assert working_geometry(page) is None
    assert reading_line_location(page, 0) is None

    crop = geometry.append(("crop", 10, 10, 70, 50))
    assert geometry.point((5, 5)) == (5, 5)
    assert crop.point((5, 5)) is None
    assert map_between(geometry, crop, box_polygon((5, 5, 20, 20))) is None
    deskew = geometry.append(("deskew", 8, *Image.new("L", (80, 60)).rotate(8, expand=True).size))
    assert deskew.point((0, 0), inverse=True) is None
    other_origin = ImageGeometry("b" * 32, geometry.original_size)
    assert map_between(geometry, other_origin, ((10, 10),)) is None


def test_same_size_original_and_working_replacement_invalidate_locations(tmp_path):
    source, replacement = tmp_path / "source.png", tmp_path / "replacement.png"
    Image.new("L", (80, 60), 255).save(source)
    page = ScanPage(source, original="hello", corrected="hello")
    geometry = working_geometry(page)
    page.reading = ScanRecognition(
        "test",
        "test",
        "hello",
        lines=(ScanRecognitionLine("hello", 90, (10, 12, 20, 22)),),
        geometry=geometry,
    )
    assert reading_line_location(page, 0) is not None
    Image.new("L", (80, 60), 0).save(source)
    assert reading_line_location(page, 0) is None

    Image.new("L", (80, 60), 255).save(source)
    Image.new("L", (80, 60), 200).save(replacement)
    page.replacement = replacement
    page.geometry = geometry.with_working_image(replacement)
    page.reading = replace(page.reading, geometry=page.geometry)
    assert reading_line_location(page, 0) is not None
    Image.new("L", (80, 60), 100).save(replacement)
    assert working_geometry(page) is None
    assert reading_line_location(page, 0) is None


def test_legacy_geometry_without_image_identity_cannot_supply_location(tmp_path):
    source = tmp_path / "source.png"
    Image.new("L", (80, 60), 255).save(source)
    page = ScanPage(source, corrected="hello")
    page.reading = ScanRecognition(
        "test",
        "test",
        "hello",
        lines=(ScanRecognitionLine("hello", 90, (10, 12, 20, 22)),),
        geometry=ImageGeometry(page.page_id, (80, 60)),
    )
    assert reading_line_location(page, 0) is None


def test_crop_does_not_remove_existing_target_and_cleans_failed_output(tmp_path, monkeypatch):
    source, target = tmp_path / "source.png", tmp_path / "target.png"
    Image.new("L", (80, 60), 255).save(source)
    target.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        crop_side(source, 0, target, (1, 1, 1, 1))
    assert target.read_bytes() == b"existing"
    target.unlink()

    def failed_save(_image, stream, **_kwargs):
        stream.write(b"partial")
        raise OSError("disk full")

    monkeypatch.setattr(Image.Image, "save", failed_save)
    with pytest.raises(OSError, match="disk full"):
        crop_side(source, 0, target, (1, 1, 1, 1))
    assert not target.exists() and source.is_file()


def test_geometry_rejects_invalid_histories():
    origin = "a" * 32
    with pytest.raises(ValueError):
        ImageGeometry(origin, (80, 60)).append(("scale", 2))
    with pytest.raises(ValueError):
        ImageGeometry(origin, (80, 60)).append(("crop", -1, 0, 20, 20))
    with pytest.raises(ValueError):
        ImageGeometry.from_json({
            "origin": origin,
            "size": [80, 60],
            "steps": [["deskew", 5, 1, 1]],
        })


def test_using_a_comparison_result_uses_its_own_geometry(tmp_path):
    source = tmp_path / "source.png"
    Image.new("L", (80, 60), 255).save(source)
    page = ScanPage(source, original="hello", corrected="hello")
    frame = working_geometry(page)
    page.reading = ScanRecognition(
        "first",
        "test",
        "hello",
        lines=(ScanRecognitionLine("hello", 80, (1, 2, 5, 6)),),
        geometry=frame,
    )
    selected = ScanRecognition(
        "second",
        "test",
        "hello",
        lines=(ScanRecognitionLine("hello", 80, (20, 10, 30, 20)),),
        geometry=frame,
    )
    page.use_attempt(selected)
    assert page.reading is selected
    assert reading_line_location(page, 0) == box_polygon((20, 10, 30, 20))
