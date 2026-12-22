"""Sources and filtering for the on-demand weather alert browser."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field, fields
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic, time
from typing import Any
from urllib.parse import urlencode, urljoin, urlsplit

from quill.core.error_codes import CodedError
from quill.core.net_read import ReplyTooLarge
from quill.core.weather import (
    alert_sources,
    cap,
    coverage,
    eccc,
    geocoding,
    met_no,
    meteoalarm,
    nws,
)
from quill.core.weather._http import HTTP_ERRORS, http_json, request_timeout
from quill.core.weather.alert_rules import CATEGORIES, category_of
from quill.core.weather.models import WeatherAlert
from quill.core.weather.source_cache import shared

_log = logging.getLogger(__name__)
NWS = "National Weather Service"
CANADA = "Environment and Climate Change Canada"
EUROPE = "MeteoAlarm"
PAGE_LIMIT = 6
_NWS_ENDPOINT = "https://api.weather.gov/alerts/active"
_NWS_SEVERITIES = ("Extreme", "Severe", "Moderate", "Minor", "Unknown")
_NWS_REGION_TYPES = ("land", "marine")
_NWS_REQUEST_LIMIT = 24
_NWS_TIME_LIMIT = 45
_NWS_ALERT_LIMIT = 2500
# A Unicode character uses at most four bytes, plus per-alert overhead.
_NWS_TEXT_LIMIT = 4 * 1024 * 1024
_ALERT_TEXT_FIELDS = tuple(item.name for item in fields(WeatherAlert) if item.name != "references")


class _AlertLimitReached(CodedError):
    """Stop collecting results while retaining everything already checked."""

    code = "QUILL-WEATHER-ALERTS-LIMIT"


@dataclass(slots=True)
class AlertResults:
    area: str
    source: str
    checked: datetime
    alerts: list[WeatherAlert] = field(default_factory=list)
    problem: str = ""
    detail_rows: dict[str, dict[str, str]] = field(default_factory=dict)


def _active(alert: WeatherAlert, now: datetime) -> bool:
    end = cap.parse_time(alert.ends or alert.expires)
    return end is None or end > now


def _pages(
    endpoint: str,
    query: dict[str, str],
    *,
    get: Callable[[str], Any],
    consume: Callable[[list[dict[str, Any]]], None] | None = None,
) -> tuple[list[dict[str, Any]], str]:
    """Follow only pagination for the selected provider and alert collection."""
    home = urlsplit(endpoint)
    allowed_paths = {home.path}
    if home.hostname == "api.weather.gov":
        allowed_paths.add("/alerts")
    url = f"{endpoint}?{urlencode(query)}"
    seen: set[str] = set()
    features: list[dict[str, Any]] = []
    problem = ""
    checked_page = False
    for _ in range(PAGE_LIMIT):
        try:
            target = urlsplit(url)
            if (
                target.scheme != home.scheme
                or target.netloc != home.netloc
                or target.path not in allowed_paths
                or url in seen
            ):
                raise ValueError("Invalid alert pagination")
            seen.add(url)
            with request_timeout(8):
                data = get(url)
            if not isinstance(data, dict) or not isinstance(data.get("features"), list):
                raise ValueError("Invalid alert response")
            checked_page = True
            rows = data["features"]
            usable = [
                row
                for row in rows
                if isinstance(row, dict) and isinstance(row.get("properties"), dict)
            ]
            if len(usable) != len(rows):
                problem = "Some alert records could not be read."
            if consume is None:
                features.extend(usable)
            else:
                consume(usable)
            pagination = data.get("pagination")
            links = data.get("links")
            if isinstance(pagination, dict):
                next_url = pagination.get("next")
            elif isinstance(links, list):
                next_url = next(
                    (
                        link.get("href")
                        for link in links
                        if isinstance(link, dict) and link.get("rel") == "next"
                    ),
                    None,
                )
            else:
                next_url = None
            if not next_url:
                return features, problem
            if not isinstance(next_url, str):
                raise ValueError("Invalid next alert page")
            url = urljoin(url, next_url)
        except HTTP_ERRORS as error:
            if consume is not None and isinstance(error, ReplyTooLarge):
                raise
            _log.debug("Alert browser could not retrieve a page", exc_info=True)
            return features, (
                "Some alert pages could not be checked."
                if checked_page
                else "The alert feed could not be checked."
            )
    return features, "The alert feed has more pages. Narrow the region to see more results."


def _nws_region(area: str, checked: datetime, get: Callable[[str], Any]) -> AlertResults:
    query = {"status": "actual"}
    if area:
        query["area"] = area
    alerts: dict[str, WeatherAlert] = {}
    problems: dict[str, None] = {}
    text_size = 0
    requests = 0
    deadline = monotonic() + _NWS_TIME_LIMIT

    def bounded_get(url: str) -> Any:
        nonlocal requests
        remaining = deadline - monotonic()
        if requests >= _NWS_REQUEST_LIMIT or remaining <= 0:
            raise _AlertLimitReached(
                "The NWS alert check reached its request or time limit. Some alerts may be missing."
            )
        requests += 1
        with request_timeout(min(8, remaining)):
            return get(url)

    def keep(rows: list[dict[str, Any]]) -> None:
        nonlocal text_size
        parsed = nws.alerts_from_json({"features": rows})
        if len(parsed) < len(rows) or any(not alert.id for alert in parsed):
            problems["Some alert records could not be read."] = None
        for alert in parsed:
            if not alert.id or alert.id in alerts or not _active(alert, checked):
                continue
            size = sum(len(getattr(alert, name)) for name in _ALERT_TEXT_FIELDS) + sum(
                len(reference) for reference in alert.references
            )
            if len(alerts) >= _NWS_ALERT_LIMIT or text_size + size > _NWS_TEXT_LIMIT:
                raise _AlertLimitReached(
                    "The NWS alert display limit was reached. Some alerts may be missing."
                )
            alerts[alert.id] = alert
            text_size += size

    def oversized(filters: dict[str, str], group: str = "") -> bool:
        try:
            _, problem = _pages(_NWS_ENDPOINT, query | filters, get=bounded_get, consume=keep)
        except ReplyTooLarge:
            return True
        if problem:
            problems[f"{group}: {problem}" if group else problem] = None
        return False

    try:
        if oversized({}):
            for severity in _NWS_SEVERITIES:
                filters = {"severity": severity}
                if not oversized(filters, severity):
                    continue
                # The NWS API rejects combining an area with region_type.
                if area:
                    problems[f"{severity}: The alert response was too large to read."] = None
                    continue
                for region_type in _NWS_REGION_TYPES:
                    group = f"{severity} {region_type}"
                    if oversized(filters | {"region_type": region_type}, group):
                        problems[f"{group}: The alert response was too large to read."] = None
    except _AlertLimitReached as error:
        problems[str(error)] = None
    return AlertResults(
        area or "all NWS areas",
        NWS,
        checked,
        sorted(alerts.values(), key=lambda alert: alert.tier_rank),
        " ".join(problems),
    )


def regional(kind: str, value: str, *, get: Callable[[str], Any] = http_json) -> AlertResults:
    checked = datetime.now(UTC)
    if kind == CANADA:
        rows, problem = _pages(
            eccc.COLLECTION_URL, {"f": "json", "limit": "500", "skipGeometry": "true"}, get=get
        )
        alerts = eccc.alerts_from_json(
            {"features": rows}, None, None, now=checked, language=coverage.preferred_language("")
        )
        return AlertResults(
            "Canada", CANADA, checked, [a for a in alerts if _active(a, checked)], problem
        )
    area = value.strip().upper()
    if area and (len(area) != 2 or not area.isascii() or not area.isalpha()):
        raise ValueError("Enter a two-letter U.S. state or territory code, such as AZ.")
    return _nws_region(area, checked, get)


def europe(
    country: str, area: str, data_dir: Path, *, clock: Callable[[], float] = time
) -> AlertResults:
    checked = datetime.now(UTC)
    if country == "NO":
        alerts, rows, seen = met_no.country_summaries(shared(data_dir), clock=clock)
        return AlertResults(
            area, met_no.SENDER, datetime.fromtimestamp(seen, UTC), alerts, detail_rows=rows
        )
    alerts, rows = meteoalarm.country_summaries(country, now=checked, clock=clock)
    return AlertResults(area, EUROPE, checked, alerts, detail_rows=rows)


def european_detail(
    row: dict[str, str], data_dir: Path, *, source: str = EUROPE
) -> WeatherAlert | None:
    cache = shared(data_dir)
    language = coverage.preferred_language("")
    if source == met_no.SENDER:
        return met_no.summary_detail(row, cache, language=language, now=datetime.now(UTC))
    return meteoalarm.summary_detail(row, cache=cache, language=language)


def for_place(place: geocoding.GeocodeResult, data_dir: Path) -> AlertResults:
    lat, lon = place.latitude, place.longitude
    zone = place.zone_id
    sources = [coverage.NWS] if zone else coverage.alert_sources_for(lat, lon)
    checked = datetime.now(UTC)
    source = ", ".join(coverage.SOURCES[key].name for key in sources)
    partial: list[str] = []
    try:
        alerts = alert_sources.fetch_alerts(
            lat, lon, data_dir=data_dir, zone=zone, on_partial=partial.extend
        )
    except alert_sources.AlertSourceError as error:
        return AlertResults(
            place.display_name,
            source,
            checked,
            problem=(f"Could not check {error.service_name or 'the alert service'}."),
        )
    note = "" if zone else alert_sources.coverage_note(lat, lon, data_dir)
    if partial:
        note = f"Some sources could not be checked: {', '.join(partial)}."
    return AlertResults(
        place.display_name, source, checked, [a for a in alerts if _active(a, checked)], note
    )


def hazard_options(alerts: list[WeatherAlert]) -> list[str]:
    """Families first, followed by the issuer's event names."""
    families = {category_of(alert.event_key or alert.event) for alert in alerts}
    return [
        *(f"Category: {name}" for name in CATEGORIES if name in families),
        *sorted({alert.event for alert in alerts}, key=str.casefold),
    ]


