"""Explicit, private working-image corrections for QUILL Scan."""

from collections.abc import Callable
from dataclasses import dataclass
from math import ceil, cos, radians, sin
from pathlib import Path
from threading import Event
from typing import Literal

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

from quill.core.error_codes import CodedError
from quill.io.scanning.working_page import working_image

PIXEL_LIMIT = 40_000_000
LOCAL_RADIUS = 15
LOCAL_OFFSET = 10
LOCAL_TILE_WIDTH = 2048
LOCAL_TILE_HEIGHT = 512
#: Brightness is a percentage either way: -100 is black, 100 doubles every tone.
BRIGHTNESS_LIMIT = 100
#: A mirror is an EXIF orientation (2 left-right, 4 top-bottom), which is how
#: the geometry already maps a point through one; each is its own inverse.
FLIP_ORIENTATION = {"horizontal": 2, "vertical": 4}


@dataclass(frozen=True, slots=True)
class MarginEstimate:
    left: int
    top: int
    right: int
    bottom: int

    def as_percent(self, width: int, height: int) -> tuple[int, int, int, int]:
        left = round(self.left * 100 / max(1, width))
        top = round(self.top * 100 / max(1, height))
        right = round(self.right * 100 / max(1, width))
        bottom = round(self.bottom * 100 / max(1, height))
        return left, top, right, bottom


def estimate_margins(image: Image.Image) -> MarginEstimate:
    """Estimate left/top/right/bottom plain-background margins in pixels."""
    gray = ImageOps.grayscale(image)
    extrema = gray.getextrema()
    if extrema is None or extrema[0] == extrema[1]:
        return MarginEstimate(0, 0, 0, 0)
    box = _content_box(image)
    if box is None:
        return MarginEstimate(0, 0, 0, 0)
    left, top, right, bottom = box
    return MarginEstimate(left, top, max(0, image.width - right), max(0, image.height - bottom))


class CorrectionCancelled(CodedError):
    """Image correction was cancelled before it could be applied."""

    code = "QUILL-IO-SCAN-CORRECTION-CANCELLED"


def _check_cancel(cancel: Event | None) -> None:
    if cancel is not None and cancel.is_set():
        raise CorrectionCancelled("Image correction stopped.")


@dataclass(frozen=True)
class CorrectionOptions:
    grayscale: bool = False
    inversion: Literal["off", "auto", "on"] = "auto"
    contrast: bool = False
    median: bool = False
    deskew: bool = False
    content_crop: bool = False
    threshold: int | Literal["auto", "local"] | None = None
    #: Mirror the picture first: "" leaves it, "horizontal" swaps left and
    #: right, "vertical" swaps top and bottom (a page captured backwards).
    flip: Literal["", "horizontal", "vertical"] = ""
    #: Lighten (positive) or darken (negative) by this percentage; 0 leaves it.
    brightness: int = 0

    def __post_init__(self) -> None:
        if self.inversion not in ("off", "auto", "on"):
            raise ValueError("Inversion must be 'off', 'auto', or 'on'.")
        if self.flip not in ("", *FLIP_ORIENTATION):
            raise ValueError("Flip must be '', 'horizontal', or 'vertical'.")
        if type(self.brightness) is not int or abs(self.brightness) > BRIGHTNESS_LIMIT:
            raise ValueError("Brightness must be a whole percentage from -100 through 100.")

    @property
    def changes_anything(self) -> bool:
        """Whether applying these options can change the picture at all."""
        return bool(
            self.grayscale
            or self.inversion != "off"
            or self.contrast
            or self.median
            or self.deskew
            or self.content_crop
            or self.threshold is not None
            or self.flip
            or self.brightness
        )


def _otsu_level(gray: Image.Image) -> int:
    """Choose a split that maximizes the separation of the two tone groups."""
    counts = gray.histogram()
    total = sum(counts)
    weighted_total = sum(level * count for level, count in enumerate(counts))
    lower_count = lower_sum = 0
    best_score = -1.0
    best_level = 127
    for level, count in enumerate(counts):
        lower_count += count
        lower_sum += level * count
        upper_count = total - lower_count
        if not lower_count or not upper_count:
            continue
        difference = lower_sum * total - weighted_total * lower_count
        score = difference * difference / (lower_count * upper_count)
        if score > best_score:
            best_score, best_level = score, level
    # Uniform images have no two classes; keep the usual black/white midpoint.
    return best_level


