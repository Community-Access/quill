"""Find separate business cards on a flatbed, privately and conservatively.

This is the same contrasting, complete-margin assumption as card_outline,
applied to multiple colour components and their own rotated outlines. Low
contrast, clipped or merged outlines are not silently treated as distinct
cards. Crops are new images; no source file is touched.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from math import atan2, ceil, cos, floor, hypot, pi, sin
from statistics import median
from typing import cast

from PIL import Image, ImageChops, ImageFilter

from quill.io.ocr import OcrCancelledError

MAX_CARDS = 10
MAX_PIXELS = 40_000_000
_PREVIEW_LIMIT = 1200
_MAX_RUNS = 60_000
type Point = tuple[float, float]
type Bounds = tuple[int, int, int, int]


@dataclass(frozen=True, slots=True)
class CardCrop:
    image: Image.Image
    source_bounds: Bounds


@dataclass(frozen=True, slots=True)
class CardSplitResult:
    cards: tuple[CardCrop, ...]
    warning: str = ""


@dataclass(frozen=True, slots=True)
class _Outline:
    corners: tuple[Point, Point, Point, Point]  # UL, LL, LR, UR, in preview pixels
    width: float
    height: float

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        xs, ys = zip(*self.corners, strict=True)
        return min(xs), min(ys), max(xs), max(ys)


def _check_cancel(cancelled: Callable[[], bool]) -> None:
    if cancelled():
        raise OcrCancelledError("Business card reading stopped.")


def _validate(image: Image.Image) -> None:
    if image.width * image.height > MAX_PIXELS or min(image.size) < 1:
        raise ValueError("Use an image of no more than 40 million pixels for business cards.")


def whole_card(image: Image.Image) -> CardCrop:
    """Explicit single-card mode; does not claim automatic outline detection."""
    _validate(image)
    return CardCrop(image.convert("RGB").copy(), (0, 0, image.width, image.height))


def _foreground(image: Image.Image) -> Image.Image | None:
    # Sample the perimeter rather than trusting one possibly shadowed corner.
    rgb = image.convert("RGB")
    w, h = rgb.size
    pixels = rgb.load()
    if pixels is None:
        return None
    border = [
        cast(tuple[int, int, int], pixels[x, y])
        for x in range(0, w, max(1, w // 64))
        for y in (0, h - 1)
    ] + [
        cast(tuple[int, int, int], pixels[x, y])
        for y in range(0, h, max(1, h // 64))
        for x in (0, w - 1)
    ]
    background = (
        round(median(sample[0] for sample in border)),
        round(median(sample[1] for sample in border)),
        round(median(sample[2] for sample in border)),
    )
    # Don't infer a scanner lid colour from a multicoloured or occupied border.
    if (
        sum(max(abs(s[i] - background[i]) for i in range(3)) <= 25 for s in border)
        < len(border) * 0.9
    ):
        return None
    difference = ImageChops.difference(rgb, Image.new("RGB", rgb.size, background))
    red, green, blue = difference.split()
    largest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    # Median filtering suppresses isolated dust and narrow text marks.
    return largest.point(lambda value: 255 if value > 32 else 0).filter(ImageFilter.MedianFilter(3))


def _components(mask: Image.Image, cancelled: Callable[[], bool]) -> list[tuple[list[Point], int]]:
    """Connected foreground components via horizontal runs (bounded preview)."""
    w, h = mask.size
    data = mask.tobytes()
    runs: list[tuple[int, int, int]] = []
    parent: list[int] = []
    previous: list[int] = []

    def root(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def unite(a: int, b: int) -> None:
        parent[root(a)] = root(b)

    for y in range(h):
        if y % 16 == 0:
            _check_cancel(cancelled)
        row = data[y * w : (y + 1) * w]
        current: list[int] = []
        x = 0
        start_previous = 0
        while (left := row.find(b"\xff", x)) != -1:
            right = row.find(b"\0", left)
            if right == -1:
                right = w
            idx = len(runs)
            if idx >= _MAX_RUNS:
                raise ValueError("The page has too many outlines to separate cards safely.")
            runs.append((left, right, y))
            parent.append(idx)
            current.append(idx)
            while start_previous < len(previous) and runs[previous[start_previous]][1] < left:
                start_previous += 1
            k = start_previous
            while k < len(previous) and runs[previous[k]][0] <= right:
                unite(idx, previous[k])
                k += 1
            x = right
        previous = current

    groups: dict[int, list[Point]] = defaultdict(list)
    areas: dict[int, int] = defaultdict(int)
    for idx, (left, right, y) in enumerate(runs):
        group = root(idx)
        # Include pixel edges instead of centres, for full-margin crops.
        groups[group].extend(((left, y), (left, y + 1), (right, y), (right, y + 1)))
        areas[group] += right - left
    return [(points, areas[key]) for key, points in groups.items()]


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _hull(points: Sequence[Point]) -> list[Point]:
    """Monotone-chain convex hull, removing interior and collinear points."""
    ordered = sorted(set(points))
    lower: list[Point] = []
    upper: list[Point] = []
    for point in ordered:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    for point in reversed(ordered):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    return lower[:-1] + upper[:-1]


def _minimum_rectangle(hull: Sequence[Point]) -> _Outline | None:
    if len(hull) < 4:
        return None
    best: _Outline | None = None
    for a, b in zip(hull, (*hull[1:], hull[0]), strict=True):
        # Keep the initial crop in scanner-relative orientation. Only OCR/QR,
        # not the aspect ratio, decides which of the four quarter-turns is up.
        angle = (atan2(b[1] - a[1], b[0] - a[0]) + pi / 4) % (pi / 2) - pi / 4
        c, s = cos(angle), sin(angle)
        u = [x * c + y * s for x, y in hull]
        v = [-x * s + y * c for x, y in hull]
        left, right, top, bottom = min(u), max(u), min(v), max(v)
        width, height = right - left, bottom - top
        if best is not None and width * height >= best.width * best.height:
            continue

        def point(x: float, y: float, cosine: float = c, sine: float = s) -> Point:
            return x * cosine - y * sine, x * sine + y * cosine

        best = _Outline(
            (point(left, top), point(left, bottom), point(right, bottom), point(right, top)),
            width,
            height,
        )
    return best


def _acceptable(
    outline: _Outline, hull: Sequence[Point], pixels: int, size: tuple[int, int]
) -> bool:
    w, h = size
    left, top, right, bottom = outline.bounds
    if min(left, top, w - right, h - bottom) < 2:
        return False  # no proof of all four edges
    short, long = sorted((outline.width, outline.height))
    if short < 24 or not 1.25 <= long / short <= 2.25:
        return False
    rect_area = outline.width * outline.height
    hull_area = (
        abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(hull, (*hull[1:], hull[0]), strict=True)))
        / 2
    )
    # Reject L-shaped/touching cards rather than making a crop of both.
    return hull_area >= rect_area * 0.92 and pixels >= rect_area * 0.72


def _crop(image: Image.Image, outline: _Outline, preview_size: tuple[int, int]) -> CardCrop:
    sx, sy = image.width / preview_size[0], image.height / preview_size[1]
    # Rectify directly from the original full-resolution RGB source once.
    a, b, c, d = ((x * sx, y * sy) for x, y in outline.corners)
    width = max(1, round(hypot(d[0] - a[0], d[1] - a[1])))
    height = max(1, round(hypot(b[0] - a[0], b[1] - a[1])))
    data = (*a, *b, *c, *d)
    crop = image.transform((width, height), Image.Transform.QUAD, data, Image.Resampling.BICUBIC)
    return CardCrop(
        crop,
        (
            max(0, floor(min(a[0], b[0], c[0], d[0]))),
            max(0, floor(min(a[1], b[1], c[1], d[1]))),
            min(image.width, ceil(max(a[0], b[0], c[0], d[0]))),
            min(image.height, ceil(max(a[1], b[1], c[1], d[1]))),
        ),
    )


def _reading_order(outlines: list[_Outline]) -> list[_Outline]:
    """Group overlapping vertical centres into rows, then read left to right."""
    remaining = sorted(outlines, key=lambda outline: outline.bounds[1])
    ordered: list[_Outline] = []
    while remaining:
        first = remaining.pop(0)
        _, top, _, bottom = first.bounds
        centre = (top + bottom) / 2
        row = [first]
        kept = []
        for candidate in remaining:
            _, other_top, _, other_bottom = candidate.bounds
            other_centre = (other_top + other_bottom) / 2
            if abs(centre - other_centre) <= min(bottom - top, other_bottom - other_top) * 0.5:
                row.append(candidate)
            else:
                kept.append(candidate)
        ordered.extend(sorted(row, key=lambda item: item.bounds[0]))
        remaining = kept
    return ordered


def split_cards(
    image: Image.Image,
    *,
    expected_count: int | None = None,
    cancelled: Callable[[], bool] = lambda: False,
) -> CardSplitResult:
    """Find up to ten complete, contrasting business-card outlines.

    No fallback silently turns a failed multi-card scan into one contact.
    A caller can offer explicit single-card mode using :func:`whole_card`.
    """
    _validate(image)
    if expected_count is not None and not 1 <= expected_count <= MAX_CARDS:
        raise ValueError("Expected card count must be between 1 and 10.")
    _check_cancel(cancelled)
    rgb = image.convert("RGB")
    scale = min(1.0, _PREVIEW_LIMIT / max(rgb.size))
    preview = rgb.resize(
        (max(1, round(rgb.width * scale)), max(1, round(rgb.height * scale))),
        Image.Resampling.LANCZOS,
    )
    mask = _foreground(preview)
    if mask is None:
        return CardSplitResult(
            (),
            "The page edges did not establish a plain contrasting background. "
            "Rescan with space around each card.",
        )
    possible = []
    uncertain = False
    try:
        groups = _components(mask, cancelled)
    except ValueError as error:
        return CardSplitResult((), str(error))
    minimum_area = max(450, preview.width * preview.height * 0.004)
    for points, pixels in groups:
        _check_cancel(cancelled)
        if pixels < minimum_area:
            continue
        hull = _hull(points)
        outline = _minimum_rectangle(hull)
        if outline is not None and _acceptable(outline, hull, pixels, preview.size):
            possible.append(outline)
        else:
            uncertain = True
    if len(possible) > MAX_CARDS:
        return CardSplitResult(
            (),
            "More than ten card-like outlines were found. "
            "Rescan with no more than ten separate cards.",
        )
    if not possible:
        return CardSplitResult(
            (),
            "No separate, complete card outlines were found. "
            "Rescan with space around each card and a contrasting background.",
        )
    cards = tuple(_crop(rgb, item, preview.size) for item in _reading_order(possible))
    _check_cancel(cancelled)
    warnings = []
    if uncertain:
        warnings.append(
            "Some outlines could not safely be separated. Cards may be touching or clipped."
        )
    if expected_count is not None and len(cards) != expected_count:
        warnings.append(f"Expected {expected_count} cards but found {len(cards)}.")
    if warnings:
        warnings.append("Check the card count before continuing, or rescan.")
    return CardSplitResult(cards, " ".join(warnings))
