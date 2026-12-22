"""Free, no-account geocoding for QUILL Weather.

Candidate search stays worldwide through Nominatim/OpenStreetMap, including
country-labelled postal matches. A five-digit US ZIP also has a short
Zippopotam.us fallback when Nominatim is empty, times out or fails. The older
single-result :func:`geocode` entry point uses Zippopotam for US ZIP and
city/state queries. NWS itself does not geocode addresses (see PRD 7.3), so a
separate provider is required; a bare ``lat,lon`` string is parsed locally
with no network call at all.

wx-free, strict-typed, HTTPS-only, egress-audited, Safe-Mode-gated.
"""

from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass

from quill.core.error_codes import CodedError
from quill.core.weather import zones
from quill.core.weather._http import HTTP_ERRORS, http_json, request_timeout

_ZIP_RE = re.compile(r"^\s*(\d{5})\s*$")
_LATLON_RE = re.compile(r"^\s*(-?\d{1,3}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*$")
_CITY_STATE_RE = re.compile(r"^\s*(.+?)\s*,\s*([A-Za-z]{2})\s*$")
# A geocoder is an entry field, not a report: keep a stalled OpenStreetMap
# request short enough to try the US ZIP fallback and finish with an answer.
_SEARCH_TIMEOUT_SECONDS = 6.0


class WeatherGeocodeError(CodedError):
    """A location could not be resolved to coordinates."""

    code = "QUILL-WEATHER-GEOCODE-REQUEST"


@dataclass(slots=True)
class GeocodeResult:
    latitude: float
    longitude: float
    name: str  # "Tucson"
    state: str  # "AZ" or "Arizona"
    query: str  # what was typed
    #: The provider's full descriptive name, when available -- used to tell
    #: apart same-named places in a search list ("Springfield, Sangamon County,
    #: Illinois" vs "Springfield, Greene County, Missouri").
    full_name: str = ""
    #: An NWS zone or county code, when the place typed was one.
    zone_id: str = ""
    #: ISO 3166-1 alpha-2 country code ("US"), "" when the provider gave none.
    country_code: str = ""

    @property
    def display_name(self) -> str:
        if self.full_name:
            return self.full_name
        return f"{self.name}, {self.state}".strip(", ") if self.name else self.query


def refuse_in_safe_mode(safe_mode: bool) -> None:
    if safe_mode:
        raise WeatherGeocodeError("Weather is a network service and is disabled in Safe Mode.")


def parse_latlon(text: str) -> GeocodeResult | None:
    """Parse a bare ``lat,lon`` string with no network call, else None."""
    m = _LATLON_RE.match(text or "")
    if not m:
        return None
    lat, lon = float(m.group(1)), float(m.group(2))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return GeocodeResult(latitude=lat, longitude=lon, name="", state="", query=text.strip())


def geocode(query: str, *, safe_mode: bool = False) -> GeocodeResult:
    """Resolve a ZIP, a "City, ST" pair, or a bare "lat,lon" to coordinates.

    Order: bare coordinates are parsed locally (no request); a 5-digit ZIP and a
    "City, ST" pair each hit Zippopotam. Raises :class:`WeatherGeocodeError`
    with a plain message the UI can show when nothing resolves."""
    text = (query or "").strip()
    if not text:
        raise WeatherGeocodeError("Enter a ZIP code, a city and state, or coordinates.")

    local = parse_latlon(text)
    if local is not None:
        return local

    refuse_in_safe_mode(safe_mode)

    zip_match = _ZIP_RE.match(text)
    if zip_match:
        return _zippopotam(f"https://api.zippopotam.us/us/{zip_match.group(1)}", text)

    city_state = _CITY_STATE_RE.match(text)
    if city_state:
        city = urllib.parse.quote(city_state.group(1).strip())
        state = city_state.group(2).upper()
        return _zippopotam(f"https://api.zippopotam.us/us/{state}/{city}", text)

    raise WeatherGeocodeError(
        f"Could not read '{text}'. Try a 5-digit ZIP, 'City, ST', or 'lat,lon'."
    )


