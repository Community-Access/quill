from threading import Event

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from quill.io.scanning.image_correction import (
    LOCAL_RADIUS,
    LOCAL_TILE_HEIGHT,
    LOCAL_TILE_WIDTH,
    CorrectionCancelled,
    CorrectionOptions,
    _deskew_angle,
    apply_correction,
    estimate_margins,
)
from quill.io.scanning.working_page import working_image


def test_estimate_margins_from_plain_page_edges():
    image = Image.new("L", (100, 80), 255)
    ImageDraw.Draw(image).rectangle((10, 8, 89, 71), fill=0)
    margins = estimate_margins(image)
    assert margins.left <= 11
    assert margins.top <= 9
    assert margins.right <= 11
    assert margins.bottom <= 9


def test_progress_reports_only_selected_operations_in_execution_order(tmp_path):
    source, output = tmp_path / "source.png", tmp_path / "corrected.png"
    Image.new("RGB", (20, 20), "white").save(source)
    messages = []
    apply_correction(
        source,
        0,
        output,
        CorrectionOptions(inversion="off", contrast=True, threshold="local"),
        progress=messages.append,
    )
    assert messages == [
        "Stretching image contrast.",
        "Converting the image to black and white.",
        "Saving the corrected working image.",
    ]


def test_grayscale_contrast_median_and_threshold_are_non_destructive(tmp_path):
    source = tmp_path / "source.png"
    target = tmp_path / "result.png"
    with Image.new("RGB", (40, 30), "white") as image:
        for x in range(10, 30):
            image.putpixel((x, 15), (20, 40, 60))
        image.save(source)
    original = source.read_bytes()

    apply_correction(
        source,
        0,
        target,
        CorrectionOptions(
            grayscale=True,
            inversion="off",
            contrast=True,
            median=True,
            threshold=128,
        ),
    )

    with Image.open(target) as result:
        assert result.size == (40, 30)
        assert result.mode == "1"
    assert source.read_bytes() == original


def test_cancel_during_local_threshold_leaves_no_output(tmp_path, monkeypatch):
    source, target = tmp_path / "source.png", tmp_path / "target.png"
    Image.new("L", (LOCAL_TILE_WIDTH + 20, 20), 128).save(source)
    original = source.read_bytes()
    cancel = Event()
    original_filter = Image.Image.filter

    def filter_then_cancel(image, kernel):
        filtered = original_filter(image, kernel)
        cancel.set()
        return filtered

    monkeypatch.setattr(Image.Image, "filter", filter_then_cancel)
    with pytest.raises(CorrectionCancelled):
        apply_correction(
            source,
            0,
            target,
            CorrectionOptions(inversion="off", threshold="local"),
            cancel=cancel,
        )
    assert not target.exists()
    assert source.read_bytes() == original


def test_cancel_before_start_does_not_touch_source_or_target(tmp_path):
    source, target = tmp_path / "source.png", tmp_path / "existing.png"
    Image.new("L", (20, 20), 128).save(source)
    target.write_bytes(b"existing file")
    original = source.read_bytes()
    cancel = Event()
    cancel.set()
    with pytest.raises(CorrectionCancelled):
        apply_correction(source, 0, target, CorrectionOptions(), cancel=cancel)
    assert source.read_bytes() == original
    assert target.read_bytes() == b"existing file"


def test_cancel_during_deskew_stops_before_writing(tmp_path, monkeypatch):
    source, target = tmp_path / "source.png", tmp_path / "new.png"
    Image.new("L", (50, 50), 128).save(source)
    cancel = Event()
    original_resize = Image.Image.resize

    def resize_then_cancel(image, *args, **kwargs):
        result = original_resize(image, *args, **kwargs)
        cancel.set()
        return result

    monkeypatch.setattr(Image.Image, "resize", resize_then_cancel)
    with pytest.raises(CorrectionCancelled):
        apply_correction(source, 0, target, CorrectionOptions(deskew=True), cancel=cancel)
    assert not target.exists()


