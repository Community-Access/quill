"""Conservative observed storm movement; never a forecast."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from quill.core.weather.geo import bearing_degrees, direction_word, distance_km

_MAX_AGE = timedelta(minutes=8)
_MIN_LEG = 1.8
_MAX_SPEED = 150.0
_MIN_SPEED = 20.0
_MIN_NEIGHBOR_SPACE = 12.0


@dataclass(frozen=True, slots=True)
class Cell:
    center: tuple[float, float]
    area: float
    extent: float


@dataclass(frozen=True, slots=True)
class Frame:
    time: datetime
    cells: dict[str, Cell]


@dataclass(frozen=True, slots=True)
class Motion:
    direction: str
    minutes: float


def _cell(geometry: object) -> Cell:
    """Area-weighted outer-ring centroid in a local cylindrical approximation.

    Reject holes, nonfinite coordinates, geographically large or degenerate
    polygons; approximating large or irregular shapes would be misleading.
    """
    if not isinstance(geometry, dict) or geometry.get("type") != "Polygon":
        raise ValueError("unsupported geometry")
    rings = geometry.get("coordinates")
    if not isinstance(rings, list) or len(rings) != 1:
        raise ValueError("unsupported storm polygon rings")
    ring = rings[0]
    if not isinstance(ring, list) or len(ring) < 4 or ring[0] != ring[-1]:
        raise ValueError("unclosed storm polygon")
    coordinates: list[tuple[float, float]] = []
    for point in ring:
        if (
            not isinstance(point, list)
            or len(point) != 2
            or any(type(v) not in (int, float) for v in point)
            or not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90)
        ):
            raise ValueError("invalid storm coordinate")
        coordinates.append((float(point[0]), float(point[1])))
    x0, y0 = coordinates[0]
    xscale = 111.195 * math.cos(math.radians(y0))
    if xscale < 10:
        raise ValueError("outside local projection range")
    points = [((x - x0) * xscale, (y - y0) * 111.195) for x, y in coordinates]
    if any(abs(x) > 100 or abs(y) > 100 for x, y in points):
        raise ValueError("storm polygon too large for local analysis")
    extent = max(math.hypot(x, y) for x, y in points)
    s = total_x = total_y = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:], strict=False):
        cross = x1 * y2 - x2 * y1
        s += cross
        total_x += (x1 + x2) * cross
        total_y += (y1 + y2) * cross
    if not (1 <= abs(s / 2) <= 3000):
        raise ValueError("degenerate or oversized storm polygon")
    center_x, center_y = total_x / (3 * s), total_y / (3 * s)
    if not (
        min(x for x, _ in points) <= center_x <= max(x for x, _ in points)
        and min(y for _, y in points) <= center_y <= max(y for _, y in points)
    ):
        raise ValueError("invalid centroid")
    return Cell((y0 + center_y / 111.195, x0 + center_x / xscale), abs(s / 2), extent)


def extract_frame(data: object, valid: datetime) -> Frame:
    """Call only after the source adapter validates NOAA metadata and timestamps."""
    if not isinstance(data, dict) or not isinstance(data.get("features"), list):
        raise ValueError("expected feature collection")
    cells: dict[str, Cell] = {}
    for feature in data["features"]:
        if not isinstance(feature, dict) or not isinstance(feature.get("properties"), dict):
            raise ValueError("invalid storm feature")
        identity = feature["properties"].get("ID")
        if type(identity) not in (str, int) or not str(identity).strip():
            raise ValueError("missing storm ID")
        identity = str(identity).strip()
        if identity in cells:
            raise ValueError("storm IDs are ambiguous")
        cells[identity] = _cell(feature.get("geometry"))
    return Frame(valid, cells)


def _angle_difference(first: float, second: float) -> float:
    return abs((first - second + 180) % 360 - 180)


def observed_motion(
    identity: str, frames: tuple[Frame, Frame, Frame], now: datetime
) -> Motion | None:
    """Describe the last few minutes only; omit ambiguous/weak results."""
    first, middle, latest = frames
    if not now - _MAX_AGE <= first.time < middle.time < latest.time <= now:
        return None
    if latest.time < now - timedelta(minutes=4):
        return None
    legs = tuple(
        (b.time - a.time).total_seconds() / 60 for a, b in ((first, middle), (middle, latest))
    )
    if not all(1.3 <= minutes <= 3.2 for minutes in legs):
        return None
    if any(identity not in frame.cells for frame in frames):
        return None
    cells = [frame.cells[identity] for frame in frames]
    for frame, cell in zip(frames, cells, strict=True):
        nearby_or_touching = any(
            name != identity
            and distance_km(*cell.center, *other.center)
            <= max(_MIN_NEIGHBOR_SPACE, (cell.extent + other.extent) * 0.7)
            for name, other in frame.cells.items()
        )
        if nearby_or_touching:
            return None
    headings: list[float] = []
    speeds: list[float] = []
    for i, minutes in enumerate(legs):
        start, end = cells[i], cells[i + 1]
        if not (0.67 <= end.area / start.area <= 1.5 and 0.65 <= end.extent / start.extent <= 1.55):
            return None
        distance = distance_km(*start.center, *end.center)
        speed = distance / minutes * 60
        if distance < _MIN_LEG or not _MIN_SPEED <= speed <= _MAX_SPEED:
            return None
        headings.append(bearing_degrees(*start.center, *end.center))
        speeds.append(speed)
    if _angle_difference(*headings) > 30 or max(speeds) > 1.8 * min(speeds):
        return None
    net = bearing_degrees(*cells[0].center, *cells[-1].center)
    direction = direction_word(net)
    if any(direction_word(heading) != direction for heading in headings):
        return None
    return Motion(direction, sum(legs))


def describe_motion(motion: Motion) -> str:
    """Movement direction intentionally never says 'toward your location'."""
    return f"Recently moved {motion.direction} over about {motion.minutes:.0f} minutes."


def projected_nearby_window(
    identity: str,
    frames: tuple[Frame, Frame, Frame],
    point: tuple[float, float],
    now: datetime,
) -> tuple[int, int] | None:
    """Short, conditional center-passage window, never an impact forecast."""
    if observed_motion(identity, frames, now) is None:
        return None
    latest = frames[-1]
    center = latest.cells[identity].center
    target_range = distance_km(*center, *point)
    if not 5 <= target_range <= 35:
        return None
    target_heading = bearing_degrees(*center, *point)
    age = (now - latest.time).total_seconds() / 60
    estimates = []
    for first, second in zip(frames, frames[1:], strict=False):
        start, end = first.cells[identity].center, second.cells[identity].center
        heading = bearing_degrees(*start, *end)
        offset = math.radians(_angle_difference(target_heading, heading))
        along = target_range * math.cos(offset)
        if along <= 0 or target_range * math.sin(offset) > 3:
            return None
        minutes = (second.time - first.time).total_seconds() / 60
        estimates.append(along * minutes / distance_km(*start, *end) - age)
    if min(estimates) < 5 or max(estimates) > 22 or abs(estimates[0] - estimates[1]) > 4:
        return None
    # Round outward and give both estimates at least five minutes of allowance.
    return (
        max(0, 5 * math.floor((min(estimates) - 5) / 5)),
        5 * math.ceil((max(estimates) + 5) / 5),
    )
