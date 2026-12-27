"""Nearby daily precipitation measurements from the CoCoRaHS CSV export."""

from __future__ import annotations

import csv
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from math import isfinite
from time import monotonic
from urllib.parse import urlencode
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from quill.core.weather._http import HTTP_ERRORS, http_get, request_timeout
from quill.core.weather.attribution import COCORAHS, source_label
from quill.core.weather.geo import bearing_degrees, direction_word, distance_km, km_to_miles
from quill.core.weather.models import WeatherLocation
from quill.core.weather.rain_recent import format_rain_amount

_EXPORT = "https://data.cocorahs.org/cocorahs/export/exportreports.aspx"
GAUGE_HEADING = "Nearby volunteer precipitation gauges (CoCoRaHS)"
_STATE_CODES = {
    "alabama": "AL",
    "alaska": "AK",
    "arizona": "AZ",
    "arkansas": "AR",
    "california": "CA",
    "colorado": "CO",
    "connecticut": "CT",
    "delaware": "DE",
    "district of columbia": "DC",
    "florida": "FL",
    "georgia": "GA",
    "hawaii": "HI",
    "idaho": "ID",
    "illinois": "IL",
    "indiana": "IN",
    "iowa": "IA",
    "kansas": "KS",
    "kentucky": "KY",
    "louisiana": "LA",
    "maine": "ME",
    "maryland": "MD",
    "massachusetts": "MA",
    "michigan": "MI",
    "minnesota": "MN",
    "mississippi": "MS",
    "missouri": "MO",
    "montana": "MT",
    "nebraska": "NE",
    "nevada": "NV",
    "new hampshire": "NH",
    "new jersey": "NJ",
    "new mexico": "NM",
    "new york": "NY",
    "north carolina": "NC",
    "north dakota": "ND",
    "ohio": "OH",
    "oklahoma": "OK",
    "oregon": "OR",
    "pennsylvania": "PA",
    "rhode island": "RI",
    "south carolina": "SC",
    "south dakota": "SD",
    "tennessee": "TN",
    "texas": "TX",
    "utah": "UT",
    "vermont": "VT",
    "virginia": "VA",
    "washington": "WA",
    "west virginia": "WV",
    "wisconsin": "WI",
    "wyoming": "WY",
}
_STATES = frozenset(_STATE_CODES.values())


@lru_cache(maxsize=8)
def _daily_csv(state: str, start: str, end: str, cache_window: int) -> str:
    """Share one state export across places for up to 15 minutes."""
    query = urlencode({
        "ReportType": "Daily",
        "Format": "CSV",
        "State": state,
        "StartDate": start,
        "EndDate": end,
    })
    with request_timeout(5):
        return http_get(f"{_EXPORT}?{query}", accept="text/csv").text().lstrip("\ufeff")


def _measurement(value: str | None) -> float | str | None:
    """A CSV value is inches, the explicit trace marker, or missing/invalid."""
    raw = (value or "").strip().upper()
    if raw == "T":
        return "T"
    try:
        amount = float(raw)
    except ValueError:
        return None
    return amount if isfinite(amount) and 0 <= amount <= 1000 else None


def _liquid_amount(value: float | str | None, *, inches: bool) -> str:
    if value is None:
        return "not reported"
    if value == "T":
        return "trace"
    assert isinstance(value, float)
    return format_rain_amount(value if inches else value * 25.4, inches=inches)


def _snowfall_depth(value: float | str | None, *, inches: bool) -> str:
    if value is None:
        return "not reported"
    if value == "T":
        return "trace"
    assert isinstance(value, float)
    if value == 0:
        return "zero (observer reported no new snowfall)"
    unit = "inches" if inches else "centimeters"
    depth = value if inches else value * 2.54
    if depth < 0.1:
        return f"less than 0.1 {unit}"
    return f"{depth:.1f}".rstrip("0").rstrip(".") + f" {unit}"