def search(query: str, *, limit: int = 10, safe_mode: bool = False) -> list[GeocodeResult]:
    """Search for places matching free text -- a ZIP, city, county, or address
    -- anywhere in the world, and return the candidates to choose from (PRD 6.1,
    #1187). Uses the free, keyless Nominatim (OpenStreetMap) search, which --
    unlike a bare ZIP lookup -- disambiguates same-named places. A bare
    ``lat,lon`` is returned as the single exact point with no request. US
    locations get the authoritative NWS forecast; everywhere else falls back to
    the worldwide Open-Meteo forecast."""
    text = (query or "").strip()
    if not text:
        return []
    local = parse_latlon(text)
    if local is not None:
        return [local]

    refuse_in_safe_mode(safe_mode)
    code = zones.parse_code(text)
    if code:  # a forecast zone or county, watched directly
        try:
            zone = zones.resolve(code)
        except zones.ZoneError as error:
            raise WeatherGeocodeError(str(error)) from error
        return [
            GeocodeResult(
                latitude=zone.latitude,
                longitude=zone.longitude,
                name=zone.name,
                state=zone.state,
                query=text,
                full_name=zone.label,
                zone_id=zone.code,
                country_code="US",
            )
        ]
    limit = max(1, min(20, limit))
    # No countrycodes filter: worldwide search so places like "Brno, Czech
    # Republic" resolve, not just US (#1187).
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({
        "q": text,
        "format": "jsonv2",
        "limit": limit,
        "addressdetails": 1,
        # Names in English, as the rest of the app speaks: without this a German
        # postcode came back as "..., Bayern, Deutschland" and read as garbage.
        "accept-language": "en",
    })
    primary_error: BaseException | None = None
    data: object = None
    try:
        with request_timeout(_SEARCH_TIMEOUT_SECONDS):
            data = http_json(url)
        results = results_from_nominatim(data, text)
    except HTTP_ERRORS as error:
        primary_error = error
        results = []

    zip_match = _ZIP_RE.match(text)
    if zip_match is None or (
        results and _has_postcode_in_country(data, zip_match.group(1), country_code="US")
    ):
        if primary_error is not None:
            raise WeatherGeocodeError(f"Could not search for '{text}'.") from primary_error
        return results

    # Nominatim is still the worldwide provider.  A bare five-digit query gets
    # one US-specific safety net when that provider has no US postal row, is
    # empty, times out, or fails.  Keep any non-US rows it did return: people
    # can search a postal code used outside the US too, and the country is part
    # of the label that disambiguates it.
    code = zip_match.group(1)
    try:
        with request_timeout(_SEARCH_TIMEOUT_SECONDS):
            fallback = _zippopotam(f"https://api.zippopotam.us/us/{code}", text)
    except WeatherGeocodeError:
        if results:
            return results
        if primary_error is not None:
            raise WeatherGeocodeError(f"Could not search for '{text}'.") from primary_error
        return []
    fallback.full_name = _us_zip_fallback_label(code, fallback)
    fallback.country_code = "US"
    if any(
        result.country_code == "US"
        and abs(result.latitude - fallback.latitude) < 0.0001
        and abs(result.longitude - fallback.longitude) < 0.0001
        for result in results
    ):
        return results
    return [fallback, *results]


#: A bare postal code: digits only, as typed for a US ZIP or most countries' codes.
_POSTCODE_RE = re.compile(r"^\s*(\d{4,6})\s*$")


