"""Coordinate provenance for Scan images, using pixel-edge coordinates."""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

from PIL import Image

if TYPE_CHECKING:
    from quill.io.scanning.document import ScanPage

MAX_PIXELS = 40_000_000
MAX_STEPS = 512
EPSILON = 1e-7
Point = tuple[float, float]
Size = tuple[int, int]
Step = tuple
POSITION_UNAVAILABLE = "Position unavailable for this image or text."


def _size(value: object) -> Size:
    if (
        not isinstance(value, (tuple, list))
        or len(value) != 2
        or any(type(n) is not int or n <= 0 for n in value)
        or value[0] * value[1] > MAX_PIXELS
    ):
        raise ValueError("Invalid image geometry size")
    return value[0], value[1]


def _rotation_size(size: Size, angle: int) -> Size:
    w, h = size
    c, s = round(math.cos(math.radians(angle)), 15), round(math.sin(math.radians(angle)), 15)
    points = [(0, 0), (w, 0), (w, h), (0, h)]
    xs = [w / 2 + c * (x - w / 2) + s * (y - h / 2) for x, y in points]
    ys = [h / 2 - s * (x - w / 2) + c * (y - h / 2) for x, y in points]
    return math.ceil(max(xs)) - math.floor(min(xs)), math.ceil(max(ys)) - math.floor(min(ys))


def _end_size(size: Size, step: Step) -> Size:
    w, h = size
    if step[0] == "orientation" and len(step) == 2 and type(step[1]) is int:
        if step[1] in (2, 3, 4):
            return size
        if step[1] in (5, 6, 7, 8):
            return h, w
    if step[0] == "crop" and len(step) == 5 and all(type(v) is int for v in step[1:]):
        left, top, right, bottom = step[1:]
        if 0 <= left < right <= w and 0 <= top < bottom <= h:
            return right - left, bottom - top
    if step[0] == "deskew" and len(step) == 4 and all(type(v) is int for v in step[1:]):
        angle, out_w, out_h = step[1:]
        if -8 <= angle <= 8 and angle and _rotation_size(size, angle) == (out_w, out_h):
            return _size((out_w, out_h))
    raise ValueError("Unsupported or invalid image transform")


def _orient(point: Point, size: Size, orientation: int) -> Point:
    x, y = point
    w, h = size
    return {
        2: (w - x, y),
        3: (w - x, h - y),
        4: (x, h - y),
        5: (y, x),
        6: (h - y, x),
        7: (h - y, w - x),
        8: (y, w - x),
    }[orientation]


def _inside(point: Point, size: Size) -> bool:
    if not isinstance(point, (tuple, list)) or len(point) != 2:
        return False
    x, y = point
    return (
        type(x) in (int, float)
        and type(y) in (int, float)
        and math.isfinite(x)
        and math.isfinite(y)
        and -EPSILON <= x <= size[0] + EPSILON
        and -EPSILON <= y <= size[1] + EPSILON
    )


@dataclass(frozen=True)
class ImageGeometry:
    """Original-to-working transform; cropped or padded regions are unavailable."""

    origin: str
    original_size: Size
    steps: tuple[Step, ...] = ()
    original_digest: str = ""
    working_digest: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.origin, str) or not re.fullmatch(r"[0-9a-f]{32}", self.origin):
            raise ValueError("Invalid geometry origin")
        _size(self.original_size)
        if any(
            not isinstance(digest, str) or (digest and not re.fullmatch(r"[0-9a-f]{64}", digest))
            for digest in (self.original_digest, self.working_digest)
        ):
            raise ValueError("Invalid image geometry fingerprint")
        if bool(self.original_digest) != bool(self.working_digest):
            raise ValueError("Incomplete image geometry fingerprint")
        if not isinstance(self.steps, tuple) or len(self.steps) > MAX_STEPS:
            raise ValueError("Invalid image transform history")
        size = self.original_size
        for step in self.steps:
            if not isinstance(step, tuple) or not step:
                raise ValueError("Invalid image transform")
            size = _end_size(size, step)

    @property
    def size(self) -> Size:
        size = self.original_size
        for step in self.steps:
            size = _end_size(size, step)
        return size

    def append(self, *steps: Step) -> ImageGeometry:
        return ImageGeometry(
            self.origin,
            self.original_size,
            self.steps + tuple(steps),
            self.original_digest,
            self.working_digest,
        )

    def with_working_image(self, path: Path) -> ImageGeometry:
        if not self.original_digest:
            raise ValueError("Original image identity is unavailable")
        size, orientation, digest = _inspect_image(path)
        if size != self.size or orientation != 1:
            raise ValueError("Working image does not match its geometry")
        return ImageGeometry(
            self.origin, self.original_size, self.steps, self.original_digest, digest
        )

    def to_json(self) -> dict:
        result = {"origin": self.origin, "size": list(self.original_size), "steps": self.steps}
        if self.original_digest:
            result["original_digest"] = self.original_digest
            result["working_digest"] = self.working_digest
        return result

    @classmethod
    def from_json(cls, raw: object) -> ImageGeometry:
        if not isinstance(raw, dict):
            raise ValueError("Invalid image geometry")
        steps = raw.get("steps")
        if not isinstance(steps, list) or len(steps) > MAX_STEPS:
            raise ValueError("Invalid image transform history")
        if any(not isinstance(step, list) for step in steps):
            raise ValueError("Invalid image transform")
        origin = raw.get("origin")
        if not isinstance(origin, str):
            raise ValueError("Invalid geometry origin")
        return cls(
            origin,
            _size(raw.get("size")),
            tuple(tuple(step) for step in steps),
            raw.get("original_digest", ""),
            raw.get("working_digest", ""),
        )

    def point(self, point: Point, *, inverse: bool = False) -> Point | None:
        sizes = [self.original_size]
        for step in self.steps:
            sizes.append(_end_size(sizes[-1], step))
        if not _inside(point, sizes[-1] if inverse else sizes[0]):
            return None
        indices = range(len(self.steps) - 1, -1, -1) if inverse else range(len(self.steps))
        x, y = point
        for index in indices:
            step, before, after = self.steps[index], sizes[index], sizes[index + 1]
            if step[0] == "orientation":
                orientation = step[1]
                if inverse:
                    orientation = {6: 8, 8: 6}.get(orientation, orientation)
                x, y = _orient((x, y), after if inverse else before, orientation)
            elif step[0] == "crop":
                sign = 1 if inverse else -1
                x, y = x + sign * step[1], y + sign * step[2]
            else:
                angle = math.radians(step[1])
                c, s = round(math.cos(angle), 15), round(math.sin(angle), 15)
                if inverse:
                    x, y = x - after[0] / 2, y - after[1] / 2
                    x, y = c * x - s * y + before[0] / 2, s * x + c * y + before[1] / 2
                else:
                    x, y = x - before[0] / 2, y - before[1] / 2
                    x, y = c * x + s * y + after[0] / 2, -s * x + c * y + after[1] / 2
            if not _inside((x, y), before if inverse else after):
                return None
        return x, y

    def polygon(
        self, points: tuple[Point, ...], *, inverse: bool = False
    ) -> tuple[Point, ...] | None:
        mapped = []
        for point in points:
            result = self.point(point, inverse=inverse)
            if result is None:
                return None
            mapped.append(result)
        return tuple(mapped)


