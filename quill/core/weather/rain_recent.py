"""Recent precipitation estimates from NOAA MRMS radar and multi-sensor QPE."""

from __future__ import annotations

import math
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from quill.core.weather._http import HTTP_ERRORS, http_json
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
    return value if math.isfinite(value) and 0 <= value <= 150 else None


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
    actual_end = _feature_end(feature)
    assets = feature.get("assets")
    if actual_end is None or not isinstance(assets, dict):
        return None, "NOAA MRMS 24-hour Pass 2 item metadata was incomplete."
    cog = assets.get("cog")
    if not isinstance(cog, dict) or not isinstance(cog.get("href"), str):
        return None, "NOAA MRMS 24-hour Pass 2 had no point-readable COG."
    item_id = str(feature.get("id") or "")
    url = (_TILER_BASE + f"/{location.longitude:.6f},{location.latitude:.6f}? ").replace("? ", "?")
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
    try:
        raw_mm = float(values[0])
    except (TypeError, ValueError, OverflowError):
        return None, "NOAA MRMS 24-hour Pass 2 returned an unreadable point value."
    if not math.isfinite(raw_mm) or raw_mm < 0 or raw_mm == -1:
        return None, "NOAA MRMS 24-hour Pass 2 reported missing or no-coverage data."
    if raw_mm > 1500:
        return None, "NOAA MRMS 24-hour Pass 2 returned an implausible point value."
    return MultiSensorEstimate(item_id, actual_end, raw_mm), ""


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
    try:
        raw_mm = float(values[0])
    except (TypeError, ValueError, OverflowError):
        return None, "NOAA MRMS 24-hour Pass 2 returned an unreadable point value."
    if not math.isfinite(raw_mm) or raw_mm < 0 or raw_mm == -1:
        return None, "NOAA MRMS 24-hour Pass 2 reported missing or no-coverage data."
    if raw_mm > 1500:
        return None, "NOAA MRMS 24-hour Pass 2 returned an implausible point value."
    return MultiSensorEstimate(item_id, actual_end, raw_mm), ""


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
    return f"{hour}:{local.minute:02d} {suffix}{spoken_zone}"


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


def describe_rain(
    location: str,
    rows: dict[int, tuple[Raster, float | None]],
    *,
    inches: bool,
    time_zone: str = "",
    pass2: MultiSensorEstimate | None = None,
    requested_end: datetime | None = None,
) -> str:
    lines = [f"{location}."]
    if pass2 is not None:
        amount = pass2.inches if inches else pass2.raw_mm
        formatted = format_rain_amount(amount, inches=inches)
        if not requested_end or pass2.ending == requested_end:
            lines.append(
                f"About {formatted} in the 24 hours ending "
                f"{local_end_phrase(pass2.ending, time_zone)}."
            )
            lines.append(
                f"NOAA MRMS gauge-informed Pass 2 estimate, ending "
                f"{local_end_phrase(pass2.ending, time_zone)}."
            )
        else:
            lines.append(
                f"Nearby 24-hour NOAA MRMS gauge-informed Pass 2 estimate: "
                f"{formatted}, ending {local_end_phrase(pass2.ending, time_zone)} "
                f"not the requested ending."
            )
    else:
        lines.append("Previous 24 hours: gauge-informed estimate unavailable.")
    radar_24 = rows.get(24)
    if pass2 is not None and radar_24 is not None:
        radar_raster, radar_raw = radar_24
        if radar_raw is not None:
            same_ending = pass2.ending == radar_raster.ending
            if not same_ending:
                lines.append(
                    "The gauge-informed and radar-only 24-hour estimates use "
                    "different ending times, so they are not a direct comparison."
                )
            elif abs(pass2.inches - radar_raw) >= 0.50:
                lines.append(
                    "The gauge-informed and radar-only estimates differ materially "
                    "for the same 24-hour window; both values are shown in details."
                )
    for hours in (1, 24):
        label = "Previous hour" if hours == 1 else "Previous 24 hours"
        row = rows.get(hours)
        if row is None or row[1] is None:
            lines.append(f"{label}: radar estimate unavailable.")
            continue
        raster, value = row
        if value is None:
            continue
        amount = value if inches else value * 25.4
        formatted = format_rain_amount(amount, inches=inches)
        ending = (
            local_end_phrase(raster.ending, time_zone)
            if hours == 1
            else f"{raster.ending:%Y-%m-%d %H:%M} UTC"
        )
        if hours == 24:
            ending = f"{raster.ending:%Y-%m-%d %H:%M} UTC"
        lines.append(f"{label}: {formatted}, ending {ending}.")
    lines.append("Source: NOAA MRMS radar-estimated precipitation, not a rain gauge or forecast.")
    return "\n".join(lines)


def recent_rain_report(
    location: WeatherLocation,
    *,
    safe_mode: bool,
    inches: bool = True,
    time_zone: str = "",
    end_utc: datetime | None = None,
) -> str:
    if safe_mode:
        return "Recent rain is unavailable in Safe Mode. No request was sent."
    if not (24 <= location.latitude <= 50 and -125 <= location.longitude <= -66):
        return (
            "Recent rain is not available for this location. This preview covers the contiguous US."
        )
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
        data = None
    records = rasters_for_point(data, datetime.now(UTC))
    rows: dict[int, tuple[Raster, float | None]] = {}
    if records:
        with ThreadPoolExecutor(max_workers=2) as pool:
            for raster, value in zip(
                records.values(),
                pool.map(lambda row: _read_pixel(location, row), records.values()),
                strict=True,
            ):
                rows[raster.hours] = (raster, value)
    now = datetime.now(UTC)
    if end_utc is not None:
        requested = end_utc.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
        pass2, _pass2_status = _sample_multi_sensor(location, requested)
        requested_end = requested
    else:
        pass2, _pass2_status = _latest_multi_sensor(location, now)
        requested_end = None
    return describe_rain(
        location.label,
        rows,
        inches=inches,
        time_zone=time_zone,
        pass2=pass2,
        requested_end=requested_end,
    )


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
