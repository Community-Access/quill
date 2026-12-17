"""Produce an opaque diagram from coarse local geometry; never encode source pixels."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw, ImageFilter


@dataclass(frozen=True)
class CardBounds:
    left: int
    top: int
    right: int
    bottom: int


def estimate_bounds(source: Path) -> CardBounds | None:
    """Accept an isolated, contrasting rectangle with four complete margins."""
    with Image.open(source) as image:
        if image.width * image.height > 40_000_000:
            return None
        gray = image.convert("L").resize((100, 100)).filter(ImageFilter.MedianFilter(5))
    pixels = gray.tobytes()  # Mode L stores one unsigned byte per pixel.
    corners = [pixels[100 * y + x] for x in (0, 99) for y in (0, 99)]
    if max(corners) - min(corners) > 18:
        return None
    background = median(corners)
    mask = gray.point(lambda value: 255 if abs(value - background) > 45 else 0)
    box = mask.getbbox()
    if box is None:
        return None
    left, top, right, bottom = box
    if min(left, top, 100 - right, 100 - bottom) < 3 or min(right - left, bottom - top) < 20:
        return None
    if mask.crop(box).histogram()[255] < (right - left) * (bottom - top) * 0.95:
        return None
    return CardBounds(*(round(v / 5) * 5 for v in box))


def render_outline(bounds: CardBounds) -> bytes:
    """Accept only four quantized coordinates; generate a fresh fixed-size RGB PNG."""
    coords = (bounds.left, bounds.top, bounds.right, bounds.bottom)
    if any(type(n) is not int or n not in range(5, 100, 5) for n in coords):
        raise ValueError("A complete coarse rectangle is required.")
    if min(bounds.right - bounds.left, bounds.bottom - bounds.top) < 20:
        raise ValueError("The rectangle is too small.")
    with Image.new("RGB", (201, 201), "white") as canvas, BytesIO() as stream:
        ImageDraw.Draw(canvas).rectangle(tuple(v * 2 for v in coords), outline="black", width=2)
        canvas.save(stream, format="PNG")
        return stream.getvalue()
