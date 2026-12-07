from PIL import Image

from quill.io.scanning.card_crop import crop_side


def test_sideways_fictional_back_crops_working_pixels_only(tmp_path):
    source, target = tmp_path / "back.png", tmp_path / "working.png"
    with Image.new("RGB", (100, 200), "white") as image:
        image.putpixel((10, 175), (1, 2, 3))
        image.save(source)
    original = source.read_bytes()
    crop_side(source, 1, target, (10, 10, 0, 0))
    with Image.open(target) as result:
        assert result.size == (180, 90)
        assert result.getpixel((4, 0)) == (1, 2, 3)
    assert source.read_bytes() == original
