"""Bounded NWS station selection using actual station metadata and freshness.

The NWS stations list is ordered from the forecast grid point, not necessarily
from the requested coordinates. Prefer relevant terrain and distance among
nearby stations, without mixing measurements or issuing unbounded requests.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime

from quill.core.weather._http import HTTP_ERRORS, request_timeout
from quill.core.weather.geo import distance_km
from quill.core.weather.models import CurrentConditions, WeatherLocation

FRESH_SECONDS = 3600
MAX_STATIONS = 4
_STATION_TIMEOUT = 6.0
# A height difference can matter greatly in the mountains. Its penalty is
# bounded to 30 km so a distant station does not win solely on altitude.
_ELEVATION_KM_PER_METRE = 0.025
_MAX_ELEVATION_PENALTY_KM = 30.0
_UNKNOWN_HEIGHT_PENALTY_KM = 10.0
_STATION_ID = re.compile(r"[A-Za-z0-9_-]{1,32}")


def finite_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def terrain_elevation(value: object) -> float | None:
    """Plausible metres above mean sea level; do not assume absent units."""
    number = finite_number(value)
    return number if number is not None and -500 <= number <= 9000 else None


def station_elevation(value: object) -> float | None:
    if not isinstance(value, dict):
        return None
    number = finite_number(value.get("value"))
    unit = str(value.get("unitCode", "")).rsplit(":", 1)[-1]
    if number is None:
        return None
    if unit in ("ft", "[ft_i]"):
        number *= 0.3048
    elif unit != "m":
        return None
    return terrain_elevation(number)


def observation_age(observed_at: str, now: datetime) -> float | None:
    """Seconds old only for a valid, timezone-aware non-future observation."""
    try:
        taken = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError:
        return None
    if taken.tzinfo is None:
        return None
    seconds = (now - taken).total_seconds()
    return seconds if seconds >= 0 else None


@dataclass(frozen=True, slots=True)
class Station:
    identifier: str
    name: str
    distance_km: float | None
    elevation_m: float | None


def stations_from_json(data: object, location: WeatherLocation) -> list[Station]:
    features = data.get("features") if isinstance(data, dict) else None
    if not isinstance(features, list):
        return []
    stations: list[Station] = []
    target_lat = finite_number(location.latitude)
    target_lon = finite_number(location.longitude)
    valid_target = (
        target_lat is not None
        and target_lon is not None
        and -90 <= target_lat <= 90
        and -180 <= target_lon <= 180
    )
    seen: set[str] = set()
    for feature in features:
        props = feature.get("properties") if isinstance(feature, dict) else None
        if not isinstance(props, dict):
            continue
        identifier = props.get("stationIdentifier")
        if not isinstance(identifier, str) or not _STATION_ID.fullmatch(identifier):
            continue
        if identifier in seen:
            continue
        seen.add(identifier)
        geometry = feature.get("geometry")
        coords = (
            geometry.get("coordinates")
            if isinstance(geometry, dict) and (geometry.get("type") == "Point")
            else None
        )
        distance = None
        if isinstance(coords, list) and len(coords) >= 2:
            lon = finite_number(coords[0])
            lat = finite_number(coords[1])
            if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
                if valid_target and target_lat is not None and target_lon is not None:
                    distance = distance_km(target_lat, target_lon, lat, lon)
        name = props.get("name")
        stations.append(
            Station(
                identifier,
                name.strip() if isinstance(name, str) else "",
                distance,
                station_elevation(props.get("elevation")),
            )
        )
    return stations


def _relevance(station: Station, elevation_m: float | None) -> tuple[bool, float]:
    distance = station.distance_km
    if distance is None:
        # Unknown distance never masquerades as zero. Ties retain the NWS order.
        return True, 0.0
    penalty = 0.0
    if elevation_m is not None:
        penalty = (
            _UNKNOWN_HEIGHT_PENALTY_KM
            if station.elevation_m is None
            else min(
                _MAX_ELEVATION_PENALTY_KM,
                abs(station.elevation_m - elevation_m) * _ELEVATION_KM_PER_METRE,
            )
        )
    return False, distance + penalty


def _usable(current: CurrentConditions) -> bool:
    return bool(current.text_description) or any(
        finite_number(value) is not None
        for value in (
            current.temperature_f,
            current.humidity_percent,
            current.wind_speed_mph,
            current.dewpoint_f,
            current.pressure_inhg,
            current.visibility_mi,
        )
    )


def select_observation(
    stations: list[Station],
    elevation_m: float | None,
    get_observation: Callable[[str], CurrentConditions],
    *,
    now: datetime | None = None,
) -> CurrentConditions | None:
    """Try one best fit first, then at most three alternatives in parallel.

    The supplied loader owns the verified NWS endpoint and parser. A fresh
    temperature from the relevant first station uses just the ordinary request.
    Missing/old/partial readings fall back to the freshest usable evidence;
    never splice observations from separate stations.
    """
    ordered = sorted(stations, key=lambda station: _relevance(station, elevation_m))[:MAX_STATIONS]

    def read(station: Station) -> CurrentConditions | None:
        try:
            with request_timeout(_STATION_TIMEOUT):
                current = get_observation(station.identifier)
        except HTTP_ERRORS:
            return None
        if current.station_id and current.station_id != station.identifier:
            return None
        if not _usable(current):
            return None
        current.station_id = station.identifier
        current.station_name = station.name
        current.station_distance_km = station.distance_km
        current.station_elevation_m = station.elevation_m
        current.location_elevation_m = elevation_m
        return current

    def fresh(current: CurrentConditions) -> bool:
        age = observation_age(current.observed_at, now or datetime.now(UTC))
        return age is not None and age < FRESH_SECONDS

    if not ordered:
        return None
    first = read(ordered[0])
    if first is not None and fresh(first) and first.temperature_f is not None:
        return first
    readings = [first] if first is not None else []
    if len(ordered) > 1:
        with ThreadPoolExecutor(
            max_workers=len(ordered) - 1, thread_name_prefix="weather-station"
        ) as pool:
            readings.extend(
                current for current in pool.map(read, ordered[1:]) if current is not None
            )
    if not readings:
        return None

    moment = now or datetime.now(UTC)

    # In a given freshness class, preserve the relevance order for fresh
    # readings. If no fresh sample exists, prefer the newest known timestamp.
    def rank(current: CurrentConditions) -> tuple[int, bool, float]:
        age = observation_age(current.observed_at, moment)
        if age is not None and age < FRESH_SECONDS:
            return 0, current.temperature_f is None, 0.0
        return (1, False, age) if age is not None else (2, current.temperature_f is None, 0.0)

    return min(readings, key=rank)