def test_cancel_after_writing_removes_only_the_new_output(tmp_path, monkeypatch):
    source, target = tmp_path / "source.png", tmp_path / "target.png"
    Image.new("L", (20, 20), 128).save(source)
    cancel = Event()
    original_save = Image.Image.save

    def save_then_cancel(image, *args, **kwargs):
        original_save(image, *args, **kwargs)
        cancel.set()

    monkeypatch.setattr(Image.Image, "save", save_then_cancel)
    with pytest.raises(CorrectionCancelled):
        apply_correction(
            source,
            0,
            target,
            CorrectionOptions(inversion="off", grayscale=True),
            cancel=cancel,
        )
    assert not target.exists()
    assert source.is_file()


def test_failed_write_removes_partial_output(tmp_path, monkeypatch):
    source, target = tmp_path / "source.png", tmp_path / "target.png"
    Image.new("L", (20, 20), 128).save(source)

    def fail_after_partial_write(_image, stream, **_kwargs):
        stream.write(b"partial")
        raise OSError("disk full")

    monkeypatch.setattr(Image.Image, "save", fail_after_partial_write)
    with pytest.raises(OSError, match="disk full"):
        apply_correction(source, 0, target, CorrectionOptions(inversion="off"))
    assert not target.exists()
    assert source.is_file()


def test_auto_inversion_only_changes_dark_pages(tmp_path):
    dark = tmp_path / "dark.png"
    light = tmp_path / "light.png"
    dark_result = tmp_path / "dark-result.png"
    light_result = tmp_path / "light-result.png"
    Image.new("RGB", (20, 20), (10, 10, 10)).save(dark)
    Image.new("RGB", (20, 20), (245, 245, 245)).save(light)

    apply_correction(dark, 0, dark_result, CorrectionOptions(inversion="auto"))
    apply_correction(light, 0, light_result, CorrectionOptions(inversion="auto"))

    with Image.open(dark_result) as result:
        assert result.getpixel((0, 0)) == (245, 245, 245)
    with Image.open(light_result) as result:
        assert result.getpixel((0, 0)) == (245, 245, 245)


def test_force_inversion_and_content_crop(tmp_path):
    source = tmp_path / "source.png"
    target = tmp_path / "target.png"
    Image.new("RGB", (100, 80), "white").save(source)
    apply_correction(
        source,
        0,
        target,
        CorrectionOptions(inversion="on", content_crop=True),
    )
    with Image.open(target) as result:
        assert result.getpixel((0, 0)) == (0, 0, 0)


def test_correction_honors_manual_turn_and_preserves_original(tmp_path):
    source = tmp_path / "source.png"
    target = tmp_path / "target.png"
    Image.new("RGB", (60, 40), "white").save(source)
    original = source.read_bytes()

    apply_correction(
        source,
        1,
        target,
        CorrectionOptions(grayscale=True),
    )

    with Image.open(target) as result:
        assert result.size == (40, 60)
        assert result.mode == "L"
    assert source.read_bytes() == original


def test_working_image_applies_exif_orientation(tmp_path):
    source = tmp_path / "oriented.jpg"
    image = Image.new("RGB", (40, 20), "white")
    exif = image.getexif()
    exif[274] = 6
    image.save(source, exif=exif)

    with working_image(source, 0) as visible:
        with Image.open(visible) as result:
            assert result.size == (20, 40)
            assert result.getexif().get(274, 1) == 1
    with working_image(source, 1) as visible:
        with Image.open(visible) as result:
            assert result.size == (40, 20)


@pytest.mark.parametrize("orientation", [None, 1])
def test_unrotated_source_is_not_reencoded_or_changed(tmp_path, orientation):
    source = tmp_path / "alpha.png"
    image = Image.new("RGBA", (30, 20), (10, 20, 30, 40))
    if orientation is None:
        image.save(source)
    else:
        exif = image.getexif()
        exif[274] = orientation
        image.save(source, exif=exif)
    original = source.read_bytes()
    with working_image(source, 0) as visible:
        assert visible == source
        assert visible.read_bytes() == original
        with Image.open(visible) as result:
            assert result.mode == "RGBA"
            assert result.getpixel((0, 0)) == (10, 20, 30, 40)
    assert source.read_bytes() == original


