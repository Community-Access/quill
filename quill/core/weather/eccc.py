"""Environment and Climate Change Canada weather alerts for Quill Weather.

The Meteorological Service of Canada publishes every public alert as GeoJSON
through its OGC API (``api.weather.gc.ca``), keyless and free under the
Environment and Climate Change Canada Data Servers End-use Licence. One request
with a small bounding box around the place returns the alerts whose areas touch
it; this module then checks the point against each area, drops what has ended or
expired, and turns the rest into the same :class:`WeatherAlert` the National
Weather Service produces, in English or French.

Two things the licence and the service shape:

* **The words are Environment Canada's.** An alert's text is passed through
  exactly as issued; only the metadata beside it (severity, kind) is mapped.
* **The collection has no ``datetime`` filter** (it publishes no temporal
  extent, and the service answers a ``datetime`` query with a server error), so
  the end of an alert is judged here, from its status and expiry.

Severity is mapped from the colour Environment Canada gives each alert (yellow,
orange, red) and its stated impact, never from a score of ours: red is Extreme,
orange Severe, yellow Moderate, and a higher stated impact can only raise it.

wx-free, strict-typed, HTTPS-only through ``_http``, Safe-Mode-gated by the caller.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.weather import geo
from quill.core.weather._http import HTTP_ERRORS, http_json
from quill.core.weather.cap import parse_time
from quill.core.weather.models import WeatherAlert
from quill.core.weather.source_cache import SourceCache

COLLECTION_URL = "https://api.weather.gc.ca/collections/weather-alerts/items"
#: Alerts are issued and updated through the day; a minute is polite and fresh.
CACHE_SECONDS = 60
SENDER = "Environment Canada"

_SEVERITY_RANK = ("Minor", "Moderate", "Severe", "Extreme")
_BY_COLOUR = {"yellow": "Moderate", "orange": "Severe", "red": "Extreme"}
_BY_IMPACT = {"minor": "Minor", "moderate": "Moderate", "high": "Severe", "extreme": "Extreme"}
_BY_TYPE = {"warning": "Severe", "watch": "Moderate", "advisory": "Minor", "statement": "Minor"}
_CERTAINTY = {"high": "Likely", "moderate": "Possible", "low": "Unlikely"}
_ENDED = ("ended", "expired", "cancelled", "canceled")


class EcccError(CodedError):
    """An Environment Canada request failed or answered with something unusable."""

    code = "QUILL-WEATHER-ECCC-REQUEST"


def request_url(lat: float, lon: float) -> str:
    """The query for one place: a box a few hundred metres across (the point is
    checked against each area afterwards)."""
    return f"{COLLECTION_URL}?f=json&limit=100&bbox={geo.bbox_around(lat, lon, half_degrees=0.005)}"


def severity_of(props: dict[str, Any]) -> str:
    """CAP-style severity from the colour, the impact and the kind of alert."""
    colour = str(props.get("risk_colour_en") or "").strip().lower()
    impact = str(props.get("impact_en") or "").strip().lower()
    kind = str(props.get("alert_type") or "").strip().lower()
    candidates = [
        _BY_COLOUR.get(colour, ""),
        _BY_IMPACT.get(impact, ""),
        "" if colour else _BY_TYPE.get(kind, ""),
    ]
    ranked = [c for c in candidates if c in _SEVERITY_RANK]
    if not ranked:
        return "Minor"
    return max(ranked, key=_SEVERITY_RANK.index)


def _title(name: str) -> str:
    return " ".join(word[:1].upper() + word[1:] for word in name.strip().split())


def _sentence_case(name: str) -> str:
    name = name.strip()
    return name[:1].upper() + name[1:]


def _live(props: dict[str, Any], now: datetime) -> bool:
    status = str(props.get("status_en") or props.get("display_status") or "").strip().lower()
    if status in _ENDED:
        return False
    expires = parse_time(str(props.get("expiration_datetime") or ""))
    return expires is None or expires > now


def alert_from_feature(feature: dict[str, Any], language: str = "en") -> WeatherAlert | None:
    """One feature as a :class:`WeatherAlert`, in ``en`` or ``fr``."""
    props = feature.get("properties")
    if not isinstance(props, dict):
        return None
    name_en = str(props.get("alert_name_en") or props.get("alert_short_name_en") or "").strip()
    if not name_en:
        return None
    french = language == "fr"
    name = str(props.get("alert_name_fr") or "").strip() if french else name_en
    kind = str(props.get("alert_type") or "").strip().lower()
    urgency = "Future" if kind == "watch" else "Expected"
    text = str(props.get("alert_text_fr" if french else "alert_text_en") or "")
    place = str(props.get(f"feature_name_{'fr' if french else 'en'}") or "").strip()
    province = str(props.get("province") or "").strip()
    area = ", ".join(part for part in (place, province) if part)
    event = _sentence_case(name) if french else _title(name)
    return WeatherAlert(
        id=str(feature.get("id") or props.get("feature_id") or ""),
        event=event,
        event_key=_title(name_en),
        severity=severity_of(props),
        urgency=urgency,
        certainty=_CERTAINTY.get(str(props.get("confidence_en") or "").strip().lower(), ""),
        headline=f"{event}, {area}" if area else event,
        description=text,
        area_description=area,
        effective=str(props.get("publication_datetime") or ""),
        onset=str(props.get("validity_datetime") or ""),
        expires=str(props.get("expiration_datetime") or ""),
        ends=str(props.get("event_end_datetime") or ""),
        sender_name=SENDER,
    )


def alerts_from_json(
    data: object,
    lat: float | None,
    lon: float | None,
    *,
    now: datetime | None = None,
    language: str = "en",
) -> list[WeatherAlert]:
    """The live alerts whose area contains the point, most severe first."""
    now = now or datetime.now(UTC)
    features = data.get("features") if isinstance(data, dict) else None
    found: dict[str, WeatherAlert] = {}
    for feature in features or []:
        if not isinstance(feature, dict) or not isinstance(feature.get("properties"), dict):
            continue
        if not _live(feature["properties"], now):
            continue
        geometry = feature.get("geometry")
        # A feature without a shape cannot be placed; one with a shape must hold the point.
        if (
            lat is not None
            and lon is not None
            and geometry is not None
            and not geo.geometry_contains(geometry, lat, lon)
        ):
            continue
        alert = alert_from_feature(feature, language)
        if alert is not None and alert.id:
            found.setdefault(alert.id, alert)
    return sorted(found.values(), key=lambda a: a.tier_rank)


def active_alerts(
    lat: float,
    lon: float,
    *,
    language: str = "en",
    cache: SourceCache | None = None,
    now: datetime | None = None,
    get: Callable[[str], Any] = http_json,
) -> list[WeatherAlert]:
    """Environment Canada's live alerts for a place. Raises :class:`EcccError`
    when the service cannot be reached or answers with something unreadable; an
    empty list means the service answered and there are none."""
    key = f"eccc:{lat:.3f},{lon:.3f}"
    data = cache.get(key, CACHE_SECONDS) if cache is not None else None
    if data is None:
        try:
            data = get(request_url(lat, lon))
        except HTTP_ERRORS as error:
            raise EcccError(f"Could not reach Environment Canada: {error}") from error
        if not isinstance(data, dict) or not isinstance(data.get("features"), list):
            raise EcccError("Environment Canada sent a reply Quill Weather could not read.")
        if cache is not None:
            cache.put(key, data)
    return alerts_from_json(data, lat, lon, now=now, language=language)
