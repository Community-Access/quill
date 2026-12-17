"""Point estimates of recent precipitation from NOAA's radar-only MRMS QPE."""

from __future__ import annotations

import math
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from quill.core.weather._http import HTTP_ERRORS, http_json
from quill.core.weather.models import WeatherLocation

_BASE = "https://mapservices.weather.noaa.gov/raster/rest/services/obs/mrms_qpe/ImageServer/"
_NAMES = {"conus_QPE_01H": 1, "conus_QPE_24H": 24}
_MAX_AGE = timedelta(minutes=85)


@dataclass(frozen=True, slots=True)
class Raster:
    hours: int
    object_id: int
    ending: datetime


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


def describe_rain(
    location: str, rows: dict[int, tuple[Raster, float | None]], *, inches: bool
) -> str:
    lines = [f"Recent rain for {location}."]
    for hours in (1, 24):
        label = "Previous hour" if hours == 1 else "Previous 24 hours"
        row = rows.get(hours)
        if row is None or row[1] is None:
            lines.append(f"{label}: radar estimate unavailable.")
            continue
        raster, value = row
        if value is None:
            continue
        units = "inches" if inches else "millimeters"
        amount = value if inches else value * 25.4
        formatted = f"{amount:.2f}" if inches else f"{amount:.1f}"
        if amount > 0 and float(formatted) == 0:
            formatted = "less than 0.01" if inches else "less than 0.1"
        lines.append(f"{label}: {formatted} {units}, ending {raster.ending:%Y-%m-%d %H:%M} UTC.")
    lines.append("Source: NOAA MRMS radar-estimated precipitation, not a rain gauge or forecast.")
    return "\n".join(lines)


def recent_rain_report(location: WeatherLocation, *, safe_mode: bool, inches: bool = True) -> str:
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
    return describe_rain(location.label, rows, inches=inches)
