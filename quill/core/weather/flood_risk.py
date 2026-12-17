"""Official flood alerts plus NOAA WPC's Day 1–3 excessive-rainfall outlook."""

from __future__ import annotations

import re
import urllib.parse
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from quill.core.weather import alert_sources, alert_text, coverage
from quill.core.weather._http import HTTP_ERRORS, http_json, request_timeout
from quill.core.weather.models import WeatherLocation

_BASE = (
    "https://mapservices.weather.noaa.gov/vector/rest/services/hazards/wpc_precip_hazards/MapServer"
)
_FIELDS = "outlook,dn,issue_time,start_time,end_time"
_CATEGORIES = {"marginal": (1, 5), "slight": (2, 15), "moderate": (3, 40), "high": (4, 70)}
Get = Callable[[str], object]


@dataclass(frozen=True, slots=True)
class Outlook:
    category: str
    threshold: int
    starts: datetime
    ends: datetime


def _time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        # WPC web services publish these strings in UTC, including the
        # separate 'valid_time' UTC label (e.g. 01Z ... – 12Z ...).
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
    except ValueError:
        return None


def _query(day: int, place: WeatherLocation | None) -> str:
    args = {
        "where": "1=1",
        "outFields": _FIELDS,
        "returnGeometry": "false",
        "f": "json",
    }
    if place is not None:
        args.update(
            geometry=f"{place.longitude:.5f},{place.latitude:.5f}",
            geometryType="esriGeometryPoint",
            inSR="4326",
            spatialRel="esriSpatialRelIntersects",
        )
    return f"{_BASE}/{day - 1}/query?{urllib.parse.urlencode(args)}"


def _rows(payload: object) -> list[dict[str, object]] | None:
    if (
        not isinstance(payload, dict)
        or payload.get("error")
        or payload.get("exceededTransferLimit")
    ):
        return None
    features = payload.get("features")
    if not isinstance(features, list) or len(features) > 200:
        return None
    rows = []
    for feature in features:
        attributes = feature.get("attributes") if isinstance(feature, dict) else None
        if not isinstance(attributes, dict):
            return None
        rows.append(attributes)
    return rows


def _period(row: dict[str, object], now: datetime) -> tuple[datetime, datetime] | None:
    start, end, issue = (_time(row.get(key)) for key in ("start_time", "end_time", "issue_time"))
    if (
        start is None
        or end is None
        or issue is None
        or issue > now + timedelta(minutes=15)
        or issue < now - timedelta(hours=36)
        or issue > end
        or end <= now
        or start > now + timedelta(days=4)
        or not timedelta(0) < end - start <= timedelta(hours=30)
    ):
        return None
    return start, end


def parse_outlook(
    point_rows: list[dict[str, object]], domain_rows: list[dict[str, object]], now: datetime
) -> Outlook | None:
    """Select the highest intersecting area; a true no-hit must have a fresh layer."""
    rows = point_rows or domain_rows
    periods = {_period(row, now) for row in rows}
    if len(periods) != 1 or None in periods:
        return None
    period = next(iter(periods))
    if period is None:
        return None
    start, end = period
    if not point_rows:
        return Outlook("", 0, start, end)
    categories = []
    for row in point_rows:
        category = re.match(r"^[A-Za-z]+", str(row.get("outlook", "")))
        info = _CATEGORIES.get(category[0].lower()) if category is not None else None
        if info is None or category is None:
            return None  # A changed schema isn't evidence of low risk.
        categories.append((*info, category[0].capitalize()))
    _, threshold, label = max(categories)
    return Outlook(label, threshold, start, end)


def _day(day: int, location: WeatherLocation, now: datetime, get: Get) -> str:
    try:
        with request_timeout(9):
            point_rows = _rows(get(_query(day, location)))
            if point_rows is None:
                return f"Day {day}: Outlook unavailable."
            domain_rows = _rows(get(_query(day, None))) if not point_rows else []
    except HTTP_ERRORS:
        return f"Day {day}: Outlook unavailable."
    data = parse_outlook(point_rows, domain_rows or [], now)
    if data is None:
        return f"Day {day}: A current outlook could not be verified."
    begin = data.starts.strftime("%b %d at %H:%M UTC")
    end = data.ends.strftime("%b %d at %H:%M UTC")
    if data.category:
        risk = (
            f"{data.category} risk. At least {data.threshold}% chance that rainfall will exceed "
            "flash-flood guidance within 25 miles of this location."
        )
    else:
        risk = "Outside the published risk areas. This does not rule out local flooding."
    return f"Day {day}, {begin} through {end}: {risk}"


def _supports_outlook(location: WeatherLocation) -> bool:
    return (
        location.country_code.upper() == "US"
        and 24 <= location.latitude <= 49.6
        and -125.5 <= location.longitude <= -66.5
        and coverage.in_united_states(location.latitude, location.longitude)
    )


def _flood_alerts(location: WeatherLocation, data_dir: Path | None) -> str:
    lat, lon = location.latitude, location.longitude
    try:
        alerts = alert_sources.fetch_alerts(lat, lon, zone=location.zone_id, data_dir=data_dir)
        missing_coverage = (
            "" if location.zone_id else alert_sources.coverage_note(lat, lon, data_dir)
        )
    except HTTP_ERRORS + (alert_sources.AlertSourceError,):
        return "Official flood alerts could not be checked. Check your weather service."
    if missing_coverage:
        return missing_coverage
    floods = [alert for alert in alerts if "flood" in (alert.event_key or alert.event).casefold()]
    floods.sort(key=lambda alert: ("warning" not in alert.event.casefold(), alert.tier_rank))
    if not floods:
        return "No active flood alerts were returned by the supported alert service."
    return "\n\n".join(alert_text.window_text(alert, location.label) for alert in floods)


def flood_report(
    location: WeatherLocation,
    *,
    safe_mode: bool,
    data_dir: Path | None = None,
    now: datetime | None = None,
    get: Get = http_json,
) -> str:
    """An explicit request from the Flood Risk view. Run off the UI thread."""
    if safe_mode:
        return "Flood risk is unavailable in Safe Mode. No requests were sent."
    now = datetime.now(UTC) if now is None else now.astimezone(UTC)
    with ThreadPoolExecutor(max_workers=4, thread_name_prefix="weather-flood") as pool:
        alerts = pool.submit(_flood_alerts, location, data_dir)
        if _supports_outlook(location):
            future_days = [pool.submit(_day, day, location, now, get) for day in range(1, 4)]
            outlook = "\n".join(task.result() for task in future_days)
        else:
            outlook = "WPC outlooks are only for confirmed locations in the lower 48 states."
        official = alerts.result()
    return (
        f"Flood risk for {location.label}.\n\nOfficial flood alerts\n{official}\n\n"
        "NOAA Weather Prediction Center: Excessive Rainfall Outlook\n"
        f"{outlook}\nAn outlook is not a warning. Follow official warnings and instructions."
    )
