"""MeteoAlarm, the European early-warning service, for Quill Weather.

MeteoAlarm gathers the official warnings of Europe's national weather services
(EUMETNET). Its feeds are keyless and free to redistribute, on terms equivalent to
Creative Commons 4.0 BY with some extra conditions. This module meets each one:

* **Who it is from.** One place is one country, so each alert names its national
  service (GeoSphere Austria, and so on) and says it came through MeteoAlarm, with
  a link to www.meteoalarm.org (``credit_text``).
* **When it was issued.** The CAP ``sent`` time is in every alert's credit.
* **The information is not changed.** The event name, headline, description and
  instruction are the issuer's own words in the language chosen; only the sorting
  key Alert Choices use is added beside them.
* **The disclaimer**, word for word (:data:`DISCLAIMER`).
* **Timeliness.** MeteoAlarm asks for delivery within five minutes on average and
  never more than ten. A desktop app cannot promise that: it checks every five
  minutes while it is running and a MeteoAlarm place is watched (the watch does
  this itself), and it is honest that it cannot check while it is not running.
  Nothing here claims real-time delivery.

How a place is matched. MeteoAlarm warnings are for named areas with codes
(``AT706`` is Landeck), not for points. The area list (with outlines) is a 30 MB
download, so it is fetched **once** when a European place is first checked, the
areas for that place's country are kept thinned to a few hundred kilobytes, and a
place's area codes are remembered. After that a check is one small country feed,
and each warning's full text is fetched once.

wx-free, strict-typed, HTTPS-only through ``_http``.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from quill.core import safe_xml
from quill.core.error_codes import CodedError
from quill.core.weather import cap, geo
from quill.core.weather._http import HTTP_ERRORS, HttpResponse, http_get
from quill.core.weather.models import WeatherAlert
from quill.core.weather.source_cache import SourceCache

FEED_URL = "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-{slug}"
CAP_BASE = "https://feeds.meteoalarm.org/api/v1/warnings/"
#: The area list with outlines, from the MeteoAlarm Redistribution Hub. The file
#: name carries its date; a newer one is a change here.
GEOCODES_URL = (
    "https://gitlab.com/meteoalarm-pm-group/documents/-/raw/master/"
    "MeteoAlarm_Geocodes_2026_11_13.json?inline=false"
)
#: MeteoAlarm delivers on average within five minutes; checking this often is what
#: the terms ask of a redistributor. The watch uses it as its ceiling.
POLL_SECONDS = 5 * 60
FEED_MEMORY_SECONDS = 240
AREAS_SECONDS = 90 * 24 * 3600
SENDER_FALLBACK = "a MeteoAlarm participant"

#: The fixed disclaimer, exactly as the terms give it. Shown in the alert details.
DISCLAIMER = (
    "Time delays between this website and the www.meteoalarm.org website are possible. "
    "For the most up-to-date awareness information as published by the participating "
    "National Meteorological and Hydrological Services, please refer to www.meteoalarm.org."
)

#: Countries with areas in the MeteoAlarm area list, and their feed names.
COUNTRIES: dict[str, str] = {
    "AT": "austria",
    "BA": "bosnia-herzegovina",
    "BE": "belgium",
    "BG": "bulgaria",
    "CY": "cyprus",
    "CZ": "czechia",
    "DE": "germany",
    "DK": "denmark",
    "ES": "spain",
    "FI": "finland",
    "FR": "france",
    "GR": "greece",
    "HR": "croatia",
    "HU": "hungary",
    "IE": "ireland",
    "IS": "iceland",
    "IT": "italy",
    "LT": "lithuania",
    "LV": "latvia",
    "MD": "moldova",
    "ME": "montenegro",
    "MK": "republic-of-north-macedonia",
    "MT": "malta",
    "NL": "netherlands",
    "PL": "poland",
    "PT": "portugal",
    "RO": "romania",
    "RS": "serbia",
    "SI": "slovenia",
    "SK": "slovakia",
}

# The national feeds do not require an area polygon to browse.
COUNTRY_FEEDS = {
    **COUNTRIES,
    "AD": "andorra",
    "CH": "switzerland",
    "EE": "estonia",
    "GB": "united-kingdom",
    "IL": "israel",
    "LU": "luxembourg",
    "SE": "sweden",
    "UA": "ukraine",
}

Get = Callable[..., HttpResponse]
_LOCK = threading.Lock()
#: Parsed country feeds, kept in memory only (Germany's is megabytes).
_FEEDS: dict[str, tuple[float, list[dict[str, str]]]] = {}


class MeteoAlarmError(CodedError):
    """A MeteoAlarm request failed or answered with something unusable."""

    code = "QUILL-WEATHER-METEOALARM-REQUEST"


class NoAreas(CodedError):
    """The place is not in any area MeteoAlarm publishes warnings for."""

    code = "QUILL-WEATHER-METEOALARM-NO-AREA"


# -- the words the terms require --------------------------------------------------


def issue_phrase(sent: str) -> str:
    """'November 28, 9:39 AM (UTC+01:00)' from a CAP ``sent`` time, in the issuer's
    own offset, so it matches what MeteoAlarm shows."""
    when = cap.parse_time(sent)
    if when is None:
        return sent or "an unknown time"
    offset = when.utcoffset()
    total = int(offset.total_seconds() // 60) if offset is not None else 0
    sign = "+" if total >= 0 else "-"
    hours, minutes = divmod(abs(total), 60)
    clock = when.strftime("%I:%M %p").lstrip("0")
    return f"{when.strftime('%B')} {when.day}, {clock} (UTC{sign}{hours:02d}:{minutes:02d})"


def credit_text(sender: str, sent: str) -> str:
    """Issuer, issue time, link and disclaimer, shown beside an alert's own text."""
    who = sender or SENDER_FALLBACK
    return (
        f"Source: {who}, shown through MeteoAlarm (www.meteoalarm.org). "
        f"Issued {issue_phrase(sent)}. {DISCLAIMER}"
    )


