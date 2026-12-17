"""Experimental nearby storm locations from NOAA MRMS ProbSevere 3 GeoJSON."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Any

from quill.core.weather._http import HTTP_ERRORS, http_get, http_json, request_timeout
from quill.core.weather.geo import (
    bearing_degrees,
    direction_word,
    distance_km,
    geometry_center,
    geometry_contains,
    km_to_miles,
)
from quill.core.weather.models import WeatherLocation
from quill.core.weather.storm_motion import (
    describe_motion,
    extract_frame,
    observed_motion,
    projected_nearby_window,
)

_BASE = "https://mrms.ncep.noaa.gov/ProbSevere/PROBSEVERE/"
_FILENAME = re.compile(rb'href="(MRMS_PROBSEVERE_(\d{8}_\d{6})\.json)"')
_MAX_AGE = timedelta(minutes=10)
_RANGE_MILES = 50
_MAX_DISPLAY = 5
# Do not expose experimental projections before broader archived replay passes.
_PROJECTED_WINDOWS_VALIDATED = False


@dataclass(frozen=True, slots=True)
class Storm:
    """Approximate location of the storm object's bounding-box center."""

    miles: float
    direction: str
    over_point: bool
    identity: str | None = None


def _timestamp(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("missing NOAA timestamp")
    return datetime.strptime(value, "%Y%m%d_%H%M%S UTC").replace(tzinfo=UTC)


def recent_filenames(index: bytes, now: datetime) -> list[str]:
    """Select strictly named recent objects; never follow arbitrary URLs."""
    allowed: set[bytes] = set()
    for name, stamp in _FILENAME.findall(index):
        try:
            timestamp = _timestamp(stamp.decode("ascii") + " UTC")
        except ValueError:
            continue
        if now - _MAX_AGE <= timestamp <= now:
            allowed.add(name)
    return [name.decode("ascii") for name in sorted(allowed)[-3:]]


def latest_filename(index: bytes, now: datetime) -> str:
    names = recent_filenames(index, now)
    if not names:
        raise ValueError("no recent ProbSevere objects")
    return names[-1]


def _polygon(geometry: Any) -> None:
    if not isinstance(geometry, dict) or geometry.get("type") != "Polygon":
        raise ValueError("unsupported storm geometry")
    rings = geometry.get("coordinates")
    if not isinstance(rings, list) or not rings:
        raise ValueError("empty storm polygon")
    for ring in rings:
        if not isinstance(ring, list) or len(ring) < 4 or ring[0] != ring[-1]:
            raise ValueError("invalid storm ring")
        for point in ring:
            if (
                not isinstance(point, list)
                or len(point) != 2
                or any(type(value) not in (int, float) for value in point)
                or not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90)
            ):
                raise ValueError("invalid storm coordinate")


def parse_frame(
    data: object, expected_filename: str, location: WeatherLocation, now: datetime
) -> tuple[datetime, list[Storm]]:
    """Reject invalid frames rather than treating partial data as no detections."""
    if (
        not isinstance(data, dict)
        or data.get("type") != "FeatureCollection"
        or data.get("source") != "NOAA/NCEP Central Operations"
        or data.get("product") != "ProbSevere 3.0"
        or not isinstance(data.get("features"), list)
    ):
        raise ValueError("not a NOAA ProbSevere frame")
    valid = _timestamp(data.get("validTime"))
    produced = _timestamp(data.get("productionTime"))
    if (
        f"MRMS_PROBSEVERE_{valid:%Y%m%d_%H%M%S}.json" != expected_filename
        or not now - _MAX_AGE <= valid <= produced <= now
    ):
        raise ValueError("stale or inconsistent NOAA ProbSevere frame")
    storms: list[Storm] = []
    point = (location.latitude, location.longitude)
    for item in data["features"]:
        if not isinstance(item, dict) or item.get("type") != "Feature":
            raise ValueError("invalid NOAA storm feature")
        geometry = item.get("geometry")
        _polygon(geometry)
        center = geometry_center(geometry)
        if center is None:
            raise ValueError("missing NOAA storm center")
        over = geometry_contains(geometry, *point)
        miles = km_to_miles(distance_km(*point, *center))
        if over or miles <= _RANGE_MILES:
            direction = direction_word(bearing_degrees(*point, *center))
            properties = item.get("properties")
            identity = properties.get("ID") if isinstance(properties, dict) else None
            identity = str(identity).strip() if type(identity) in (str, int) else None
            storms.append(Storm(miles, direction, over, identity))
    return valid, sorted(storms, key=lambda storm: (not storm.over_point, storm.miles))


