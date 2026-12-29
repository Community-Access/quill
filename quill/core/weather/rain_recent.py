"""Recent precipitation estimates from NOAA MRMS radar and multi-sensor QPE.

The three outcomes remain distinct: a measured estimate (liquid equivalent,
not a rain-only or snowfall-depth product), a valid zero, and unavailable.
A negative pixel (-3) or null means no coverage, never zero precipitation.
The accumulated QPE fields do not supply precipitation type.

Units: both the radar-only ImageServer mosaics and the Pass 2 COG hold
millimeters. The ImageServer's description says inches, but its pixels are the
raw MRMS millimeters -- checked live on 2026-12-26 in Seattle, where the radar
24-hour pixel was 6.8 beside a Pass 2 value of 6.6 mm and CoCoRaHS gauges of
0.11 to 0.14 inches. Read as inches, Weather had said 6.80 inches of rain.
"""

from __future__ import annotations

import math
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from quill.core.weather._http import HTTP_ERRORS, http_json
from quill.core.weather.attribution import source_label
from quill.core.weather.models import WeatherLocation

_BASE = "https://mapservices.weather.noaa.gov/raster/rest/services/obs/mrms_qpe/ImageServer/"
_NAMES = {"conus_QPE_01H": 1, "conus_QPE_24H": 24}
_MAX_AGE = timedelta(minutes=85)
_STAC_BASE = "https://planetarycomputer.microsoft.com/api/stac/v1"
_TILER_BASE = "https://planetarycomputer.microsoft.com/api/data/v1/item/point"
_PASS2_COLLECTION = "noaa-mrms-qpe-24h-pass2"


@dataclass(frozen=True, slots=True)
class Raster:
    hours: int
    object_id: int
    ending: datetime


@dataclass(frozen=True, slots=True)
class MultiSensorEstimate:
    """One NOAA/NODD MRMS 24-hour gauge-informed raster point."""

    item_id: str
    ending: datetime
    raw_mm: float

    @property
    def inches(self) -> float:
        return self.raw_mm / 25.4


def _url(action: str, parameters: dict[str, str]) -> str:
    return _BASE + action + "?" + urllib.parse.urlencode(parameters)


def rasters_for_point(data: object, now: datetime) -> dict[int, Raster]:
    """Pick exact named mosaics; reject ambiguous, stale or future periods."""
    if not isinstance(data, dict) or not isinstance(items := data.get("features"), list):
        return {}
    result: dict[int, Raster] = {}
    ambiguous: set[int] = set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(attrs := item.get("attributes"), dict):
            continue
        name, identifier, timestamp = (
            attrs.get("name"),
            attrs.get("objectid"),
            attrs.get("idp_validendtime"),
        )
        if (
            not isinstance(name, str)
            or name not in _NAMES
            or type(identifier) is not int
            or identifier <= 0
            or type(timestamp) is not int
        ):
            continue
        try:
            end = datetime.fromtimestamp(timestamp / 1000, UTC)
        except (OverflowError, OSError, ValueError):
            continue
        if not timedelta(0) <= now - end <= _MAX_AGE:
            continue
        hours = _NAMES[name]
        prior = result.get(hours)
        if prior is None or end > prior.ending:
            result[hours] = Raster(hours, identifier, end)
            ambiguous.discard(hours)
        elif end == prior.ending and identifier != prior.object_id:
            ambiguous.add(hours)
    return {hours: row for hours, row in result.items() if hours not in ambiguous}


def parse_pixel(data: object, raster: Raster) -> float | None:
    """Take only a raw, finite, nonnegative pixel from the requested raster."""
    if not isinstance(data, dict) or "error" in data:
        return None
    catalog = data.get("catalogItems")
    features = catalog.get("features") if isinstance(catalog, dict) else None
    if not isinstance(features, list) or len(features) != 1:
        return None
    row = features[0]
    attrs = row.get("attributes") if isinstance(row, dict) else None
    if not isinstance(attrs, dict) or attrs.get("objectid") != raster.object_id:
        return None
    timestamp = attrs.get("idp_validendtime")
    if timestamp != round(raster.ending.timestamp() * 1000):
        return None
    raw = data.get("value")
    if isinstance(raw, bool) or not isinstance(raw, (str, int, float)):
        return None
    try:
        value = float(raw)
    except (ValueError, OverflowError):
        return None
    return value if math.isfinite(value) and 0 <= value <= 1500 else None