def test_otsu_and_manual_threshold_are_distinct(tmp_path):
    source, automatic, manual = (
        tmp_path / name for name in ("source.png", "auto.png", "manual.png")
    )
    image = Image.new("L", (20, 10), 80)
    ImageDraw.Draw(image).rectangle((0, 0, 9, 9), fill=20)
    image.save(source)
    apply_correction(source, 0, automatic, CorrectionOptions(inversion="off", threshold="auto"))
    apply_correction(source, 0, manual, CorrectionOptions(inversion="off", threshold=128))
    with Image.open(automatic) as result:
        assert result.getpixel((2, 2)) == 0
        assert result.getpixel((15, 2)) == 255
    with Image.open(manual) as result:
        assert result.getpixel((15, 2)) == 0


def test_colour_corrections_keep_alpha(tmp_path):
    source, result = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("RGBA", (12, 12), (10, 20, 30, 40)).save(source)
    apply_correction(source, 0, result, CorrectionOptions(inversion="on", contrast=True))
    with Image.open(result) as image:
        assert image.mode == "RGBA"
        assert image.getpixel((0, 0))[3] == 40


def test_grayscale_preserves_rgba_alpha_and_original(tmp_path):
    source, result = tmp_path / "source.png", tmp_path / "result.png"
    image = Image.new("RGBA", (3, 1))
    pixels = [(255, 0, 0, 0), (0, 255, 0, 128), (0, 0, 255, 255)]
    for x, pixel in enumerate(pixels):
        image.putpixel((x, 0), pixel)
    image.save(source)
    original = source.read_bytes()

    apply_correction(source, 0, result, CorrectionOptions(inversion="off", grayscale=True))

    with Image.open(result) as output:
        assert output.mode == "LA"
        assert [output.getpixel((x, 0)) for x in range(3)] == [(76, 0), (150, 128), (29, 255)]
    assert source.read_bytes() == original


@pytest.mark.parametrize("threshold", [128, "auto", "local"])
def test_grayscale_followed_by_black_and_white_discards_alpha(tmp_path, threshold):
    source, result = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("RGBA", (12, 12), (200, 200, 200, 40)).save(source)
    apply_correction(
        source,
        0,
        result,
        CorrectionOptions(inversion="off", grayscale=True, threshold=threshold),
    )
    with Image.open(result) as output:
        assert output.mode == "1"


def test_local_threshold_handles_uneven_lighting_better_than_global(tmp_path):
    source, local, global_result = (tmp_path / name for name in ("in.png", "local.png", "otsu.png"))
    image = Image.new("L", (200, 80), 80)
    draw = ImageDraw.Draw(image)
    draw.rectangle((100, 0, 199, 79), fill=220)
    draw.rectangle((46, 35, 49, 44), fill=50)
    draw.rectangle((146, 35, 149, 44), fill=190)
    image.save(source)
    original = source.read_bytes()
    apply_correction(source, 0, local, CorrectionOptions(inversion="off", threshold="local"))
    apply_correction(source, 0, global_result, CorrectionOptions(inversion="off", threshold="auto"))
    with Image.open(local) as adaptive, Image.open(global_result) as global_image:
        assert adaptive.mode == "1"
        assert [adaptive.getpixel(p) for p in ((20, 40), (47, 40), (120, 40), (147, 40))] == [
            255,
            0,
            255,
            0,
        ]
        assert global_image.getpixel((20, 40)) == 0 or global_image.getpixel((147, 40)) == 255
    assert source.read_bytes() == original


@pytest.mark.parametrize(
    ("size", "level", "expected"),
    [
        ((1, 1), 0, 0),
        ((2, 3), 127, 0),
        ((3, 2), 128, 255),
        ((25, 20), 255, 255),
    ],
)
def test_local_threshold_handles_small_uniform_images(tmp_path, size, level, expected):
    source, result = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("L", size, level).save(source)
    apply_correction(source, 0, result, CorrectionOptions(inversion="off", threshold="local"))
    with Image.open(result) as image:
        assert image.size == size
        assert image.getextrema() == (expected, expected)


