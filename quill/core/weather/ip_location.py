"""Suggest My Location: the town an internet address appears to come from.

Quill Weather 3.0.3. When the person presses **Suggest My Location** in Add
Weather Location, ask a keyless IP-location service where this connection
appears to be, and offer the answer as one *approximate* search result they
can add or ignore. It is never saved by itself and never looked up without a
press.

The services are the two the BTSpeak edition uses, in the same order:
``ipapi.co`` first, then ``ipwho.is`` when the first fails or says it is over
its daily limit. Both are reached through Weather's one reviewed HTTPS helper
(:func:`quill.core.weather._http.http_json`), so the request is HTTPS only,
verified, capped and time-limited, and the network egress audit already has
the row (``core/weather/_http.py::_open``).

Nothing is kept: no cache file, and the IP address in the reply is never read.
Unlike BTSpeak (which caches the address and the internet provider), only the
latitude, longitude, city, region and country are taken, and only into the
returned result. A failure is described by its kind, never by its content.

wx-free, strict-typed, Safe-Mode-gated.
"""

from __future__ import annotations

import math
import urllib.error
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from quill.core.weather._http import HTTP_ERRORS, http_json, request_timeout
from quill.core.weather.geocoding import GeocodeResult, WeatherGeocodeError, refuse_in_safe_mode

__all__ = [
    "APPROXIMATE",
    "PROVIDERS",
    "NEAR_KM",
    "IpLocationError",
    "distance_km",
    "nearby_saved",
    "result_from_ipapi",
    "result_from_ipwhois",
    "suggest_location",
]

#: Said after the place's name everywhere it is shown, so nobody mistakes an
#: internet-address guess for a searched place.
APPROXIMATE = "(approximate)"

#: The lookup is a button press waiting for an answer, as a search is.
_TIMEOUT_SECONDS = 6.0


class IpLocationError(WeatherGeocodeError):
    """No suggestion could be made; the message says why, plainly."""

    code = "QUILL-WEATHER-IPLOC-REQUEST"


OFFLINE = (
    "Could not reach the location service. Check your connection, or search for your town instead."
)
BUSY = "The location services are busy. Search for your town instead."
NO_PLACE = "Your internet address did not give a location. Search for your town instead."


def _text(value: object) -> str:
    return str(value).strip() if isinstance(value, (str, int, float)) else ""


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _rate_limited(data: Mapping[str, Any]) -> bool:
    """A provider over its limit says so in the body, under HTTP 200."""
    words = f"{_text(data.get('reason'))} {_text(data.get('message'))}".casefold()
    return "ratelimit" in words.replace(" ", "") or "rate limit" in words


def _result(
    latitude: object, longitude: object, city: str, region: str, country: str, code: str
) -> GeocodeResult | None:
    lat, lon = _number(latitude), _number(longitude)
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    if lat == 0 and lon == 0:  # "null island": a provider's way of saying unknown
        return None
    place = ", ".join(part for part in (city, region, country) if part)
    if not place:
        place = f"{lat:.2f}, {lon:.2f}"
    return GeocodeResult(
        latitude=round(lat, 4),
        longitude=round(lon, 4),
        name=city,
        state=region,
        query="Suggest My Location",
        full_name=f"{place} {APPROXIMATE}",
        country_code=code.upper() if len(code) == 2 else "",
    )


def result_from_ipapi(data: object) -> GeocodeResult | None:
    """Read an ``ipapi.co/json`` reply, or None when it gives no usable place."""
    if not isinstance(data, Mapping) or data.get("error") or _rate_limited(data):
        return None
    return _result(
        data.get("latitude"),
        data.get("longitude"),
        _text(data.get("city")),
        _text(data.get("region")),
        _text(data.get("country_name")),
        _text(data.get("country_code")),
    )


def result_from_ipwhois(data: object) -> GeocodeResult | None:
    """Read an ``ipwho.is`` reply, or None when it gives no usable place."""
    if not isinstance(data, Mapping) or data.get("success") is False or _rate_limited(data):
        return None
    return _result(
        data.get("latitude"),
        data.get("longitude"),
        _text(data.get("city")),
        _text(data.get("region")),
        _text(data.get("country")),
        _text(data.get("country_code")),
    )


#: Tried in order; the second only when the first gave nothing usable.
PROVIDERS: tuple[tuple[str, Callable[[object], GeocodeResult | None]], ...] = (
    ("https://ipapi.co/json/", result_from_ipapi),
    ("https://ipwho.is/", result_from_ipwhois),
)


#: An internet-address location is a town, not a street: a saved place this
#: close is the same place, and offering it again would only make a duplicate.
NEAR_KM = 25.0


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two points, in kilometres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(a)))


def nearby_saved(result: GeocodeResult, saved: Iterable[Any]) -> Any | None:
    """The first saved place within :data:`NEAR_KM` of *result*, else None.

    *saved* holds anything with ``latitude`` and ``longitude`` (a
    ``WeatherLocation``); the match is returned so the window can name it.
    """
    for place in saved:
        lat, lon = (
            _number(getattr(place, "latitude", None)),
            _number(getattr(place, "longitude", None)),
        )
        if lat is None or lon is None:
            continue
        if distance_km(result.latitude, result.longitude, lat, lon) <= NEAR_KM:
            return place
    return None


def suggest_location(
    *, safe_mode: bool = False, fetch: Callable[[str], Any] = http_json
) -> GeocodeResult:
    """The approximate place this connection comes from, as a search result.

    Raises :class:`IpLocationError` with a sentence the window can speak when
    no provider answers usefully. Safe Mode refuses before any request.
    """
    refuse_in_safe_mode(safe_mode)
    reached = busy = False
    for url, parse in PROVIDERS:
        try:
            with request_timeout(_TIMEOUT_SECONDS):
                data = fetch(url)
        except urllib.error.HTTPError as error:  # it answered, with a refusal
            reached = True
            busy = busy or error.code in (403, 429)
            continue
        except ValueError:  # not JSON, such as a captive portal's sign-in page
            reached = True
            continue
        except HTTP_ERRORS:  # never reached: offline, refused, timed out
            continue
        reached = True
        result = parse(data)
        if result is not None:
            return result
        busy = busy or (isinstance(data, Mapping) and _rate_limited(data))
    raise IpLocationError(BUSY if busy else NO_PLACE if reached else OFFLINE)