def filtered(
    alerts: list[WeatherAlert],
    text: str,
    severity: str = "",
    *,
    hazard: str = "",
    now: datetime | None = None,
) -> list[WeatherAlert]:
    terms = text.casefold().split()
    now = now or datetime.now(UTC)
    found = []
    for alert in alerts:
        if not _active(alert, now) or (
            severity and (alert.severity.strip() or "Unknown").casefold() != severity.casefold()
        ):
            continue
        family = category_of(alert.event_key or alert.event)
        if hazard and hazard not in (alert.event, f"Category: {family}"):
            continue
        fields = " ".join((
            family,
            alert.event,
            alert.event_key,
            alert.area_description,
            alert.headline,
            alert.sender_name,
        )).casefold()
        if all(term in fields for term in terms):
            found.append(alert)
    return sorted(found, key=lambda alert: alert.tier_rank)


def hazard_digest(alerts: list[WeatherAlert], *, now: datetime | None = None) -> str:
    """Summarize the distinct affected areas and earliest expiry by hazard."""
    now = now or datetime.now(UTC)
    grouped: dict[str, list[WeatherAlert]] = {}
    for alert in filtered(alerts, "", now=now):
        grouped.setdefault(alert.event, []).append(alert)
    lines = []
    for event, entries in grouped.items():
        areas = {alert.area_description for alert in entries if alert.area_description}
        ends = [cap.parse_time(alert.ends or alert.expires) for alert in entries]
        upcoming = min((end for end in ends if end is not None and end > now), default=None)
        count = len(entries)
        line = f"{event}. {count} alert{'s' if count != 1 else ''}."
        if areas:
            line += f" {len(areas)} affected area listing{'s' if len(areas) != 1 else ''}."
        if upcoming:
            line += f" Earliest known end: {upcoming.astimezone():%b %d, %I:%M %p %Z}."
        lines.append(line)
    return "\n".join(lines)
