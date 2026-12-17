"""On-demand National Hurricane Center status for a saved Weather location."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Literal

from quill.core.weather._http import HTTP_ERRORS, http_get, request_timeout
from quill.core.weather.models import WeatherLocation

_SOURCE = "https://www.nhc.noaa.gov/CurrentStorms.json"
_NEAR_MILES = 200
_STORM_AGE = timedelta(hours=9)
_RESPONSE_AGE = timedelta(minutes=30)
_TYPE = {
    "HU": "Hurricane",
    "TS": "Tropical storm",
    "TD": "Tropical depression",
    "PTC": "Potential tropical cyclone",
    "SD": "Subtropical depression",
    "SS": "Subtropical storm",
    "PT": "Post-tropical cyclone",
}
_TROPICAL_EVENTS = frozenset({
    "hurricane warning",
    "hurricane watch",
    "tropical storm warning",
    "tropical storm watch",
    "storm surge warning",
    "storm surge watch",
    "extreme wind warning",
})


@dataclass(frozen=True, slots=True)
class TropicalReport:
    state: Literal["unavailable", "none", "relevant"]
    text: str


def is_tropical_alert(event: str) -> bool:
    """Use only with official alerts already filtered for the selected place."""
    return event.strip().casefold() in _TROPICAL_EVENTS


def _number(value: object, low: float, high: float) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        return None
    return float(value) if low <= value <= high else None


def _time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        result = datetime.fromisoformat(value)
    except ValueError:
        return None
    return result.astimezone(UTC) if result.tzinfo is not None else None


def _distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    a, b, dl = map(math.radians, (lat1, lat2, lon2 - lon1))
    h = math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(dl / 2) ** 2
    return 3958.76 * 2 * math.asin(math.sqrt(min(1.0, max(0.0, h))))


def _nearby(lat: float, lon: float) -> bool:
    # An intentionally broad screen for locations near NHC's Atlantic and
    # eastern/central Pacific coverage. This is not a map of local hazards.
    return 0 <= lat <= 65 and (-180 <= lon <= 0 or lon >= 175)


def tropical_candidate(location: WeatherLocation) -> bool:
    """Whether it is meaningful to query this regional NHC feed."""
    lat = _number(location.latitude, -90, 90)
    lon = _number(location.longitude, -180, 180)
    return lat is not None and lon is not None and _nearby(lat, lon)


def _unavailable(reason: str) -> TropicalReport:
    return TropicalReport("unavailable", reason)


def parse_tropical(payload: object, location: WeatherLocation, *, now: datetime) -> TropicalReport:
    """Select fresh nearby centers, not local impact from a cone or radius."""
    lat0 = _number(location.latitude, -90, 90)
    lon0 = _number(location.longitude, -180, 180)
    if lat0 is None or lon0 is None:
        return _unavailable("The saved location has no usable coordinates.")
    if not _nearby(lat0, lon0):
        return _unavailable("This location is outside this National Hurricane Center view.")
    if not isinstance(payload, dict) or not isinstance(payload.get("activeStorms"), list):
        return _unavailable("National Hurricane Center status could not be read.")
    storms = payload["activeStorms"]
    if len(storms) > 40:
        return _unavailable("National Hurricane Center status could not be read.")
    incomplete = False
    rows: list[tuple[float, str]] = []
    for storm in storms:
        if not isinstance(storm, dict):
            incomplete = True
            continue
        ident = storm.get("id")
        name = storm.get("name")
        updated = _time(storm.get("lastUpdate"))
        lat = _number(storm.get("latitude_numeric"), -90, 90)
        lon = _number(storm.get("longitude_numeric"), -180, 180)
        if (
            not isinstance(ident, str)
            or not re.fullmatch(r"(?:al|ep|cp)\d{6}", ident, re.IGNORECASE)
            or not isinstance(name, str)
            or not name.strip()
            or len(name) > 40
            or updated is None
            or lat is None
            or lon is None
            or updated > now + timedelta(minutes=5)
            or now - updated > _STORM_AGE
        ):
            incomplete = True
            continue
        miles = _distance(lat0, lon0, lat, lon)
        if miles > _NEAR_MILES:
            continue
        name = " ".join(name.split())
        classification = storm.get("classification")
        label = (
            _TYPE.get(classification, "Tropical system")
            if isinstance(classification, str)
            else "Tropical system"
        )
        distance = "within 5 miles" if miles < 5 else f"about {round(miles / 5) * 5} miles away"
        row = f"{label} {name}: center {distance} at {updated:%H:%M UTC, %b %d}."
        winds = _number(storm.get("intensity"), 0, 250)
        if winds is not None and winds > 0:
            row += f" Maximum sustained winds in the storm: {round(winds * 1.15078)} mph."
        rows.append((miles, row))
    if rows:
        lines = [line for _, line in sorted(rows)]
        if incomplete:
            lines.append("Some National Hurricane Center entries were stale or unreadable.")
        lines.extend((
            "Source: NOAA National Hurricane Center.",
            (
                "Center distance is not a local wind, rain, surge, or arrival forecast. "
                "Check Active Alerts for local watches and warnings."
            ),
        ))
        return TropicalReport("relevant", "\n".join(lines))
    if incomplete:
        return _unavailable("Some National Hurricane Center entries were stale or unreadable.")
    return TropicalReport(
        "none",
        "No nearby storm centers reported by the National Hurricane Center. "
        "This does not rule out local impacts or warnings.",
    )


def _recent_response(headers: dict[str, str], now: datetime) -> bool:
    # Last-Modified can legitimately be old when the active list stays empty.
    # Validate the age of the HTTP response instead, plus each active row.
    try:
        issued = parsedate_to_datetime(headers["date"])
        age = int(headers.get("age", "0"))
    except (KeyError, TypeError, ValueError, OverflowError):
        return False
    return (
        issued.tzinfo is not None
        and -timedelta(minutes=5) <= now - issued <= _RESPONSE_AGE
        and 0 <= age <= _RESPONSE_AGE.total_seconds()
    )


def tropical_report(
    location: WeatherLocation, *, now: datetime | None = None, safe_mode: bool = False
) -> TropicalReport:
    """Fetch one small official JSON feed without sending the saved location."""
    if safe_mode:
        return _unavailable("Tropical weather is unavailable in Safe Mode.")
    if not tropical_candidate(location):
        return _unavailable("This location is outside this National Hurricane Center view.")
    try:
        with request_timeout(10):
            response = http_get(_SOURCE, accept="application/json")
        checked = now or datetime.now(UTC)
        if response.status != 200 or not _recent_response(response.headers, checked):
            return _unavailable("National Hurricane Center status is stale or cannot be dated.")
        if len(response.body) > 256_000:
            return _unavailable("National Hurricane Center status could not be read.")
        payload = json.loads(response.body)
    except HTTP_ERRORS:
        return _unavailable("Could not retrieve National Hurricane Center status.")
    return parse_tropical(payload, location, now=checked)