def test_local_threshold_tiles_match_full_neighbourhood_at_seams(tmp_path):
    source, result = tmp_path / "source.png", tmp_path / "result.png"
    image = Image.new("L", (LOCAL_TILE_WIDTH + 30, LOCAL_TILE_HEIGHT + 30), 180)
    draw = ImageDraw.Draw(image)
    draw.rectangle((LOCAL_TILE_WIDTH - 3, 5, LOCAL_TILE_WIDTH + 3, image.height - 5), fill=80)
    draw.rectangle((5, LOCAL_TILE_HEIGHT - 3, image.width - 5, LOCAL_TILE_HEIGHT + 3), fill=80)
    image.save(source)
    mean = image.filter(ImageFilter.BoxBlur(LOCAL_RADIUS))
    expected = (
        ImageChops.subtract(mean, image).point(lambda value: 0 if value > 10 else 255).convert("1")
    )
    apply_correction(source, 0, result, CorrectionOptions(inversion="off", threshold="local"))
    with Image.open(result) as actual:
        assert ImageChops.difference(actual.convert("L"), expected.convert("L")).getbbox() is None


def test_local_threshold_at_pixel_limit_uses_bounded_tiles(tmp_path, monkeypatch):
    source, result = tmp_path / "large.png", tmp_path / "result.png"
    Image.new("L", (8000, 5000), 200).save(source)
    sizes = []
    real_filter = Image.Image.filter

    def record_filter(image, image_filter):
        sizes.append(image.size)
        return real_filter(image, image_filter)

    monkeypatch.setattr(Image.Image, "filter", record_filter)
    apply_correction(source, 0, result, CorrectionOptions(inversion="off", threshold="local"))
    assert len(sizes) > 1
    assert all(
        w <= LOCAL_TILE_WIDTH + 2 * LOCAL_RADIUS and h <= LOCAL_TILE_HEIGHT + 2 * LOCAL_RADIUS
        for w, h in sizes
    )
    with Image.open(result) as image:
        assert image.size == (8000, 5000) and image.mode == "1"
        assert image.getpixel((0, 0)) == 255


@pytest.mark.parametrize(("level", "expected"), [(20, 0), (220, 255)])
def test_otsu_handles_uniform_images(tmp_path, level, expected):
    source, output = tmp_path / "source.png", tmp_path / "output.png"
    Image.new("L", (20, 20), level).save(source)
    apply_correction(source, 0, output, CorrectionOptions(inversion="off", threshold="auto"))
    with Image.open(output) as image:
        assert image.getpixel((0, 0)) == expected


def test_deskew_corrects_slanted_lines_and_leaves_blank_alone():
    image = Image.new("L", (500, 300), 255)
    draw = ImageDraw.Draw(image)
    for y in range(70, 250, 30):
        draw.rectangle((50, y, 440, y + 3), fill=0)
    tilted = image.rotate(5, fillcolor=255)
    assert _deskew_angle(tilted) == -5
    assert _deskew_angle(Image.new("L", (100, 100), 255)) == 0


def test_oversized_unrotated_passes_through_but_correction_and_rotation_reject(tmp_path):
    source, target = tmp_path / "large.png", tmp_path / "result.png"
    Image.new("1", (8000, 5001), 1).save(source)
    with working_image(source, 0) as path:
        assert path == source
    with pytest.raises(ValueError, match="limit"), working_image(source, 1):
        pass
    with pytest.raises(ValueError, match="limit"):
        apply_correction(source, 0, target, CorrectionOptions())
    assert not target.exists()


def test_invalid_threshold_is_rejected(tmp_path):
    source = tmp_path / "source.png"
    target = tmp_path / "target.png"
    Image.new("L", (20, 20), 128).save(source)
    try:
        apply_correction(
            source,
            0,
            target,
            CorrectionOptions(threshold=256),
        )
    except ValueError as error:
        assert "Threshold" in str(error)
    else:
        raise AssertionError("Expected an invalid threshold to be rejected")


def test_invalid_inversion_is_rejected():
    with pytest.raises(ValueError, match="Inversion must be"):
        CorrectionOptions(inversion="unexpected")
