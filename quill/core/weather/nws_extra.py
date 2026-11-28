"""More from the National Weather Service: the latest station reading, and the
forecasters' own text (the Area Forecast Discussion and the Hazardous Weather
Outlook).

**The reading.** ``Right now at Dulles: 41 degrees, light rain, wind northwest 12
miles per hour. As of 2:52 PM.`` comes from the stations nearest the place, tried
in order: a station often reports some fields and not others, and sometimes
nothing for an hour, so the first station that gives a temperature wins and
anything a station left empty is simply not said. A reading is always honest
about its age.

**The text.** Forecasters write the discussion for each other, in capitals, with
``&&`` markers and shorthand. :func:`clean_product_text` turns it into something
that reads well aloud; the words and numbers are the forecasters' own. These are
offered on request and never put in the default summary, because they are long.

Nothing here is a warning: a reading is a reading and a discussion is a
discussion; alerts come only from the alert pipeline.

wx-free, strict-typed, HTTPS-only through ``_http``.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from quill.core.weather import nws
from quill.core.weather._http import HTTP_ERRORS, http_json
from quill.core.weather.nws import WeatherError
from quill.core.weather.settings import WeatherSettings
from quill.core.weather.source_cache import SourceCache

_API = "https://api.weather.gov"
POINT_SECONDS = 24 * 3600
STATION_LIST_SECONDS = 24 * 3600
OBSERVATION_SECONDS = 5 * 60
PRODUCT_SECONDS = 30 * 60
#: How many nearby stations to try before saying there is no usable reading.
STATIONS_TO_TRY = 4

Get = Callable[[str], Any]


@dataclass(slots=True)
class Reading:
    """A station's latest observation, as the service gave it (nulls kept)."""

    station_id: str = ""
    station_name: str = ""
    description: str = ""
    temperature_c: float | None = None
    wind_kmh: float | None = None
    gust_kmh: float | None = None
    wind_degrees: float | None = None
    humidity: float | None = None
    observed_at: str = ""

    def has_numbers(self) -> bool:
        return self.temperature_c is not None


# -- places and stations -----------------------------------------------------------


def _point(lat: float, lon: float, cache: SourceCache, get: Get) -> dict[str, str]:
    key = f"nws:point:{lat:.4f},{lon:.4f}"
    stored = cache.get(key, POINT_SECONDS)
    if isinstance(stored, dict):
        return {k: str(v) for k, v in stored.items()}
    try:
        meta = nws.point_from_json(get(f"{_API}/points/{lat:.4f},{lon:.4f}"))
    except HTTP_ERRORS as error:
        raise WeatherError(f"Could not reach the National Weather Service: {error}") from error
    packed = {
        "office": meta.office,
        "stations": meta.observation_stations_url,
        "time_zone": meta.time_zone,
    }
    cache.put(key, packed)
    return packed


def _stations(url: str, cache: SourceCache, get: Get) -> list[tuple[str, str]]:
    key = f"nws:stations:{url}"
    stored = cache.get(key, STATION_LIST_SECONDS)
    if isinstance(stored, list):
        return [(str(a), str(b)) for a, b in stored]
    data = get(url)
    found: list[tuple[str, str]] = []
    for feature in (data.get("features") if isinstance(data, dict) else None) or []:
        props = feature.get("properties") if isinstance(feature, dict) else None
        if isinstance(props, dict) and props.get("stationIdentifier"):
            found.append((str(props["stationIdentifier"]), str(props.get("name", ""))))
    cache.put(key, [list(pair) for pair in found[:STATIONS_TO_TRY]])
    return found[:STATIONS_TO_TRY]


def reading_from_json(data: object, *, station_name: str = "") -> Reading:
    """Pure: an ``observations/latest`` reply as a :class:`Reading`. Fields the
    station left null stay None; units are read from the reply, not assumed."""
    props = data.get("properties") if isinstance(data, dict) else None
    if not isinstance(props, dict):
        return Reading(station_name=station_name)

    def number(name: str) -> tuple[float | None, str]:
        value, unit = nws._value_and_unit(props.get(name))
        return value, unit

    temp, temp_unit = number("temperature")
    if temp is not None and "degF" in temp_unit:
        temp = (temp - 32) * 5 / 9
    wind, wind_unit = number("windSpeed")
    gust, gust_unit = number("windGust")
    humidity, _ = number("relativeHumidity")
    degrees, _ = number("windDirection")
    return Reading(
        station_id=str(props.get("station", "")).rsplit("/", 1)[-1],
        station_name=station_name,
        description=str(props.get("textDescription") or "").strip(),
        temperature_c=None if temp is None else round(temp, 1),
        wind_kmh=_kmh(wind, wind_unit),
        gust_kmh=_kmh(gust, gust_unit),
        wind_degrees=degrees,
        humidity=humidity,
        observed_at=str(props.get("timestamp") or ""),
    )


def _kmh(value: float | None, unit: str) -> float | None:
    if value is None:
        return None
    return value * 3.6 if "m_s" in unit else value


