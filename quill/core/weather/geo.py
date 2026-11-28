"""Small geometry helpers for the Weather sources: is a point inside a GeoJSON
shape, how far away is something and in which direction.

Used for the Storm Prediction Center outlook (a point in a polygon), the
National Hurricane Center storms (distance and direction), and for double
checking an alert's area. wx-free, strict-typed, no network.
"""

from __future__ import annotations

import math
from typing import Any

_EARTH_KM = 6371.0088
_KM_PER_MILE = 1.609344

_POINTS_8 = (
    "north",
    "northeast",
    "east",
    "southeast",
    "south",
    "southwest",
    "west",
    "northwest",
)


def _ring_contains(ring: list[Any], lat: float, lon: float) -> bool:
    """Ray casting over one GeoJSON ring (``[lon, lat]`` pairs)."""
    inside = False
    count = len(ring)
    if count < 3:
        return False
    j = count - 1
    for i in range(count):
        try:
            xi, yi = float(ring[i][0]), float(ring[i][1])
            xj, yj = float(ring[j][0]), float(ring[j][1])
        except (TypeError, ValueError, IndexError):
            return False
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _polygon_contains(rings: list[Any], lat: float, lon: float) -> bool:
    """A polygon is its outer ring minus its holes."""
    if not isinstance(rings, list) or not rings:
        return False
    if not _ring_contains(rings[0], lat, lon):
        return False
    return not any(_ring_contains(hole, lat, lon) for hole in rings[1:])


def geometry_contains(geometry: object, lat: float, lon: float) -> bool:
    """Whether a GeoJSON geometry (Polygon, MultiPolygon or a collection of
    them) contains the point. Anything else, or anything unreadable, is False."""
    if not isinstance(geometry, dict):
        return False
    kind = geometry.get("type")
    coords = geometry.get("coordinates")
    if kind == "Polygon":
        return _polygon_contains(coords, lat, lon)  # type: ignore[arg-type]
    if kind == "MultiPolygon" and isinstance(coords, list):
        return any(_polygon_contains(poly, lat, lon) for poly in coords)
    if kind == "GeometryCollection":
        parts = geometry.get("geometries")
        return isinstance(parts, list) and any(geometry_contains(p, lat, lon) for p in parts)
    return False


def geometry_center(geometry: object) -> tuple[float, float] | None:
    """(latitude, longitude) of the middle of a geometry's bounding box, or None."""
    lats: list[float] = []
    lons: list[float] = []

    def walk(node: object) -> None:
        if isinstance(node, list):
            if len(node) >= 2 and all(isinstance(v, int | float) for v in node[:2]):
                lons.append(float(node[0]))
                lats.append(float(node[1]))
            else:
                for item in node:
                    walk(item)
        elif isinstance(node, dict):
            walk(node.get("coordinates"))
            walk(node.get("geometries"))

    walk(geometry)
    if not lats:
        return None
    return (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2


def simplify_ring(ring: list[list[float]], tolerance: float) -> list[list[float]]:
    """Douglas-Peucker thinning of a ``[lon, lat]`` ring, keeping the shape to within
    ``tolerance`` degrees (0.005 is about half a kilometre). Closed rings stay closed."""
    if len(ring) <= 4:
        return ring
    keep = [False] * len(ring)
    keep[0] = keep[-1] = True
    stack = [(0, len(ring) - 1)]
    while stack:
        first, last = stack.pop()
        ax, ay = ring[first][0], ring[first][1]
        bx, by = ring[last][0], ring[last][1]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        far, worst = -1, tolerance
        for i in range(first + 1, last):
            px, py = ring[i][0], ring[i][1]
            if length == 0:
                dist = math.hypot(px - ax, py - ay)
            else:
                dist = abs(dy * px - dx * py + bx * ay - by * ax) / length
            if dist > worst:
                far, worst = i, dist
        if far >= 0:
            keep[far] = True
            stack.append((first, far))
            stack.append((far, last))
    thinned = [p for p, k in zip(ring, keep, strict=True) if k]
    return thinned if len(thinned) >= 4 else ring


def ring_contains_latlon(ring: list[tuple[float, float]], lat: float, lon: float) -> bool:
    """Point in a ring given as ``(lat, lon)`` pairs (the coverage outlines)."""
    return _ring_contains([[lon_, lat_] for lat_, lon_ in ring], lat, lon)


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres (haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * _EARTH_KM * math.asin(min(1.0, math.sqrt(a)))


def km_to_miles(km: float) -> float:
    return km / _KM_PER_MILE


def bearing_degrees(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Initial compass bearing from point 1 to point 2, 0 to 360."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlmb = math.radians(lon2 - lon1)
    y = math.sin(dlmb) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dlmb)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def direction_word(degrees: float) -> str:
    """'north', 'southeast' and so on, for speech."""
    return _POINTS_8[int(((degrees % 360) + 22.5) // 45) % 8]


def bbox_around(lat: float, lon: float, *, half_degrees: float = 0.01) -> str:
    """``minlon,minlat,maxlon,maxlat`` around a point, for a bbox query."""
    return (
        f"{lon - half_degrees:.4f},{lat - half_degrees:.4f},"
        f"{lon + half_degrees:.4f},{lat + half_degrees:.4f}"
    )