def _deskew_angle(gray: Image.Image, cancel: Event | None = None) -> int:
    """Choose the whole-degree page tilt whose horizontal ink bands are clearest."""
    preview = gray.copy()
    preview.thumbnail((900, 900), Image.Resampling.BOX)
    ink = ImageOps.invert(preview).point(lambda value: 255 if value > 35 else 0)
    best = -1.0
    best_angle = 0
    for angle in sorted(range(-8, 9), key=abs):
        _check_cancel(cancel)
        turned = ink.rotate(angle, fillcolor=0) if angle else ink
        values = turned.resize((1, turned.height), Image.Resampling.BOX).tobytes()
        mean = sum(values) / max(1, len(values))
        spread = sum((value - mean) ** 2 for value in values) / max(1, len(values))
        if spread > best * 1.02:
            best, best_angle = spread, angle
    return best_angle


def _content_box(image: Image.Image) -> tuple[int, int, int, int] | None:
    gray = ImageOps.grayscale(image)
    low, high = gray.getextrema()
    if not isinstance(low, int) or not isinstance(high, int):
        raise ValueError("Could not measure grayscale image.")
    if low == high:
        return None
    border = max(1, int(min(gray.width, gray.height) * 0.01))
    samples: list[int] = []
    for box in (
        (0, 0, gray.width, border),
        (0, gray.height - border, gray.width, gray.height),
        (0, 0, border, gray.height),
        (gray.width - border, 0, gray.width, gray.height),
    ):
        samples.extend(gray.crop(box).tobytes())
    samples.sort()
    baseline = samples[len(samples) // 2]
    difference = ImageChops.difference(gray, Image.new("L", gray.size, baseline))
    threshold = max(18, min(70, high - low) // 3)
    mask = difference.point(lambda value: 255 if value >= threshold else 0)
    content = mask.getbbox()
    if content is None:
        return None
    left, top, right, bottom = content
    pad = max(2, int(min(gray.width, gray.height) * 0.012))
    left = max(0, left - pad)
    top = max(0, top - pad)
    right = min(gray.width, right + pad)
    bottom = min(gray.height, bottom + pad)
    if right - left >= gray.width or bottom - top >= gray.height:
        return None
    if right - left < 8 or bottom - top < 8:
        return None
    return left, top, right, bottom


def _map_colour(image: Image.Image, operation: Callable[[Image.Image], Image.Image]) -> Image.Image:
    if image.mode != "RGBA":
        return operation(image)
    alpha = image.getchannel("A")
    result = operation(image.convert("RGB"))
    result.putalpha(alpha)
    return result


def _local_threshold(image: Image.Image, cancel: Event | None = None) -> Image.Image:
    """Threshold against a 31-pixel neighbourhood, using overlapping tiles."""
    width, height = image.size
    result = Image.new("1", (width, height), 255)
    lowest, highest = 255, 0
    for top in range(0, height, LOCAL_TILE_HEIGHT):
        bottom = min(height, top + LOCAL_TILE_HEIGHT)
        for left in range(0, width, LOCAL_TILE_WIDTH):
            _check_cancel(cancel)
            right = min(width, left + LOCAL_TILE_WIDTH)
            x0, y0 = max(0, left - LOCAL_RADIUS), max(0, top - LOCAL_RADIUS)
            x1, y1 = min(width, right + LOCAL_RADIUS), min(height, bottom + LOCAL_RADIUS)
            gray = ImageOps.grayscale(image.crop((x0, y0, x1, y1)))
            low, high = gray.getextrema()
            if not isinstance(low, int) or not isinstance(high, int):
                raise ValueError("Could not measure grayscale image.")
            lowest, highest = min(lowest, low), max(highest, high)
            mean = gray.filter(ImageFilter.BoxBlur(LOCAL_RADIUS))
            difference = ImageChops.subtract(mean, gray)
            binary = difference.point(lambda value: 0 if value > LOCAL_OFFSET else 255)
            inner = (left - x0, top - y0, right - x0, bottom - y0)
            result.paste(binary.crop(inner).convert("1"), (left, top))
    if lowest == highest:
        result.paste(0 if lowest < 128 else 255, (0, 0, width, height))
    return result


def apply_correction(
    source: Path,
    turns: int,
    target: Path,
    options: CorrectionOptions,
    *,
    cancel: Event | None = None,
    progress: Callable[[str], None] | None = None,
) -> tuple:
    """Apply chosen corrections to an oriented private working copy."""

    def report(message: str) -> None:
        _check_cancel(cancel)
        if progress is not None:
            progress(message)

    _check_cancel(cancel)
    with Image.open(source) as source_image:
        if source_image.width * source_image.height > PIXEL_LIMIT:
            raise ValueError("Image exceeds the 40-million-pixel page limit.")
    with working_image(source, turns) as oriented, Image.open(oriented) as opened:
        _check_cancel(cancel)
        steps: list[tuple] = []
        if opened.width * opened.height > PIXEL_LIMIT:
            raise ValueError("Image exceeds the 40-million-pixel page limit.")
        image = opened.copy()
        if image.mode not in ("L", "RGB", "RGBA"):
            has_alpha = "A" in image.getbands() or "transparency" in image.info
            image = image.convert("RGBA" if has_alpha else "RGB")

        if options.flip:
            report(f"Flipping the image {options.flip}ly.")
            method = (
                Image.Transpose.FLIP_LEFT_RIGHT
                if options.flip == "horizontal"
                else Image.Transpose.FLIP_TOP_BOTTOM
            )
            image = image.transpose(method)
            steps.append(("orientation", FLIP_ORIENTATION[options.flip]))

        if options.deskew:
            report("Estimating and correcting page tilt.")
            angle = _deskew_angle(ImageOps.grayscale(image), cancel)
            if angle:
                radians_angle = radians(angle)
                cosine, sine = abs(cos(radians_angle)), abs(sin(radians_angle))
                w = ceil(image.width * cosine + image.height * sine) + 2
                h = ceil(image.height * cosine + image.width * sine) + 2
                if w * h > PIXEL_LIMIT:
                    raise ValueError(
                        "Straightened image may exceed the 40-million-pixel page limit."
                    )
                image = image.rotate(
                    angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor="white"
                )
                steps.append(("deskew", angle, *image.size))

        _check_cancel(cancel)
        if options.inversion == "on":
            report("Inverting the image.")
            image = _map_colour(image, ImageOps.invert)
        elif options.inversion == "auto":
            report("Checking whether the image needs inversion.")
            gray = ImageOps.grayscale(image)
            histogram = gray.histogram()
            mean = sum(value * count for value, count in enumerate(histogram)) / max(
                1, sum(histogram)
            )
            if mean < 128:
                image = _map_colour(image, ImageOps.invert)

        _check_cancel(cancel)
        if options.brightness:
            report("Changing image brightness.")
            factor = 1 + options.brightness / 100
            image = _map_colour(image, lambda tone: ImageEnhance.Brightness(tone).enhance(factor))

        _check_cancel(cancel)
        if options.contrast:
            report("Stretching image contrast.")
            image = _map_colour(image, lambda color: ImageOps.autocontrast(color, cutoff=1))
        _check_cancel(cancel)
        if options.median:
            report("Removing image noise.")
            image = image.filter(ImageFilter.MedianFilter(size=3))

        _check_cancel(cancel)
        if options.content_crop:
            report("Finding page content to crop.")
            box = _content_box(image)
            if box is not None:
                image = image.crop(box)
                steps.append(("crop", *box))

        _check_cancel(cancel)
        if options.grayscale:
            report("Converting the image to grayscale.")
            image = image.convert("LA") if image.mode == "RGBA" else ImageOps.grayscale(image)

        if options.threshold is not None:
            report("Converting the image to black and white.")
            if options.threshold == "local":
                image = _local_threshold(image, cancel)
            elif options.threshold == "auto":
                gray = ImageOps.grayscale(image)
                level = _otsu_level(gray)
                image = gray.point(lambda value: 255 if value > level else 0).convert("1")
            elif type(options.threshold) is not int or not 0 <= options.threshold <= 255:
                raise ValueError("Threshold must be from 0 through 255.")
            else:
                gray = ImageOps.grayscale(image)
                image = gray.point(
                    lambda value, level=options.threshold: 255 if value >= level else 0
                ).convert("1")

        if image.width * image.height > PIXEL_LIMIT:
            raise ValueError("Corrected image exceeds the 40-million-pixel page limit.")
        report("Saving the corrected working image.")
        stream = target.open("xb")
        try:
            with stream:
                image.save(stream, format="PNG")
            _check_cancel(cancel)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        return tuple(steps)