# -- the areas ---------------------------------------------------------------------


def _areas_dir(data_dir: Path) -> Path:
    return data_dir / "meteoalarm"


def thin_feature(feature: dict[str, Any], tolerance: float = 0.005) -> dict[str, Any] | None:
    """One area, its outline thinned to about half a kilometre, with a box for a
    quick first test. None when it has no usable outline."""
    props = feature.get("properties")
    geometry = feature.get("geometry")
    if not isinstance(props, dict) or not isinstance(geometry, dict):
        return None
    kind, coords = geometry.get("type"), geometry.get("coordinates")
    if kind == "Polygon" and isinstance(coords, list):
        polygons = [coords]
    elif kind == "MultiPolygon" and isinstance(coords, list):
        polygons = coords
    else:
        return None
    thinned = [[geo.simplify_ring(ring, tolerance) for ring in poly] for poly in polygons]
    if not any(ring for poly in thinned for ring in poly):
        return None
    return {
        "code": str(props.get("code", "")),
        "country": str(props.get("country", "")),
        "name": str(props.get("name", "")),
        "geometry": {"type": "MultiPolygon", "coordinates": thinned},
    }


def _contains(area: dict[str, Any], lat: float, lon: float) -> bool:
    return geo.geometry_contains(area.get("geometry"), lat, lon)


def _save_country(data_dir: Path, country: str, areas: list[dict[str, Any]]) -> None:
    from quill.core.storage import write_json_atomic

    try:
        write_json_atomic(_areas_dir(data_dir) / f"{country}.json", {"areas": areas})
    except OSError:
        pass  # rebuildable: the next place downloads again