def _nearby_lines(body: str, place: WeatherLocation, *, state: str, inches: bool) -> list[str]:
    reports: dict[str, tuple[datetime, float, str]] = {}
    reader = csv.DictReader(body.splitlines(), skipinitialspace=True)
    required = {
        "StationNumber",
        "StationName",
        "ObservationDate",
        "ObservationTime",
        "Latitude",
        "Longitude",
        "TotalPrecipAmt",
    }
    if not required.issubset(reader.fieldnames or ()):
        raise ValueError("CoCoRaHS export did not contain the daily observation columns.")
    for row in reader:
        try:
            station = row["StationNumber"].strip()
            if not station.startswith(f"{state}-"):
                continue
            observed = datetime.strptime(
                f"{row['ObservationDate']} {row['ObservationTime']}", "%Y-%m-%d %I:%M %p"
            )
            lat, lon = float(row["Latitude"]), float(row["Longitude"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                continue
            total = _measurement(row.get("TotalPrecipAmt"))
            snow = _measurement(row.get("NewSnowDepth"))
            snow_water = _measurement(row.get("NewSnowSWE"))
            # New snowfall can be reported while the gauge total is missing.
            # Keep that evidence; snowpack depth is not new snowfall.
            if total is None and snow is None and snow_water is None:
                continue
            amount = (
                f"Total liquid-equivalent precipitation: {_liquid_amount(total, inches=inches)}."
            )
            snowfall = f"New snowfall depth: {_snowfall_depth(snow, inches=inches)}."
            if snow_water is not None:
                snowfall += (
                    f" New snow water equivalent: {_liquid_amount(snow_water, inches=inches)}."
                )
        except (AttributeError, TypeError, ValueError):
            continue
        km = distance_km(place.latitude, place.longitude, lat, lon)
        if km > 40 or (station in reports and observed <= reports[station][0]):
            continue
        direction = direction_word(bearing_degrees(place.latitude, place.longitude, lat, lon))
        distance = f"{km_to_miles(km):.1f} miles" if inches else f"{km:.1f} kilometers"
        where = f"{distance} {direction}" if km >= 0.1 else "at the selected location"
        reports[station] = (
            observed,
            km,
            f"{row['StationName'] or station} ({station}), {where}. "
            f"{amount} {snowfall} Observed {observed:%B} {observed.day}, {observed.year} at "
            f"{observed.hour % 12 or 12}:{observed:%M %p} station local time.",
        )
    if not reports:
        return []
    latest_day = max(report[0].date() for report in reports.values())
    same_day = (report for report in reports.values() if report[0].date() == latest_day)
    return [report[2] for report in sorted(same_day, key=lambda report: report[1])[:3]]


def nearby_gauge_report(
    place: WeatherLocation, *, safe_mode: bool, inches: bool, time_zone: str
) -> str:
    """Return a readable, independently labelled snapshot of station reports."""
    raw_state = place.state.strip()
    state = _STATE_CODES.get(raw_state.casefold(), raw_state.upper())
    if state not in _STATES:
        state = place.zone_id[:2].upper()
    if safe_mode or state not in _STATES or place.country_code.upper() not in {"", "US"}:
        return ""
    try:
        zone = ZoneInfo(time_zone) if time_zone else UTC
    except ZoneInfoNotFoundError:
        zone = UTC
    today = datetime.now(zone).date()
    start, end = (today - timedelta(days=1)).isoformat(), today.isoformat()
    try:
        body = _daily_csv(state, start, end, int(monotonic() // 900))
        lines = _nearby_lines(body, place, state=state, inches=inches)
    except HTTP_ERRORS:
        return f"{GAUGE_HEADING}\nCoCoRaHS observations are temporarily unavailable."
    if not lines:
        return f"{GAUGE_HEADING}\nNo nearby daily CoCoRaHS reports were found in {state}."
    return "\n".join([
        GAUGE_HEADING,
        "Daily gauge totals may include rain and melted snow. New snowfall depth is a separate "
        "reported measurement; missing snow data does not mean zero. Observation times can "
        "differ from NOAA's.",
        *lines,
        # Same shape as the NOAA estimate's source line above it, so the two
        # providers in Recent Rain are each named once, the same way.
        f"{source_label([COCORAHS])} (volunteer observers).",
    ])
