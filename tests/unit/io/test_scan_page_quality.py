"""Scan looks at a picture before reading it (qs.md Part 5): blank, repeated, cut off, tilted.

Every page here is drawn: white paper and black bars for lines of text.
"""

from PIL import Image, ImageDraw

from quill.io.scanning import page_quality


def page(tmp_path, name="page.png", lines=True, shift=0, tilt=0, size=(850, 1100)):
    image = Image.new("L", size, 255)
    draw = ImageDraw.Draw(image)
    if lines:
        for y in range(150, 950, 40):
            draw.rectangle((120 + shift, y, 730 + shift, y + 14), fill=0)
    if tilt:
        image = image.rotate(tilt, fillcolor=255, expand=False)
    path = tmp_path / name
    image.save(path)
    return path


def test_a_white_sheet_is_blank(tmp_path):
    looked = page_quality.look(page(tmp_path, lines=False))
    assert looked.blank
    assert looked.cut_edges == () and looked.tilt == 0
    assert looked.placement_sentence() == ""


def test_skip_only_near_white_pixels_before_thumbnail(tmp_path):
    for mode, paper in [("1", 255), ("L", 254), ("RGB", (252, 255, 255))]:
        image = Image.new(mode, (850, 1100), paper)
        path = tmp_path / f"paper-{mode}.png"
        image.save(path)
        assert page_quality.look(path).blank
        image.putpixel((0, 0), 0)
        image.save(path)
        assert not page_quality.look(path).blank


def test_a_well_placed_page_says_nothing(tmp_path):
    looked = page_quality.look(page(tmp_path))
    assert not looked.blank
    assert looked.cut_edges == ()
    assert abs(looked.tilt) < page_quality.TILT_WORTH_SAYING
    assert looked.placement_sentence() == ""


def test_text_running_off_the_right_edge(tmp_path):
    looked = page_quality.look(page(tmp_path, shift=200))
    assert looked.cut_edges == ("right",)
    assert looked.placement_sentence() == (
        "The right edge looks cut off. Move the paper left and scan again."
    )


def test_a_tilted_page_is_noticed_and_its_direction_said(tmp_path):
    looked = page_quality.look(page(tmp_path, tilt=5))
    assert abs(looked.tilt) >= 3
    assert "tilted about" in looked.placement_sentence()
    other = page_quality.look(page(tmp_path, name="other.png", tilt=-5))
    assert (looked.tilt > 0) != (other.tilt > 0)


def test_the_same_sheet_twice_and_a_different_sheet(tmp_path):
    first = page_quality.look(page(tmp_path, name="a.png"))
    again = page_quality.look(page(tmp_path, name="b.png"))
    different = page_quality.look(page(tmp_path, name="c.png", shift=-80, size=(850, 1100)))
    assert page_quality.same_sheet(first.fingerprint, again.fingerprint)
    blank = page_quality.look(page(tmp_path, name="d.png", lines=False))
    assert not page_quality.same_sheet(first.fingerprint, blank.fingerprint)
    assert different.fingerprint != first.fingerprint


def test_a_picture_too_small_to_have_margins_is_looked_at_without_error(tmp_path):
    for size in ((1, 1), (2, 40), (40, 2)):
        path = tmp_path / f"tiny-{size[0]}x{size[1]}.png"
        Image.new("RGB", size, "black").save(path)
        seen = page_quality.look(path)
        assert seen.cut_edges == () and seen.tilt == 0
    small = tmp_path / "small-8x8.png"  # has margins: looked at in full, never raises
    Image.new("RGB", (8, 8), "black").save(small)
    page_quality.look(small)