def results_from_nominatim(data: object, query: str) -> list[GeocodeResult]:
    """Parse a Nominatim search response into candidates (pure, testable).

    A bare postal code ("85746") is searched worldwide, so it also matched other
    countries' postcodes and things that merely contain the number (a road, a
    building), listed as if they were the same kind of place (2026-12-01). For
    such a query: only real postcode matches are kept (everything is kept if
    none is), US results come first, and each says its country plainly.
    """
    parsed: list[tuple[GeocodeResult, bool]] = []
    if not isinstance(data, list):
        return []
    postcode = _POSTCODE_RE.match(query or "")
    wanted = postcode.group(1) if postcode else ""
    for item in data:
        if not isinstance(item, dict):
            continue
        try:
            lat = float(item["lat"])
            lon = float(item["lon"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        raw_addr = item.get("address")
        addr = raw_addr if isinstance(raw_addr, dict) else {}
        name = str(
            addr.get("city")
            or addr.get("town")
            or addr.get("village")
            or addr.get("hamlet")
            or addr.get("county")
            or item.get("name")
            or ""
        ).strip()
        full_name = str(item.get("display_name", "")).strip()
        is_code = bool(wanted) and _is_postcode_match(item, addr, wanted)
        if is_code:
            full_name = _postcode_label(wanted, addr) or full_name
        parsed.append((
            GeocodeResult(
                latitude=lat,
                longitude=lon,
                name=name,
                state=str(addr.get("state", "")).strip(),
                query=query,
                full_name=full_name,
                country_code=str(addr.get("country_code", "")).strip().upper()[:2],
            ),
            is_code,
        ))
    if not wanted:
        return [result for result, _code in parsed]
    matches = [result for result, code in parsed if code] or [result for result, _ in parsed]
    # US first (a five-digit number is most often a ZIP here); otherwise the
    # provider's own order is kept, because sorted() is stable.
    return sorted(matches, key=lambda result: result.country_code != "US")


def _is_postcode_match(item: dict[str, object], addr: dict[str, object], wanted: str) -> bool:
    """Whether a Nominatim row is the postal code *wanted* itself."""
    kind = str(item.get("addresstype") or item.get("type") or "").lower()
    code = re.sub(r"\s+", "", str(addr.get("postcode", "")))
    return kind == "postcode" or code == wanted


def _has_postcode_in_country(data: object, wanted: str, *, country_code: str) -> bool:
    """Whether a raw Nominatim reply contains the wanted postal row in *country_code*."""
    if not isinstance(data, list):
        return False
    for item in data:
        if not isinstance(item, dict):
            continue
        raw_addr = item.get("address")
        addr = raw_addr if isinstance(raw_addr, dict) else {}
        if str(addr.get("country_code", "")).strip().upper()[
            :2
        ] == country_code and _is_postcode_match(item, addr, wanted):
            return True
    return False


def _postcode_label(wanted: str, addr: dict[str, object]) -> str:
    """ "85746 - Tucson, Pima County, Arizona, United States": code, place, country."""
    parts: list[str] = []
    for key in ("city", "town", "village", "hamlet", "suburb", "county", "state", "country"):
        value = str(addr.get(key, "") or "").strip()
        if value and value not in parts:
            parts.append(value)
    return f"{wanted} - {', '.join(parts)}" if parts else ""


def _us_zip_fallback_label(code: str, result: GeocodeResult) -> str:
    """A fallback row still tells a listener which country's postal code won."""
    place = ", ".join(part for part in (result.name, result.state) if part)
    return f"{code} - {place}, United States" if place else f"{code} - United States"


def _zippopotam(url: str, query: str) -> GeocodeResult:
    try:
        data = http_json(url)
    except HTTP_ERRORS as error:  # 404 => unknown ZIP/city, others => network
        raise WeatherGeocodeError(f"Could not find '{query}'.") from error
    return result_from_zippopotam(data, query)


def result_from_zippopotam(data: object, query: str) -> GeocodeResult:
    """Pull the first place out of a Zippopotam response (pure, testable)."""
    if not isinstance(data, dict):
        raise WeatherGeocodeError(f"Could not find '{query}'.")
    places = data.get("places")
    if not isinstance(places, list) or not places:
        raise WeatherGeocodeError(f"Could not find '{query}'.")
    place = places[0]
    try:
        lat = float(place["latitude"])
        lon = float(place["longitude"])
    except (KeyError, TypeError, ValueError) as error:
        raise WeatherGeocodeError(f"Could not read coordinates for '{query}'.") from error
    return GeocodeResult(
        latitude=lat,
        longitude=lon,
        name=str(place.get("place name", "")).strip(),
        state=str(place.get("state abbreviation", "")).strip(),
        query=query,
        country_code="US",
    )