def _read_pixel(location: WeatherLocation, raster: Raster) -> float | None:
    import json

    geometry = {"x": location.longitude, "y": location.latitude, "spatialReference": {"wkid": 4326}}
    lock = {"mosaicMethod": "esriMosaicLockRaster", "lockRasterIds": [raster.object_id]}
    try:
        data = http_json(
            _url(
                "identify",
                {
                    "f": "pjson",
                    "geometry": json.dumps(geometry, separators=(",", ":")),
                    "geometryType": "esriGeometryPoint",
                    "mosaicRule": json.dumps(lock, separators=(",", ":")),
                    "returnGeometry": "false",
                    "returnCatalogItems": "true",
                },
            )
        )
    except HTTP_ERRORS:
        return None
    return parse_pixel(data, raster)


def _stac_url(path: str, parameters: dict[str, str]) -> str:
    return _STAC_BASE + "/" + path + "?" + urllib.parse.urlencode(parameters)


def _stac_items(end: datetime) -> object:
    stamp = end.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    try:
        return http_json(
            _stac_url(
                "search",
                {
                    "collections": _PASS2_COLLECTION,
                    "datetime": stamp,
                    "limit": "100",
                },
            )
        )
    except HTTP_ERRORS:
        return None


def _stac_range(start: datetime, end: datetime) -> object:
    first = start.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    last = end.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    try:
        return http_json(
            _stac_url(
                "search",
                {
                    "collections": _PASS2_COLLECTION,
                    "datetime": f"{first}/{last}",
                    "limit": "100",
                },
            )
        )
    except HTTP_ERRORS:
        return None


def _conus_feature(data: object) -> dict[str, object] | None:
    if not isinstance(data, dict) or not isinstance(features := data.get("features"), list):
        return None
    conus: list[dict[str, object]] = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        properties = feature.get("properties")
        assets = feature.get("assets")
        if (
            isinstance(properties, dict)
            and properties.get("noaa_mrms_qpe:region") == "CONUS"
            and isinstance(assets, dict)
            and isinstance(assets.get("cog"), dict)
        ):
            conus.append(feature)
    return conus[0] if len(conus) == 1 else None


def _feature_end(feature: dict[str, object]) -> datetime | None:
    properties = feature.get("properties")
    if not isinstance(properties, dict):
        return None
    stamp = properties.get("datetime")
    if not isinstance(stamp, str):
        return None
    try:
        end = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    return end.astimezone(UTC) if end.tzinfo is not None else None


def _sample_multi_sensor(
    location: WeatherLocation, end: datetime
) -> tuple[MultiSensorEstimate | None, str]:
    data = _stac_items(end)
    feature = _conus_feature(data)
    if feature is None:
        return None, "No exact NOAA MRMS 24-hour Pass 2 item was available for this end time."
    return _sample_feature(location, feature)


def _latest_multi_sensor(
    location: WeatherLocation, now: datetime
) -> tuple[MultiSensorEstimate | None, str]:
    data = _stac_range(now - timedelta(hours=24), now)
    if not isinstance(data, dict) or not isinstance(features := data.get("features"), list):
        return None, "NOAA MRMS 24-hour Pass 2 data was unavailable."
    candidates: list[dict[str, object]] = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        properties = feature.get("properties")
        assets = feature.get("assets")
        if (
            isinstance(properties, dict)
            and properties.get("noaa_mrms_qpe:region") == "CONUS"
            and isinstance(assets, dict)
            and isinstance(assets.get("cog"), dict)
        ):
            candidates.append(feature)
    candidates.sort(key=lambda feature: _feature_end(feature) or datetime.min.replace(tzinfo=UTC))
    if not candidates:
        return None, "NOAA MRMS 24-hour Pass 2 data was unavailable for CONUS."
    feature = candidates[-1]
    end = _feature_end(feature)
    if end is None:
        return None, "NOAA MRMS 24-hour Pass 2 item metadata was incomplete."
    return _sample_feature(location, feature)