def _load_country(data_dir: Path, country: str) -> list[dict[str, Any]]:
    try:
        raw = json.loads((_areas_dir(data_dir) / f"{country}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    areas = raw.get("areas") if isinstance(raw, dict) else None
    return [a for a in areas if isinstance(a, dict)] if isinstance(areas, list) else []


def _local_match(data_dir: Path, lat: float, lon: float) -> list[tuple[str, str]]:
    folder = _areas_dir(data_dir)
    found: list[tuple[str, str]] = []
    if not folder.is_dir():
        return found
    for path in sorted(folder.glob("??.json")):
        for area in _load_country(data_dir, path.stem):
            if _contains(area, lat, lon):
                found.append((str(area["code"]), str(area["country"])))
    return found


def areas_for_point(
    lat: float,
    lon: float,
    *,
    data_dir: Path,
    cache: SourceCache,
    get: Get = http_get,
    geocodes: object | None = None,
) -> list[tuple[str, str]]:
    """The MeteoAlarm areas (code, country) that contain the place. Looked up in what
    is already kept, else from the 30 MB area list, once. ``[]`` means the place is
    in no area MeteoAlarm warns for. Raises :class:`MeteoAlarmError` when the list
    cannot be had."""
    key = f"meteoalarm:areas:{lat:.3f},{lon:.3f}"
    stored = cache.get(key, AREAS_SECONDS)
    if isinstance(stored, list):
        return [(str(c), str(k)) for c, k in stored]
    local = _local_match(data_dir, lat, lon)
    if local:
        cache.put(key, [list(pair) for pair in local])
        return local
    if geocodes is None:
        try:
            response = get(GEOCODES_URL, accept="application/json")
            geocodes = json.loads(response.body.decode("utf-8", errors="replace"))
        except (*HTTP_ERRORS, json.JSONDecodeError) as error:
            raise MeteoAlarmError(f"Could not get the MeteoAlarm area list: {error}") from error
    features = geocodes.get("features") if isinstance(geocodes, dict) else None
    if not isinstance(features, list):
        raise MeteoAlarmError("MeteoAlarm sent an area list Quill Weather could not read.")
    hit = {
        str((f.get("properties") or {}).get("country", ""))
        for f in features
        if isinstance(f, dict)
        and geo.geometry_contains(f.get("geometry"), lat, lon)
        and (f.get("properties") or {}).get("country") in COUNTRIES
    }
    for country in hit:
        thinned = [
            t
            for f in features
            if isinstance(f, dict) and (f.get("properties") or {}).get("country") == country
            if (t := thin_feature(f)) is not None
        ]
        _save_country(data_dir, country, thinned)
    found = _local_match(data_dir, lat, lon) if hit else []
    cache.put(key, [list(pair) for pair in found])
    return found


# -- the feed ----------------------------------------------------------------------


def entries_from_atom(xml: str | bytes) -> list[dict[str, str]]:
    """Pure: every warning in a country's ATOM feed, one row per area."""
    try:
        root = safe_xml.fromstring(xml)
    except (safe_xml.ParseError, safe_xml.UnsafeXMLError, ValueError, TypeError) as error:
        raise MeteoAlarmError("MeteoAlarm sent a feed Quill Weather could not read.") from error
    if root.tag != "{http://www.w3.org/2005/Atom}feed":
        raise MeteoAlarmError("MeteoAlarm sent an unexpected feed format.")
    rows: list[dict[str, str]] = []
    for entry in root.iter("{http://www.w3.org/2005/Atom}entry"):
        row: dict[str, str] = {}
        for child in entry:
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "geocode":
                value = {c.tag.rsplit("}", 1)[-1]: (c.text or "").strip() for c in child}
                if value.get("valueName") == "EMMA_ID":
                    row["code"] = value.get("value", "")
            elif tag == "link" and child.get("type") == "application/cap+xml":
                row["cap"] = child.get("href", "")
            elif child.text and tag not in row:
                row[tag] = child.text.strip()
        if row.get("code") and row.get("cap"):
            rows.append(row)
    return rows


def _feed(
    country: str, get: Get, clock: Callable[[], float], *, fresh: bool = False
) -> list[dict[str, str]]:
    with _LOCK:
        held = _FEEDS.get(country)
        if held is not None and not fresh and clock() - held[0] < FEED_MEMORY_SECONDS:
            return held[1]
    try:
        # The public legacy endpoint currently negotiates only the wildcard Accept.
        # Validate that the response is an Atom feed before treating it as empty.
        response = get(FEED_URL.format(slug=COUNTRY_FEEDS[country]), accept="*/*")
    except HTTP_ERRORS as error:
        raise MeteoAlarmError(f"Could not reach MeteoAlarm: {error}") from error
    rows = entries_from_atom(response.body)
    with _LOCK:
        _FEEDS[country] = (clock(), rows)
    return rows


def forget_feeds() -> None:
    with _LOCK:
        _FEEDS.clear()


def _fetch_cap(link: str, cache: SourceCache, get: Get) -> cap.CapMessage:
    """A warning's full text, fetched once and kept."""
    key = f"meteoalarm:cap:{link}"
    stored = cache.get(key, 10**9)
    if isinstance(stored, dict):
        return cap.message_from_dict(stored)
    if not link.startswith(CAP_BASE):
        raise MeteoAlarmError("A warning pointed somewhere other than MeteoAlarm.")
    message = cap.parse_cap(get(link, accept="*/*").body)
    cache.put(key, cap.message_to_dict(message))
    return message


def _fallback(row: dict[str, str]) -> WeatherAlert:
    """The warning as the feed describes it, when its full text cannot be had."""
    return WeatherAlert(
        id=f"{row.get('identifier', row['cap'])}:{row['code']}",
        event=row.get("event", "") or "Weather warning",
        severity=row.get("severity", ""),
        urgency=row.get("urgency", ""),
        certainty=row.get("certainty", ""),
        headline=row.get("title", ""),
        area_description=row.get("areaDesc", ""),
        effective=row.get("effective", ""),
        onset=row.get("onset", ""),
        expires=row.get("expires", ""),
        sender_name="MeteoAlarm",
        credit=credit_text("", row.get("sent", "")),
    )


def alert_from_row(
    row: dict[str, str],
    cache: SourceCache,
    *,
    languages: tuple[str, ...],
    now: datetime,
    get: Get,
    allow_fallback: bool = True,
) -> WeatherAlert | None:
    try:
        message = _fetch_cap(row["cap"], cache, get)
    except (*HTTP_ERRORS, MeteoAlarmError):
        if not allow_fallback:
            raise
        return _fallback(row)
    display = cap.pick_info(message, languages)
    if display is None or not cap.is_live(message, display, now):
        return None
    english = cap.pick_info(message, ("en",))
    alert = cap.cap_to_alert(message, display, english, sender=display.sender_name, verbatim=True)
    alert.id = f"{message.identifier}:{row['code']}"
    alert.area_description = row.get("areaDesc", "") or alert.area_description
    alert.credit = credit_text(display.sender_name or message.sender, message.sent)
    return alert


def active_alerts(
    lat: float,
    lon: float,
    *,
    data_dir: Path,
    language: str = "en",
    cache: SourceCache | None = None,
    now: datetime | None = None,
    get: Get = http_get,
    clock: Callable[[], float] = time.time,
    geocodes: object | None = None,
) -> list[WeatherAlert]:
    """MeteoAlarm's live warnings for the areas that contain a place. Raises
    :class:`NoAreas` when the place is not in one, and :class:`MeteoAlarmError` when
    MeteoAlarm cannot be reached; an empty list means it answered and there are none."""
    store = cache if cache is not None else SourceCache()
    now = now or datetime.now(UTC)
    areas = areas_for_point(lat, lon, data_dir=data_dir, cache=store, get=get, geocodes=geocodes)
    if not areas:
        raise NoAreas("No MeteoAlarm area contains this place.")
    wanted = (language, "en") if language != "en" else ("en",)
    alerts: dict[str, WeatherAlert] = {}
    for country in sorted({c for _code, c in areas}):
        codes = {code for code, c in areas if c == country}
        for row in _feed(country, get, clock):
            if row["code"] not in codes:
                continue
            if row.get("status", "Actual").lower() != "actual":
                continue
            if row.get("message_type", "Alert").lower() == "cancel":
                continue
            ends = cap.parse_time(row.get("expires", ""))
            if ends is not None and ends <= now:
                continue  # over: the feed still lists it, and its text need not be fetched
            alert = alert_from_row(row, store, languages=wanted, now=now, get=get)
            if alert is not None:
                alerts.setdefault(alert.id, alert)
    return sorted(alerts.values(), key=lambda a: a.tier_rank)


def country_summaries(
    country: str, *, now: datetime, clock: Callable[[], float], get: Get = http_get
) -> tuple[list[WeatherAlert], dict[str, dict[str, str]]]:
    """List a country's warnings from its index. Fetch CAP only when opened."""
    alerts: dict[str, WeatherAlert] = {}
    detail: dict[str, dict[str, str]] = {}
    for row in _feed(country, get, clock):
        if row.get("status", "Actual").lower() != "actual":
            continue
        if row.get("message_type", "Alert").lower() == "cancel":
            continue
        expires = cap.parse_time(row.get("expires", ""))
        if expires is not None and expires <= now:
            continue
        alert = _fallback(row)
        alerts.setdefault(alert.id, alert)
        detail.setdefault(alert.id, row)
    return sorted(alerts.values(), key=lambda alert: alert.tier_rank), detail


def summary_detail(
    row: dict[str, str], *, cache: SourceCache, language: str
) -> WeatherAlert | None:
    languages = (language, "en") if language != "en" else ("en",)
    return alert_from_row(
        row, cache, languages=languages, now=datetime.now(UTC), get=http_get, allow_fallback=False
    )
