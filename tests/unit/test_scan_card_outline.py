from io import BytesIO

from PIL import Image, ImageDraw, PngImagePlugin

from quill.io.scanning.card_outline import estimate_bounds, render_outline


def test_source_markers_inside_and_outside_cannot_enter_diagnostic(tmp_path):
    encoded = []
    for variant in (0, 1):
        path = tmp_path / f"fixture-{variant}.png"
        with Image.new("RGB", (400, 300), "black") as image:
            draw = ImageDraw.Draw(image)
            draw.rectangle((80, 45, 319, 254), fill="white")
            draw.text((140, 160), f"INSIDE-{variant}", fill="red")
            draw.text((5, 10), f"OUTSIDE-{variant}", fill="navy")
            metadata = PngImagePlugin.PngInfo()
            metadata.add_text("raw-ocr", f"PRIVATE-{variant}")
            image.save(path, pnginfo=metadata)
        bounds = estimate_bounds(path)
        assert bounds is not None
        encoded.append(render_outline(bounds))
    assert encoded[0] == encoded[1]
    with Image.open(BytesIO(encoded[0])) as check:
        assert check.mode == "RGB" and check.size == (201, 201)
        assert not check.info
        assert set(check.getdata()) == {(0, 0, 0), (255, 255, 255)}
        assert check.getpixel((100, 100)) == (255, 255, 255)


def test_clipped_side_has_no_diagnostic(tmp_path):
    path = tmp_path / "clipped.png"
    image = Image.new("RGB", (100, 100), "black")
    ImageDraw.Draw(image).rectangle((0, 15, 70, 90), fill="white")
    image.save(path)
    assert estimate_bounds(path) is None
