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
from quill.core.weather.rain_recent import rain_phrase

_EXPORT = "https://data.cocorahs.org/cocorahs/export/exportreports.aspx"
_HEADING = "Nearby volunteer rain gauges (CoCoRaHS)"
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
            value = row["TotalPrecipAmt"].strip().upper()
            if value == "T":
                amount = "Trace precipitation"
            else:
                precip = float(value)
                if not isfinite(precip) or precip < 0:
                    continue
                spoken = rain_phrase(precip if inches else precip * 25.4, inches=inches)
                amount = f"{spoken[0].upper()}{spoken[1:]}"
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
            f"{amount}, observed {observed:%B} {observed.day} at "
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
        return f"{_HEADING}\nCoCoRaHS observations are temporarily unavailable."
    if not lines:
        return f"{_HEADING}\nNo nearby daily CoCoRaHS reports were found in {state}."
    return "\n".join([
        _HEADING,
        "Daily precipitation measured at each station. Observation times can differ from NOAA's.",
        *lines,
        # Same shape as the NOAA estimate's source line above it, so the two
        # providers in Recent Rain are each named once, the same way.
        f"{source_label([COCORAHS])} (volunteer observers).",
    ])