def latest_reading(lat: float, lon: float, *, cache: SourceCache, get: Get = http_json) -> Reading:
    """The first nearby station that reports a temperature (else the first that
    reported anything). Raises ``WeatherError`` when the service cannot be
    reached."""
    point = _point(lat, lon, cache, get)
    try:
        stations = _stations(point["stations"], cache, get)
        first: Reading | None = None
        for station_id, name in stations:
            key = f"nws:obs:{station_id}"
            data = cache.get(key, OBSERVATION_SECONDS)
            if data is None:
                data = get(f"{_API}/stations/{station_id}/observations/latest")
                cache.put(key, data)
            reading = reading_from_json(data, station_name=name)
            if reading.has_numbers():
                return reading
            first = first or reading
    except HTTP_ERRORS as error:
        raise WeatherError(f"Could not reach the National Weather Service: {error}") from error
    return first or Reading()


# -- words -------------------------------------------------------------------------

_DROP_WORDS = {
    "airport",
    "international",
    "intl",
    "municipal",
    "regional",
    "field",
    "airfield",
    "county",
    "memorial",
    "national",
    "air",
    "force",
    "base",
    "arpt",
}


def short_station_name(name: str) -> str:
    """'Washington/Dulles International Airport' becomes 'Dulles'."""
    if not name.strip():
        return ""
    place = name.split("/")[-1]
    words = [w for w in re.split(r"[\s,]+", place) if w]
    kept = [w for w in words if w.lower().strip(".") not in _DROP_WORDS]
    return " ".join(kept or words)


_POINTS_16 = (
    "north",
    "north-northeast",
    "northeast",
    "east-northeast",
    "east",
    "east-southeast",
    "southeast",
    "south-southeast",
    "south",
    "south-southwest",
    "southwest",
    "west-southwest",
    "west",
    "west-northwest",
    "northwest",
    "north-northwest",
)


def _wind_from(degrees: float) -> str:
    return _POINTS_16[int(((degrees % 360) / 22.5) + 0.5) % 16]


