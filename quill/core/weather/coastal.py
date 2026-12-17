"""NOAA CO-OPS predictions and observed water levels at a nearby tide station."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Any, Literal
from urllib.parse import urlencode

from quill.core.weather._http import HTTP_ERRORS, http_json, request_timeout
from quill.core.weather.models import WeatherLocation

_META = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json"
_DATA = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
_NEAR_KM = 12.0
_STATION_ID = re.compile(r"[A-Za-z0-9]{7}")
# Approximate screening windows only; the official tide-station catalog
# and the strict distance limit decide whether a report is locally useful.
_COASTS = (
    (31, 49.5, -125.5, -114),  # Pacific mainland
    (24, 32, -99, -79),  # Gulf and Florida
    (31, 46.5, -82, -65.5),  # Atlantic mainland
    (50, 72, -180, -129),  # Alaska
    (50, 57, 170, 180),  # western Aleutians
    (18, 23.5, -161, -154),  # Hawaii
    (17, 19, -68.5, -64),  # Puerto Rico and U.S. Virgin Islands
    (12, 21, 143, 147),  # Guam and Northern Mariana Islands
    (-15, -10, -172, -168),  # American Samoa
)


@dataclass(frozen=True, slots=True)
class CoastalReport:
    status: Literal["relevant", "not_relevant", "unavailable"]
    text: str


@dataclass(frozen=True, slots=True)
class _Station:
    id: str
    name: str
    lat: float
    lon: float


def coastal_candidate(location: WeatherLocation) -> bool:
    """Cheap coverage gate; not an assertion that a location is coastal."""
    if location.country_code.upper() not in {"", "US", "PR", "VI", "GU", "MP", "AS"}:
        return False
    lat, lon = location.latitude, location.longitude
    return any(lo <= lat <= hi and west <= lon <= east for lo, hi, west, east in _COASTS)


def _stations(payload: object) -> tuple[_Station, ...]:
    if not isinstance(payload, dict) or not isinstance(payload.get("stations"), list):
        return ()
    found = []
    for row in payload["stations"]:
        if not isinstance(row, dict):
            continue
        identifier, name = row.get("id"), row.get("name")
        if not isinstance(identifier, str) or not _STATION_ID.fullmatch(identifier):
            continue
        if not isinstance(name, str) or not name.strip():
            continue
        try:
            lat, lon = float(row["lat"]), float(row["lng"])
        except (TypeError, ValueError, KeyError):
            continue
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            found.append(_Station(identifier, name, lat, lon))
    return tuple(found)


@lru_cache(maxsize=2)
def _catalog(_six_hour_bucket: int) -> tuple[_Station, ...]:
    stations = _stations(http_json(_META + "?type=tidepredictions"))
    if not stations:
        raise ValueError("No usable NOAA tide stations returned")
    return stations


def _distance_km(a: float, b: float, x: float, y: float) -> float:
    u, v = math.radians(x - a), math.radians(y - b)
    h = (
        math.sin(u / 2) ** 2
        + math.cos(math.radians(a)) * math.cos(math.radians(x)) * math.sin(v / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(min(1.0, max(0.0, h))))


def _data(station: _Station, units: str, **params: str) -> Any:
    query = urlencode(
        dict(
            station=station.id,
            datum="MLLW",
            time_zone="gmt",
            units=units,
            format="json",
            application="QuillWeather",
            **params,
        )
    )
    return http_json(_DATA + "?" + query)


def _level(row: object) -> tuple[datetime, float] | None:
    if not isinstance(row, dict):
        return None
    try:
        stamp = datetime.strptime(row["t"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
        amount = float(row["v"])
    except (KeyError, TypeError, ValueError):
        return None
    return (stamp, amount) if math.isfinite(amount) else None


def _when(stamp: datetime) -> str:
    return stamp.strftime("%b %d, %H:%M UTC")


def _predictions(raw: object, now: datetime, unit: str) -> list[str]:
    if not isinstance(raw, dict) or not isinstance(raw.get("predictions"), list):
        return []
    candidates = []
    for row in raw["predictions"]:
        level = _level(row)
        if level is None or row.get("type") not in {"H", "L"}:
            continue
        stamp, amount = level
        if now <= stamp <= now + timedelta(hours=36):
            candidates.append((stamp, amount, row["type"]))
    labels = {"H": "High", "L": "Low"}
    return [
        f"{labels[kind]} tide predicted: {amount:.2f} {unit}, {_when(stamp)}."
        for stamp, amount, kind in sorted(candidates)[:4]
    ]


def _observation(raw: object, station_id: str, now: datetime, unit: str) -> str | None:
    if not isinstance(raw, dict) or not isinstance(raw.get("data"), list):
        return None
    metadata = raw.get("metadata")
    if not isinstance(metadata, dict) or metadata.get("id") != station_id:
        return None
    samples = []
    for row in raw["data"]:
        level = _level(row)
        if level is None or row.get("q") not in {"p", "v"}:
            continue
        stamp, amount = level
        if now - timedelta(minutes=30) <= stamp <= now + timedelta(minutes=2):
            samples.append((stamp, amount, row["q"]))
    if not samples:
        return None
    stamp, amount, quality = max(samples)
    label = "Preliminary observation" if quality == "p" else "Verified observation"
    return f"{label}: {amount:.2f} {unit}, {_when(stamp)}."


def coastal_report(
    location: WeatherLocation,
    *,
    safe_mode: bool = False,
    inches: bool = True,
    now: datetime | None = None,
) -> CoastalReport:
    """Fetch a station report on demand. Every height is station-relative."""
    if not coastal_candidate(location):
        return CoastalReport("not_relevant", "Coastal water levels do not apply to this location.")
    if safe_mode:
        return CoastalReport("unavailable", "Coastal data is unavailable in Safe Mode.")
    now = now or datetime.now(UTC)
    if now.tzinfo is None:
        raise ValueError("Use an aware observation time")
    now = now.astimezone(UTC)
    with request_timeout(8.0):
        try:
            catalog = _catalog(int(now.timestamp()) // 21600)
        except HTTP_ERRORS:
            return CoastalReport("unavailable", "The NOAA tide-station catalog is unavailable.")
        station = min(
            catalog,
            key=lambda s: _distance_km(location.latitude, location.longitude, s.lat, s.lon),
        )
        distance = _distance_km(location.latitude, location.longitude, station.lat, station.lon)
        if distance > _NEAR_KM:
            return CoastalReport(
                "not_relevant", "No NOAA tide station is close enough to this location."
            )
        units, unit = ("english", "feet") if inches else ("metric", "meters")
        try:
            predicted = _predictions(
                _data(
                    station,
                    units,
                    product="predictions",
                    interval="hilo",
                    begin_date=now.strftime("%Y%m%d"),
                    end_date=(now + timedelta(days=2)).strftime("%Y%m%d"),
                ),
                now,
                unit,
            )
        except HTTP_ERRORS:
            predicted = []
        observed = None
        try:
            observed = _observation(
                _data(station, units, product="water_level", date="latest"), station.id, now, unit
            )
        except HTTP_ERRORS:
            pass
    if not predicted and observed is None:
        return CoastalReport("unavailable", "Current coastal information from NOAA is unavailable.")
    span = f"{distance * 0.621371:.1f} miles" if inches else f"{distance:.1f} kilometers"
    lines = [
        f"NOAA Tides and Currents: {station.name}, station {station.id}, {span} away.",
        "Station heights are relative to mean lower low water (MLLW), not to land elevation.",
        observed or "No recent water-level observation is available at this station.",
        *(predicted or ["No upcoming tide prediction is available at this station."]),
        "These are station readings and predictions, not a flood advisory.",
    ]
    return CoastalReport("relevant", "\n".join(lines))
