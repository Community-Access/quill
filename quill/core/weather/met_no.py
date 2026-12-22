"""MET Norway weather alerts (MetAlerts 2.0) for Quill Weather.

The Norwegian Meteorological Institute publishes its warnings as an RSS feed
(one item per alert, filterable by a latitude and longitude) and, for each alert,
a CAP file with the full text in Norwegian and English. Both are keyless and
free under Creative Commons 4.0 BY. MET Norway's terms ask for three things this
module is built around:

* **An identifying User-Agent**, or the service answers 403. Every request here
  goes through ``_http`` with the project's User-Agent exactly as it is built
  elsewhere.
* **No identical request before the previous answer expires**, and no polling for
  alerts more than once every ten minutes. The feed for a place is remembered for
  at least ten minutes (longer when the reply's ``Expires`` says so).
* **Each CAP file once.** A CAP file never changes, so it is fetched a single
  time, remembered, and forgotten only after the feed stops listing it.

Coordinates are truncated to four decimals, as the terms require.

A failure is never an empty answer. When the feed is reachable but one alert's
CAP file is not, the alert is still told, from the feed's own title and
description, rather than dropped.

wx-free, strict-typed, HTTPS-only through ``_http``.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

from quill.core import safe_xml
from quill.core.error_codes import CodedError
from quill.core.weather import cap
from quill.core.weather._http import HTTP_ERRORS, HttpResponse, http_get
from quill.core.weather.models import WeatherAlert
from quill.core.weather.source_cache import SourceCache

_BASE = "https://api.met.no/weatherapi/metalerts/2.0/"
#: MET Norway asks for no more than one alert poll every ten minutes.
MIN_POLL_SECONDS = 10 * 60
SENDER = "MET Norway"


class MetNoError(CodedError):
    """A MET Norway request failed or answered with something unusable."""

    code = "QUILL-WEATHER-METNO-REQUEST"


def feed_url(lat: float, lon: float) -> str:
    """The alert feed for a point, coordinates cut to four decimals."""
    return f"{_BASE}current?lat={lat:.4f}&lon={lon:.4f}"


def languages_for(preferred: str) -> tuple[str, ...]:
    """Which CAP language to read: Norwegian for Norwegian users, else English."""
    if preferred == "no":
        return ("no", "nb", "nn", "en")
    return ("en", "no")


# -- the RSS feed ------------------------------------------------------------------


def items_from_rss(xml: str | bytes) -> list[dict[str, str]]:
    """The alerts listed by the feed: id, CAP link, title and description."""
    try:
        root = safe_xml.fromstring(xml)
    except (safe_xml.ParseError, safe_xml.UnsafeXMLError, ValueError, TypeError) as error:
        raise MetNoError("MET Norway sent a feed Quill Weather could not read.") from error
    items: list[dict[str, str]] = []
    for item in root.iter("item"):
        fields = {child.tag.rsplit("}", 1)[-1]: (child.text or "").strip() for child in item}
        ident = fields.get("guid", "")
        if ident:
            items.append({
                "id": ident,
                "link": fields.get("link", ""),
                "title": fields.get("title", ""),
                "description": fields.get("description", ""),
            })
    return items


def _expires_epoch(response: HttpResponse, now: float) -> float:
    """When the feed may be asked again: the later of its ``Expires`` and the
    ten-minute floor."""
    floor = now + MIN_POLL_SECONDS
    raw = response.headers.get("expires", "")
    if raw:
        try:
            return max(floor, parsedate_to_datetime(raw).timestamp())
        except (TypeError, ValueError):
            pass
    return floor


# -- one CAP file, kept ------------------------------------------------------------


def _fetch_cap(link: str, cache: SourceCache, get: Callable[..., HttpResponse]) -> cap.CapMessage:
    """One alert's CAP file, fetched the first time and never again."""
    key = f"metno:cap:{link}"
    stored = cache.get(key, 10**9)
    if isinstance(stored, dict):
        return cap.message_from_dict(stored)
    if not link.startswith(_BASE):
        raise MetNoError("An alert pointed somewhere other than MET Norway.")
    message = cap.parse_cap(get(link, accept="application/xml").body)
    cache.put(key, cap.message_to_dict(message))
    return message


def _fallback_alert(item: dict[str, str]) -> WeatherAlert:
    """The alert as the feed itself describes it, when its CAP file could not be
    read: less detail, but never silence."""
    title = item.get("title", "") or "Weather alert"
    return WeatherAlert(
        id=item["id"],
        event=title.split(",", 1)[0].strip() or "Weather alert",
        headline=title,
        description=item.get("description", ""),
        sender_name=SENDER,
    )


def summary_detail(
    item: dict[str, str],
    cache: SourceCache,
    *,
    language: str,
    now: datetime,
    get: Callable[..., HttpResponse] = http_get,
) -> WeatherAlert | None:
    message = _fetch_cap(item["link"], cache, get)
    display = cap.pick_info(message, languages_for(language))
    if display is None or not cap.is_live(message, display, now):
        return None
    english = cap.pick_info(message, ("en",))
    return cap.cap_to_alert(message, display, english, sender=SENDER)


def alerts_from_items(
    items: list[dict[str, str]],
    cache: SourceCache,
    *,
    language: str = "en",
    now: datetime | None = None,
    get: Callable[..., HttpResponse] = http_get,
) -> list[WeatherAlert]:
    now = now or datetime.now(UTC)
    alerts: list[WeatherAlert] = []
    for item in items:
        try:
            alert = summary_detail(item, cache, language=language, now=now, get=get)
        except (*HTTP_ERRORS, MetNoError):
            alert = _fallback_alert(item)
        if alert is not None:
            alerts.append(alert)
    alerts.sort(key=lambda a: a.tier_rank)
    return alerts


def _feed_items(
    key: str,
    url: str,
    store: SourceCache,
    *,
    get: Callable[..., HttpResponse],
    clock: Callable[[], float],
) -> tuple[list[dict[str, str]], float]:
    cached = store.get_stale(key)
    if cached is not None:
        data, stored_at = cached
        if isinstance(data, dict) and clock() < float(data.get("until", 0)):
            return list(data.get("items", [])), stored_at
    try:
        response = get(url, accept="application/rss+xml")
    except HTTP_ERRORS as error:
        raise MetNoError(f"Could not reach MET Norway: {error}") from error
    items = items_from_rss(response.body)
    checked = clock()
    store.put(key, {"until": _expires_epoch(response, checked), "items": items})
    return items, checked


def country_summaries(
    cache: SourceCache,
    *,
    get: Callable[..., HttpResponse] = http_get,
    clock: Callable[[], float] = time.time,
) -> tuple[list[WeatherAlert], dict[str, dict[str, str]], float]:
    """Browse the national index without requesting every full CAP document."""
    items, checked = _feed_items(
        "metno:feed:national", f"{_BASE}current.rss", cache, get=get, clock=clock
    )
    detail = {item["id"]: item for item in items}
    return [_fallback_alert(item) for item in detail.values()], detail, checked


def active_alerts(
    lat: float,
    lon: float,
    *,
    language: str = "en",
    cache: SourceCache | None = None,
    now: datetime | None = None,
    get: Callable[..., HttpResponse] = http_get,
    clock: Callable[[], float] = time.time,
) -> list[WeatherAlert]:
    """MET Norway's live point alerts, using the provider's cache lifetime."""
    store = cache if cache is not None else SourceCache()
    key = f"metno:feed:{lat:.4f},{lon:.4f}"
    items, _checked = _feed_items(key, feed_url(lat, lon), store, get=get, clock=clock)
    return alerts_from_items(items, store, language=language, now=now, get=get)
