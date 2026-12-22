"""Apply explicitly chosen edge insets to an oriented private working image."""

from pathlib import Path

from PIL import Image

from quill.io.scanning.working_page import working_image


def crop_side(source: Path, turns: int, target: Path, margins: tuple[int, ...]) -> tuple:
    if len(margins) != 4 or any(not 0 <= value < 100 for value in margins):
        raise ValueError("Enter four percentages between 0 and 99.")
    left, top, right, bottom = margins
    if left + right >= 100 or top + bottom >= 100:
        raise ValueError("Leave part of the picture between opposite edges.")
    with working_image(source, turns) as oriented, Image.open(oriented) as image:
        w, h = image.size
        if w * h > 40_000_000:
            raise ValueError("Image exceeds the page limit.")
        box = (w * left // 100, h * top // 100, w - w * right // 100, h - h * bottom // 100)
        with image.crop(box) as cropped:
            stream = target.open("xb")
            try:
                with stream:
                    cropped.save(stream, format="PNG")
            except BaseException:
                target.unlink(missing_ok=True)
                raise
        return (("crop", *box),)