def _inspect_image(path: Path) -> tuple[Size, int, str]:
    def signature(stat: os.stat_result) -> tuple[int, int, int, int, int]:
        return stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_dev, stat.st_ino

    digest = sha256()
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
        stream.seek(0)
        with Image.open(stream) as image:
            size = _size(image.size)
            orientation = image.getexif().get(274, 1)
            after = os.fstat(stream.fileno())
    path_info = path.stat()
    if signature(before) != signature(after) or (
        after.st_size,
        after.st_mtime_ns,
        after.st_dev,
        after.st_ino,
    ) != (path_info.st_size, path_info.st_mtime_ns, path_info.st_dev, path_info.st_ino):
        raise OSError("Image changed while checking its identity")
    if type(orientation) is not int:
        raise ValueError("Invalid image orientation")
    return size, orientation, digest.hexdigest()


def working_geometry(page: ScanPage, turns: int | None = None) -> ImageGeometry | None:
    """Resolve the current image and EXIF/quarter turns; unknown replacements fail closed."""
    try:
        original_size, orientation, original_digest = _inspect_image(page.image)
        geometry: ImageGeometry | None
        if page.replacement is None:
            geometry = ImageGeometry(
                page.page_id, original_size, (), original_digest, original_digest
            )
            if orientation in range(2, 9):
                geometry = geometry.append(("orientation", orientation))
        else:
            geometry = page.geometry
            if (
                geometry is None
                or geometry.origin != page.page_id
                or geometry.original_size != original_size
                or not geometry.original_digest
                or geometry.original_digest != original_digest
            ):
                return None
            size, replacement_orientation, digest = _inspect_image(page.replacement)
            if (
                size != geometry.size
                or replacement_orientation != 1
                or digest != geometry.working_digest
            ):
                return None
        quarter = page.turns if turns is None else turns
        if quarter not in range(4):
            return None
        return geometry.append(("orientation", (6, 3, 8)[quarter - 1])) if quarter else geometry
    except (OSError, ValueError, TypeError):
        return None


def map_between(
    source: ImageGeometry | None, target: ImageGeometry | None, points: tuple[Point, ...]
) -> tuple[Point, ...] | None:
    """Map a selection or correction target without inventing clipped positions."""
    if (
        source is None
        or target is None
        or not points
        or source.origin != target.origin
        or source.original_size != target.original_size
        or not source.original_digest
        or source.original_digest != target.original_digest
    ):
        return None
    original = source.polygon(points, inverse=True)
    return target.polygon(original) if original is not None else None


def box_polygon(bounds: tuple[float, float, float, float]) -> tuple[Point, ...] | None:
    if not isinstance(bounds, (tuple, list)) or len(bounds) != 4:
        return None
    left, top, right, bottom = bounds
    if (
        not all(type(value) in (int, float) and math.isfinite(value) for value in bounds)
        or right <= left
        or bottom <= top
    ):
        return None
    return ((left, top), (right, top), (right, bottom), (left, bottom))


def reading_line_location(
    page: ScanPage, index: int, *, original: bool = False
) -> tuple[Point, ...] | None:
    """Map a current OCR line's bounding quadrilateral, or return unavailable."""
    reading = page.reading
    if (
        reading is None
        or reading.geometry is None
        or page.text_image_stale
        or page.corrected != reading.text
        or type(index) is not int
        or not 0 <= index < len(reading.lines)
    ):
        return None
    bounds = reading.lines[index].bounds
    if bounds is None:
        return None
    current = working_geometry(page)
    source = reading.geometry
    if (
        current is None
        or source.origin != current.origin
        or source.original_size != current.original_size
        or not source.original_digest
        or source.original_digest != current.original_digest
        or source.working_digest != current.working_digest
    ):
        return None
    polygon = box_polygon(bounds)
    if polygon is None:
        return None
    in_original = source.polygon(polygon, inverse=True)
    if in_original is None:
        return None
    return in_original if original else current.polygon(in_original)
