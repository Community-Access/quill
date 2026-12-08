"""A phone photo with a second picture inside is a JPEG, and becomes a page.

Recent phones save a JPEG that carries a depth map or preview as a second
picture; Pillow names that format "MPO". Scan refused it as "Choose a single
picture", so the first real iPhone photo sent over Wi-Fi never became a page
while the phone was told it had been sent (2026-12-08).
"""

from PIL import Image

from quill.io.picture_clean_copy import prepare_share_picture
from quill.io.scanning.inbox import import_image


def _phone_photo(path):
    photo = Image.new("RGB", (640, 480), "white")
    depth = Image.new("RGB", (160, 120), "gray")
    photo.save(path, "MPO", save_all=True, append_images=[depth])
    with Image.open(path) as check:
        assert check.format == "MPO" and check.n_frames == 2


def test_a_phone_photo_with_a_second_picture_becomes_a_page(tmp_path):
    source = tmp_path / "phone.jpg"
    _phone_photo(source)
    target = tmp_path / "page.png"
    import_image(source, target, remaining=100_000_000)
    with Image.open(target) as page:
        assert page.format == "PNG" and page.size == (640, 480)


def test_a_phone_photo_can_be_shared_as_a_clean_copy(tmp_path):
    source = tmp_path / "phone.jpg"
    _phone_photo(source)
    prepare_share_picture(source, "JPEG")


def test_an_animated_picture_is_still_refused(tmp_path):
    source = tmp_path / "moving.gif"
    frames = [Image.new("RGB", (40, 40), colour) for colour in ("red", "blue")]
    frames[0].save(source, "GIF", save_all=True, append_images=frames[1:])
    try:
        import_image(source, tmp_path / "page.png", remaining=100_000_000)
    except ValueError as error:
        assert "single picture" in str(error)
    else:
        raise AssertionError("an animated GIF became a page")