def describe_storms(
    location: WeatherLocation,
    valid: datetime,
    storms: list[Storm],
    motions: dict[str, str] | None = None,
) -> str:
    lines = [f"Storms nearby for {location.label}. Experimental."]
    lines.append(f"NOAA ProbSevere analysis: {valid:%Y-%m-%d %H:%M} UTC.")
    if not storms:
        lines.append(f"No tracked storm centers within {_RANGE_MILES} miles in this analysis.")
    for storm in storms[:_MAX_DISPLAY]:
        if storm.over_point:
            lines.append("A tracked storm area overlaps your selected location.")
        elif storm.miles < 1:
            lines.append(f"A tracked storm center is less than a mile {storm.direction}.")
        else:
            lines.append(
                f"A tracked storm center is about {storm.miles:.0f} miles {storm.direction}."
            )
        if motions and storm.identity in motions:
            lines.append(motions[storm.identity])
    if len(storms) > _MAX_DISPLAY:
        lines.append(f"{len(storms) - _MAX_DISPLAY} more tracked storms nearby.")
    lines.append("Recent movement alone is not a projected path or arrival time.")
    if _PROJECTED_WINDOWS_VALIDATED:
        lines.append("An estimated passage is not a warning or a prediction of local impacts.")
    lines.append("Not all storms are tracked. Check official alerts for warnings.")
    return "\n".join(lines)


@lru_cache(maxsize=6)
def _download_frame(filename: str) -> object:
    # File names carry valid time; parse_frame revalidates the cached entity and
    # live freshness for every use. No cache lookup can bypass Safe Mode.
    with request_timeout(5.0):
        return http_json(_BASE + filename, accept="application/geo+json, application/json")


def _motion_lines(
    names: list[str],
    data: object,
    valid: datetime,
    storms: list[Storm],
    location: WeatherLocation,
    now: datetime,
) -> dict[str, str]:
    candidates = {storm.identity for storm in storms[:_MAX_DISPLAY] if storm.identity}
    if len(names) != 3 or not candidates or not now - timedelta(minutes=4) <= valid <= now:
        return {}
    times = [
        _timestamp(name.removeprefix("MRMS_PROBSEVERE_").removesuffix(".json") + " UTC")
        for name in names
    ]
    if any(
        not 78 <= (right - left).total_seconds() <= 192
        for left, right in zip(times, times[1:], strict=False)
    ) or times[0] < now - timedelta(minutes=8):
        return {}
    try:
        latest = extract_frame(data, valid)
        with ThreadPoolExecutor(max_workers=2, thread_name_prefix="weather-storm") as pool:
            first_data, middle_data = pool.map(_download_frame, names[:2])
        now = datetime.now(UTC)
        first_time, _ = parse_frame(first_data, names[0], location, now)
        middle_time, _ = parse_frame(middle_data, names[1], location, now)
        frames = (
            extract_frame(first_data, first_time),
            extract_frame(middle_data, middle_time),
            latest,
        )
        reports = {}
        overlapping = {storm.identity for storm in storms if storm.over_point}
        point = (location.latitude, location.longitude)
        for identity in candidates:
            motion = observed_motion(identity, frames, now)
            if motion is None:
                continue
            lines = [describe_motion(motion)]
            if _PROJECTED_WINDOWS_VALIDATED and identity not in overlapping:
                window = projected_nearby_window(identity, frames, point, now)
                if window is not None:
                    start, end = window
                    estimate = (
                        f"in roughly {start} to {end} minutes"
                        if start
                        else f"within roughly {end} minutes"
                    )
                    lines.append(
                        f"If its recent motion continues, the center could pass near "
                        f"your selected location {estimate}."
                    )
            reports[identity] = "\n".join(lines)
        return reports
    except HTTP_ERRORS:
        return {}


def storms_nearby_report(location: WeatherLocation, *, safe_mode: bool) -> str:
    """Fetch on demand, off the UI thread; does not send the selected coordinates."""
    if safe_mode:
        return "Storms nearby is unavailable in Safe Mode. No request was sent."
    if location.country_code.upper() not in ("", "US") or not (
        24 <= location.latitude <= 50 and -125 <= location.longitude <= -66
    ):
        return "Storms nearby is unavailable there. This preview covers the contiguous US."
    try:
        with request_timeout(5.0):
            index = http_get(_BASE, accept="text/html").body
        now = datetime.now(UTC)
        names = recent_filenames(index, now)
        if not names:
            raise ValueError("no recent ProbSevere objects")
        filename = names[-1]
        data = _download_frame(filename)
        valid, storms = parse_frame(data, filename, location, datetime.now(UTC))
    except HTTP_ERRORS:
        return (
            f"Storms nearby unavailable for {location.label}. "
            "No recent, usable NOAA ProbSevere analysis was available. Check official alerts."
        )
    motions = _motion_lines(names, data, valid, storms, location, datetime.now(UTC))
    return describe_storms(location, valid, storms, motions)