def age_minutes(observed_at: str, now: datetime) -> int | None:
    from quill.core.weather.cap import parse_time

    when = parse_time(observed_at)
    if when is None:
        return None
    return max(0, int((now - when).total_seconds() // 60))


def reading_sentence(
    reading: Reading,
    settings: WeatherSettings,
    *,
    now: datetime | None = None,
    time_zone: str = "",
) -> str:
    """The reading as speech. Say what is known, leave out what is not, and say
    when it was taken whenever it is not fresh."""
    from quill.core.weather import render

    now = now or datetime.now(UTC)
    where = short_station_name(reading.station_name) or reading.station_id
    lead = f"Right now at {where}" if where else "Right now at the nearest station"
    parts: list[str] = []
    if reading.temperature_c is not None:
        value = (
            reading.temperature_c
            if settings.temperature_unit == "C"
            else (reading.temperature_c * 9 / 5 + 32)
        )
        parts.append(f"{int(round(value))} degrees")
    if reading.description:
        parts.append(reading.description.lower())
    if reading.wind_kmh is not None:
        mph = reading.wind_kmh / 1.609344
        speed = render.convert_wind_mph(mph, settings.wind_unit) or 0
        unit = render._WIND_UNIT_WORDS.get(settings.wind_unit, settings.wind_unit)
        if int(round(speed)) == 0:
            parts.append("calm wind")
        else:
            heading = (
                f"{_wind_from(reading.wind_degrees)} " if reading.wind_degrees is not None else ""
            )
            parts.append(f"wind {heading}{int(round(speed))} {unit}")
    if not parts:
        return (
            f"{where or 'The nearest station'} sent no readings just now. "
            "That is not the same as calm, clear weather."
        )
    sentence = f"{lead}: {', '.join(parts)}."
    minutes = age_minutes(reading.observed_at, now)
    if minutes is not None and minutes >= 10 and reading.observed_at:
        stamp = render.friendly_datetime(reading.observed_at, time_zone)
        clock = stamp.split(" at ")[-1] if " at " in stamp else stamp
        sentence += f" As of {clock}."
    return sentence


# -- the forecasters' text ---------------------------------------------------------

AFD = "AFD"
HWO = "HWO"
PRODUCT_NAMES = {AFD: "Area Forecast Discussion", HWO: "Hazardous Weather Outlook"}


@dataclass(slots=True)
class TextProduct:
    code: str = ""
    office: str = ""
    issued: str = ""
    text: str = ""
    time_zone: str = ""


def fetch_product(
    code: str, lat: float, lon: float, *, cache: SourceCache, get: Get = http_json
) -> TextProduct:
    """The latest AFD or HWO for the forecast office serving the place. Raises
    ``WeatherError`` when the service cannot be reached; an office that has
    published none returns an empty product."""
    point = _point(lat, lon, cache, get)
    office = point.get("office", "")
    if not office:
        raise WeatherError("The National Weather Service did not name a forecast office.")
    key = f"nws:product:{code}:{office}"
    stored = cache.get(key, PRODUCT_SECONDS)
    if isinstance(stored, dict):
        return TextProduct(**{k: str(v) for k, v in stored.items()})
    try:
        listing = get(f"{_API}/products/types/{code}/locations/{office}")
        entries = listing.get("@graph") if isinstance(listing, dict) else None
        if not entries or not isinstance(entries[0], dict) or not entries[0].get("id"):
            return TextProduct(code=code, office=office)
        product = get(f"{_API}/products/{entries[0]['id']}")
    except HTTP_ERRORS as error:
        raise WeatherError(f"Could not reach the National Weather Service: {error}") from error
    found = TextProduct(
        code=code,
        office=office,
        issued=str(product.get("issuanceTime", "")) if isinstance(product, dict) else "",
        text=str(product.get("productText", "")) if isinstance(product, dict) else "",
        time_zone=point.get("time_zone", ""),
    )
    cache.put(
        key,
        {
            "code": code,
            "office": office,
            "issued": found.issued,
            "text": found.text,
            "time_zone": found.time_zone,
        },
    )
    return found


_ABBREVIATIONS = {
    "QPF": "forecast precipitation amount",
    "POPs": "chances of precipitation",
    "PoPs": "chances of precipitation",
    "POP": "chance of precipitation",
    "PoP": "chance of precipitation",
    "CWA": "forecast area",
    "KT": "knots",
    "KTS": "knots",
    "SFC": "surface",
    "WAA": "warm air advection",
    "CAA": "cold air advection",
    "MVFR": "marginal visual flight rules",
    "LIFR": "low instrument flight rules",
    "IFR": "instrument flight rules",
    "VFR": "visual flight rules",
    "NWS": "the National Weather Service",
    "SPC": "the Storm Prediction Center",
    "WPC": "the Weather Prediction Center",
    "EST": "Eastern Standard Time",
    "EDT": "Eastern Daylight Time",
    "CST": "Central Standard Time",
    "CDT": "Central Daylight Time",
    "MST": "Mountain Standard Time",
    "MDT": "Mountain Daylight Time",
    "PST": "Pacific Standard Time",
    "PDT": "Pacific Daylight Time",
    "UTC": "U T C",
}
_DIRECTIONS = {
    "NNE": "north-northeast",
    "ENE": "east-northeast",
    "ESE": "east-southeast",
    "SSE": "south-southeast",
    "SSW": "south-southwest",
    "WSW": "west-southwest",
    "WNW": "west-northwest",
    "NNW": "north-northwest",
    "NE": "northeast",
    "SE": "southeast",
    "SW": "southwest",
    "NW": "northwest",
    "N": "north",
    "S": "south",
    "E": "east",
    "W": "west",
}
_DIRECTION_PATTERN = re.compile(
    r"\b(from the|out of the|toward the|towards the|to the|the|from|toward|towards)\s+"
    r"(" + "|".join(sorted(_DIRECTIONS, key=len, reverse=True)) + r")\b"
)
_HEADER = re.compile(r"^[A-Z]{4}\d{2}\s+[A-Z]{4}\s+\d{6}.*$|^(AFD|HWO)[A-Z]{3}$")


def clean_product_text(text: str) -> str:
    """Make a forecaster's product readable aloud.

    Removes the transmission header, the ``&&`` and ``$$`` section marks and the
    hard line breaks inside paragraphs, turns ``.KEY MESSAGES...`` headings into
    sentences of their own, and expands the shorthand that a speech engine
    would spell out letter by letter. Numbers and wording are untouched."""
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    body: list[str] = []
    for line in lines:
        stripped = line.strip()
        if _HEADER.match(stripped) or stripped in ("&&", "$$", "$"):
            body.append("")
            continue
        heading = re.match(r"^\.([A-Z0-9 /,&'-]+?)\.\.\.(.*)$", stripped)
        if heading:
            body.append("")
            title = heading.group(1).strip().capitalize()
            body.append(f"{title}.")
            rest = heading.group(2).strip()
            if rest:
                body.append(rest)
            continue
        body.append(stripped)
    paragraphs = [" ".join(p.split()) for p in "\n".join(body).split("\n\n")]
    cleaned = "\n\n".join(p for p in paragraphs if p)
    cleaned = re.sub(r"(?<=\d)\"", " inches", cleaned)
    cleaned = _DIRECTION_PATTERN.sub(lambda m: f"{m.group(1)} {_DIRECTIONS[m.group(2)]}", cleaned)
    for short, full in _ABBREVIATIONS.items():
        cleaned = re.sub(rf"\b{re.escape(short)}\b", full, cleaned)
    cleaned = re.sub(r"\.{3,}", ". ", cleaned)
    return re.sub(r"[ \t]{2,}", " ", cleaned).strip()


def product_text(product: TextProduct) -> str:
    """The cleaned product with its own title and issue time on top, or a plain
    sentence when the office has published none."""
    name = PRODUCT_NAMES.get(product.code, "Forecast text")
    if not product.text.strip():
        return f"The {name} is not available from the National Weather Service just now."
    from quill.core.weather import render

    when = (
        f" Issued {render.friendly_datetime(product.issued, product.time_zone)}."
        if product.issued
        else ""
    )
    return f"{name} from the National Weather Service office {product.office}.{when}\n\n" + (
        clean_product_text(product.text)
    )