def _sample_feature(
    location: WeatherLocation, feature: dict[str, object]
) -> tuple[MultiSensorEstimate | None, str]:
    actual_end = _feature_end(feature)
    assets = feature.get("assets")
    if actual_end is None or not isinstance(assets, dict):
        return None, "NOAA MRMS 24-hour Pass 2 item metadata was incomplete."
    cog = assets.get("cog")
    if not isinstance(cog, dict) or not isinstance(cog.get("href"), str):
        return None, "NOAA MRMS 24-hour Pass 2 had no point-readable COG."
    item_id = str(feature.get("id") or "")
    url = f"{_TILER_BASE}/{location.longitude:.6f},{location.latitude:.6f}?"
    parameters = urllib.parse.urlencode({
        "collection": _PASS2_COLLECTION,
        "item": item_id,
        "assets": "cog",
    })
    try:
        point = http_json(url + parameters)
    except HTTP_ERRORS:
        return None, "NOAA MRMS 24-hour Pass 2 could not be sampled."
    if not isinstance(point, dict) or not isinstance(values := point.get("values"), list):
        return None, "NOAA MRMS 24-hour Pass 2 returned no point value."
    if len(values) != 1 or isinstance(values[0], bool):
        return None, "NOAA MRMS 24-hour Pass 2 returned an ambiguous point value."
    if values[0] is None:
        # A masked (nodata) pixel comes back as null: no coverage, not "no rain".
        return None, NO_COVERAGE_STATUS
    try:
        raw_mm = float(values[0])
    except (TypeError, ValueError, OverflowError):
        return None, "NOAA MRMS 24-hour Pass 2 returned an unreadable point value."
    if not math.isfinite(raw_mm) or raw_mm < 0:
        return None, NO_COVERAGE_STATUS
    if raw_mm > 1500:
        return None, "NOAA MRMS 24-hour Pass 2 returned an implausible point value."
    return MultiSensorEstimate(item_id, actual_end, raw_mm), ""


NO_COVERAGE_STATUS = "NOAA MRMS 24-hour Pass 2 reported missing or no-coverage data."
_UNREACHABLE = "NOAA's precipitation estimates could not be reached just now"
_NO_COVERAGE = "NOAA has no precipitation estimate for this exact location"


def plain_reason(pass2_status: str, radar_status: str) -> str:
    """Why nothing could be said, in words a listener can act on."""
    statuses = (pass2_status, radar_status)
    if any("could not be" in s or "data was unavailable" in s for s in statuses):
        return f"{_UNREACHABLE}. Try again with Refresh (F5)."
    if any("coverage" in s or "no radar value" in s for s in statuses):
        return f"{_NO_COVERAGE}."
    return "NOAA's precipitation estimates for this location could not be read."


def _local_zone_name(end: datetime, time_zone: str) -> str:
    if not time_zone:
        return ""
    try:
        zone = ZoneInfo(time_zone)
    except ZoneInfoNotFoundError:
        return ""
    abbreviations = {
        "EST": "Eastern time",
        "EDT": "Eastern time",
        "CST": "Central time",
        "CDT": "Central time",
        "MST": "Mountain time",
        "MDT": "Mountain time",
        "PST": "Pacific time",
        "PDT": "Pacific time",
        "AKST": "Alaska time",
        "AKDT": "Alaska time",
        "HST": "Hawaii time",
        "HDT": "Hawaii time",
    }
    tzname = end.astimezone(zone).tzname()
    return abbreviations.get(tzname, "") if tzname is not None else ""


def local_end_phrase(end: datetime, time_zone: str) -> str:
    if not time_zone:
        return f"{end:%Y-%m-%d %H:%M} UTC"
    try:
        local = end.astimezone(ZoneInfo(time_zone))
    except (ZoneInfoNotFoundError, ValueError):
        return f"{end:%Y-%m-%d %H:%M} UTC"
    suffix = "AM" if local.hour < 12 else "PM"
    hour = local.hour % 12 or 12
    zone_name = _local_zone_name(end, time_zone)
    spoken_zone = f" {zone_name}" if zone_name else f" {local.tzname() or time_zone}"
    return (
        f"{hour}:{local.minute:02d} {suffix}{spoken_zone} on {local:%B} {local.day}, {local.year}"
    )


def format_rain_amount(amount: float, *, inches: bool) -> str:
    """Screen-reader wording that distinguishes zero, trace and positive values."""
    if amount == 0:
        return "zero inches" if inches else "zero millimeters"
    if inches:
        if amount < 0.01:
            return "a trace, less than 0.01 inches"
        return f"{amount:.2f} inches"
    if amount < 0.1:
        return "a trace, less than 0.1 millimeters"
    return f"{amount:.1f} millimeters"


