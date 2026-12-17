"""Accessibility-first local signal from NOAA SWPC's OVATION model.

The public machine-readable grid is not the experimental viewline image.
We neither predict horizon visibility nor turn a grid value into odds that
a specific person can see aurora from a street address.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Literal

from quill.core.weather._http import HTTP_ERRORS, http_json, request_timeout
from quill.core.weather.models import WeatherLocation

_URL = "https://services.swpc.noaa.gov/json/ovation_aurora_latest.json"
_LOCAL_SIGNAL_THRESHOLD = 20
_CIVIL_TWILIGHT_DEGREES = -6.0


@dataclass(frozen=True, slots=True)
class AuroraReport:
    status: Literal["relevant", "not_relevant", "unavailable"]
    text: str


@dataclass(frozen=True, slots=True)
class _Grid:
    observed: datetime
    forecast: datetime
    signal: dict[tuple[int, int], float]


def aurora_candidate(location: WeatherLocation) -> bool:
    """Screen only the polar model domain, not a limit on real auroras."""
    return 40 <= abs(location.latitude) <= 90 and -180 <= location.longitude <= 180


def _timestamp(raw: object) -> datetime:
    if not isinstance(raw, str):
        raise ValueError("Missing OVATION time")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("OVATION time must include the zone")
    return parsed.astimezone(UTC)


def _grid(payload: object) -> _Grid:
    if not isinstance(payload, dict) or not isinstance(payload.get("coordinates"), list):
        raise ValueError("Missing OVATION grid")
    signal = {}
    for row in payload["coordinates"]:
        if not isinstance(row, list) or len(row) != 3:
            continue
        lon, lat, score = row
        if not all(type(v) in (int, float) for v in row):
            continue
        if not (-180 <= lon <= 360 and -90 <= lat <= 90 and 0 <= score <= 100):
            continue
        if lon != int(lon) or lat != int(lat):
            continue
        signal[(int(lon) % 360, int(lat))] = float(score)
    if not signal:
        raise ValueError("No usable OVATION grid cells")
    return _Grid(
        _timestamp(payload.get("Observation Time")),
        _timestamp(payload.get("Forecast Time")),
        signal,
    )


@lru_cache(maxsize=2)
def _load_grid(_five_minute_bucket: int) -> _Grid:
    return _grid(http_json(_URL))


def _solar_elevation(when: datetime, lat: float, lon: float) -> float:
    """Approximate civil twilight gate using NOAA solar-position equations."""
    minute = when.hour * 60 + when.minute + when.second / 60
    year_angle = (2 * math.pi / 365) * (when.timetuple().tm_yday - 1 + (minute / 60 - 12) / 24)
    c1, s1 = math.cos(year_angle), math.sin(year_angle)
    c2, s2 = math.cos(2 * year_angle), math.sin(2 * year_angle)
    c3, s3 = math.cos(3 * year_angle), math.sin(3 * year_angle)
    eq = 229.18 * (0.000075 + 0.001868 * c1 - 0.032077 * s1 - 0.014615 * c2 - 0.040849 * s2)
    decl = 0.006918 - 0.399912 * c1 + 0.070257 * s1 - 0.006758 * c2 + 0.000907 * s2
    decl += -0.002697 * c3 + 0.00148 * s3
    hour = math.radians(((minute + eq + 4 * lon) % 1440) / 4 - 180)
    latitude = math.radians(lat)
    sine = math.sin(latitude) * math.sin(decl) + math.cos(latitude) * math.cos(decl) * math.cos(
        hour
    )
    return math.degrees(math.asin(max(-1.0, min(1.0, sine))))


def aurora_report(
    location: WeatherLocation,
    *,
    safe_mode: bool = False,
    now: datetime | None = None,
) -> AuroraReport:
    """Show only a fresh, meaningful local model signal during darkness."""
    if not aurora_candidate(location):
        return AuroraReport("not_relevant", "No local aurora report for this location.")
    if safe_mode:
        return AuroraReport("unavailable", "Aurora data is unavailable in Safe Mode.")
    now = now or datetime.now(UTC)
    if now.tzinfo is None:
        raise ValueError("Use an aware observation time")
    now = now.astimezone(UTC)
    try:
        with request_timeout(8.0):
            grid = _load_grid(int(now.timestamp()) // 300)
    except HTTP_ERRORS:
        return AuroraReport("unavailable", "The NOAA aurora forecast is unavailable.")
    if (
        not now - timedelta(hours=2) <= grid.observed <= now + timedelta(minutes=2)
        or not now - timedelta(minutes=15) <= grid.forecast <= now + timedelta(minutes=95)
        or grid.forecast < grid.observed
    ):
        return AuroraReport("unavailable", "The NOAA aurora forecast is not current.")
    cell = (round(location.longitude) % 360, round(location.latitude))
    value = grid.signal.get(cell)
    if value is None:
        return AuroraReport(
            "unavailable", "There is no current model grid value for this location."
        )
    if (
        value < _LOCAL_SIGNAL_THRESHOLD
        or _solar_elevation(grid.forecast, location.latitude, location.longitude)
        >= _CIVIL_TWILIGHT_DEGREES
    ):
        return AuroraReport(
            "not_relevant",
            "This local forecast has no notable aurora signal during darkness. "
            "It does not assess distant horizon visibility.",
        )
    when = grid.forecast.strftime("%b %d, %H:%M UTC")
    return AuroraReport(
        "relevant",
        f"NOAA Space Weather Prediction Center, OVATION forecast for {when}. "
        "The model shows aurora activity near this location while the sky should be dark. "
        "This is not a sighting or a visibility guarantee. Clouds, local light, "
        "and the viewing direction can affect what is visible.",
    )