def precipitation_phrase(amount: float, *, inches: bool) -> str:
    """An estimated amount is liquid equivalent, never a precipitation-type claim."""
    if amount == 0:
        return "no measurable precipitation estimated"
    return f"{format_rain_amount(amount, inches=inches)} of liquid-equivalent precipitation"


#: Every estimate line starts with the product it came from, so a listener who
#: hears one line on its own still knows which of NOAA's two estimates it is.
GAUGE_PRODUCT = "Gauge-informed NOAA MRMS estimate"
RADAR_PRODUCT = "Radar-only NOAA MRMS estimate"


def _window_sentence(
    product: str, amount_mm: float, ending: datetime, time_zone: str, inches: bool
) -> str:
    """The headline: a positive estimate, trace, or covered zero, product first."""
    end = local_end_phrase(ending, time_zone)
    amount = amount_mm / 25.4 if inches else amount_mm
    if amount == 0:
        return f"{product}: no measurable precipitation in the 24 hours ending {end}."
    formatted = format_rain_amount(amount, inches=inches)
    if formatted.startswith("a trace"):
        return (
            f"{product}: only a trace of liquid-equivalent precipitation, "
            f"{formatted[len('a trace, ') :]}, in the 24 hours ending {end}."
        )
    return (
        f"{product}: about {formatted} of liquid-equivalent precipitation "
        f"in the 24 hours ending {end}."
    )


@dataclass(frozen=True, slots=True)
class RainEvidence:
    """Everything one Recent Rain fetch learned, for the summary and the details."""

    rows: dict[int, tuple[Raster, float | None]]
    pass2: MultiSensorEstimate | None
    pass2_status: str
    radar_status: str
    requested_end: datetime | None = None


def describe_rain(
    location: str,
    rows: dict[int, tuple[Raster, float | None]],
    *,
    inches: bool,
    time_zone: str = "",
    pass2: MultiSensorEstimate | None = None,
    requested_end: datetime | None = None,
    pass2_status: str = "",
    radar_status: str = "",
) -> str:
    """The spoken summary. Radar values are millimeters, like Pass 2's."""
    lines = [f"{location}."]
    radar_24 = rows.get(24)
    radar_24_mm = radar_24[1] if radar_24 is not None else None
    pass2_fits = pass2 is not None and (not requested_end or pass2.ending == requested_end)
    headline_from_radar = False
    if pass2 is not None and pass2_fits:
        lines.append(_window_sentence(GAUGE_PRODUCT, pass2.raw_mm, pass2.ending, time_zone, inches))
    elif pass2 is not None:
        amount = pass2.inches if inches else pass2.raw_mm
        lines.append(
            f"{GAUGE_PRODUCT}, nearest 24-hour window: "
            f"{precipitation_phrase(amount, inches=inches)}, ending "
            f"{local_end_phrase(pass2.ending, time_zone)}, not the requested ending."
        )
    elif radar_24 is not None and radar_24_mm is not None and requested_end is None:
        headline_from_radar = True
        ending = radar_24[0].ending
        lines.append(_window_sentence(RADAR_PRODUCT, radar_24_mm, ending, time_zone, inches))
    elif not any(value is not None for _raster, value in rows.values()):
        # Nothing at all: one line, not three that each say "unavailable".
        lines.append(f"Recent rain is unavailable. {plain_reason(pass2_status, radar_status)}")
        return "\n".join(lines)
    else:
        lines.append(f"{GAUGE_PRODUCT}, 24 hours: unavailable.")
    radar_shown = False
    for hours in (1, 24):
        if hours == 24 and headline_from_radar:
            radar_shown = True
            continue
        window = "hour" if hours == 1 else "24 hours"
        row = rows.get(hours)
        value = row[1] if row is not None else None
        if row is None or value is None:
            lines.append(f"{RADAR_PRODUCT}, {window}: unavailable.")
            continue
        raster = row[0]
        radar_shown = True
        amount = value / 25.4 if inches else value
        lines.append(
            f"{RADAR_PRODUCT}, {window} ending {local_end_phrase(raster.ending, time_zone)}: "
            f"{precipitation_phrase(amount, inches=inches)}."
        )
    if pass2 is not None and radar_24 is not None and radar_24_mm is not None:
        if pass2.ending != radar_24[0].ending:
            if pass2.raw_mm != radar_24_mm:
                lines.append("The radar and gauge-informed totals cover different hours.")
        elif abs(pass2.raw_mm - radar_24_mm) >= 12.7:
            lines.append(
                "The gauge-informed and radar-only estimates differ materially "
                "for the same 24-hour window; both values are shown in details."
            )
    used = []
    if pass2 is not None:
        used.append("NOAA's gauge-informed estimate")
    if radar_shown:
        used.append("NOAA radar estimates")
    if used:
        lines.append(
            "Precipitation type is not available from these estimates; snowfall depth is unknown."
        )
        lines.append(f"{source_label(used)}. Estimates, not forecasts.")
    return "\n".join(lines)


def _radar_rows(
    location: WeatherLocation, now: datetime
) -> tuple[dict[int, tuple[Raster, float | None]], str]:
    try:
        data = http_json(
            _url(
                "query",
                {
                    "where": "1=1",
                    "outFields": "objectid,name,gis_subset,idp_validendtime",
                    "returnGeometry": "false",
                    "f": "pjson",
                },
            )
        )
    except HTTP_ERRORS:
        return {}, "The NOAA MRMS radar service could not be reached."
    records = rasters_for_point(data, now)
    if not records:
        return {}, "NOAA MRMS radar had no current 1-hour or 24-hour mosaic."
    rows: dict[int, tuple[Raster, float | None]] = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for raster, value in zip(
            records.values(),
            pool.map(lambda row: _read_pixel(location, row), records.values()),
            strict=True,
        ):
            rows[raster.hours] = (raster, value)
    if all(value is None for _raster, value in rows.values()):
        return rows, "NOAA MRMS radar returned no radar value for this location."
    return rows, ""


def gather_evidence(location: WeatherLocation, *, end_utc: datetime | None = None) -> RainEvidence:
    """Fetch the radar mosaics and the Pass 2 estimate once (network)."""
    now = datetime.now(UTC)
    rows, radar_status = _radar_rows(location, now)
    if end_utc is not None:
        requested = end_utc.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
        pass2, pass2_status = _sample_multi_sensor(location, requested)
        return RainEvidence(rows, pass2, pass2_status, radar_status, requested)
    pass2, pass2_status = _latest_multi_sensor(location, now)
    return RainEvidence(rows, pass2, pass2_status, radar_status)


def _not_covered(location: WeatherLocation) -> bool:
    return not (24 <= location.latitude <= 50 and -125 <= location.longitude <= -66)


def recent_rain_report(
    location: WeatherLocation,
    *,
    safe_mode: bool,
    inches: bool = True,
    time_zone: str = "",
    end_utc: datetime | None = None,
    evidence: RainEvidence | None = None,
) -> str:
    if safe_mode:
        return "Recent rain is unavailable in Safe Mode. No request was sent."
    if _not_covered(location):
        return (
            "Recent rain is not available for this location. This preview covers the contiguous US."
        )
    found = evidence if evidence is not None else gather_evidence(location, end_utc=end_utc)
    return describe_rain(
        location.label,
        found.rows,
        inches=inches,
        time_zone=time_zone,
        pass2=found.pass2,
        requested_end=found.requested_end,
        pass2_status=found.pass2_status,
        radar_status=found.radar_status,
    )


def recent_rain(
    location: WeatherLocation, *, safe_mode: bool, inches: bool = True, time_zone: str = ""
) -> tuple[str, str]:
    """The summary and the details from one fetch (half the requests of two calls)."""
    from quill.core.weather.rain_details import recent_rain_details as build_details

    evidence = None if safe_mode or _not_covered(location) else gather_evidence(location)
    summary = recent_rain_report(
        location, safe_mode=safe_mode, inches=inches, time_zone=time_zone, evidence=evidence
    )
    details = build_details(
        location, safe_mode=safe_mode, inches=inches, time_zone=time_zone, evidence=evidence
    )
    return summary, details


def recent_rain_details(
    location: WeatherLocation,
    *,
    safe_mode: bool,
    inches: bool = True,
    time_zone: str = "",
    end_utc: datetime | None = None,
) -> str:
    from quill.core.weather.rain_details import recent_rain_details as build_details

    return build_details(
        location,
        safe_mode=safe_mode,
        inches=inches,
        time_zone=time_zone,
        end_utc=end_utc,
    )
