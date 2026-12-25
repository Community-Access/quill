"""Detailed NOAA rain-estimate evidence for Recent Rain."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from quill.core.weather._http import HTTP_ERRORS, http_json
from quill.core.weather.models import WeatherLocation
from quill.core.weather.rain_recent import (
    Raster,
    _latest_multi_sensor,
    _read_pixel,
    _sample_multi_sensor,
    _url,
    format_rain_amount,
    local_end_phrase,
    rasters_for_point,
)


def _zip_coordinate_basis(location: WeatherLocation) -> str:
    if re.fullmatch(r"\d{5}", (location.query or "").strip()):
        return "ZIP-center approximation"
    if re.fullmatch(r"\d{5}", (location.display_name or "").strip()):
        return "ZIP-center approximation"
    return "Resolved place coordinate"


def recent_rain_details(
    location: WeatherLocation,
    *,
    safe_mode: bool,
    inches: bool = True,
    time_zone: str = "",
    end_utc: datetime | None = None,
) -> str:
    if safe_mode:
        return "Recent rain details are unavailable in Safe Mode. No request was sent."
    if not (24 <= location.latitude <= 50 and -125 <= location.longitude <= -66):
        return "Recent rain details are not available outside the contiguous United States."

    now = datetime.now(UTC)
    requested = (
        end_utc.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
        if end_utc is not None
        else None
    )
    pass2, pass2_status = (
        _sample_multi_sensor(location, requested)
        if requested is not None
        else _latest_multi_sensor(location, now)
    )

    data: object = None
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
    records = rasters_for_point(data, now)
    radar: dict[int, tuple[Raster, float | None]] = {}
    if records:
        with ThreadPoolExecutor(max_workers=2) as pool:
            for raster, value in zip(
                records.values(),
                pool.map(lambda row: _read_pixel(location, row), records.values()),
                strict=True,
            ):
                radar[raster.hours] = (raster, value)

    lines = [
        f"Resolved place: {location.label}",
        f"Coordinate basis: {_zip_coordinate_basis(location)}",
        f"Sampled coordinates: {location.latitude:.6f}, {location.longitude:.6f}",
    ]
    if pass2 is not None:
        raw = pass2.raw_mm
        raw_text = f"{raw:.6f} millimeters"
        displayed = pass2.inches if inches else raw
        displayed_text = format_rain_amount(displayed, inches=inches)
        lines.extend([
            "Source: NOAA MRMS Multi-Sensor QPE 24-Hour Pass 2",
            "Product: Gauge-informed 24-hour accumulation",
            f"Raster ID: {pass2.item_id}",
            "Accumulation window: 24 hours",
            f"Local valid time: {local_end_phrase(pass2.ending, time_zone)}",
            f"UTC valid time: {pass2.ending:%Y-%m-%d %H:%M} UTC",
            f"Raw value: {raw_text}",
            f"Displayed value: {displayed_text}",
            "Source units: millimeters; source latency: approximately 2 hours",
            "Coverage: CONUS; missing values: negative COG nodata values",
        ])
        if requested is not None and pass2.ending != requested:
            lines.append(
                f"Mismatched window: requested {requested:%Y-%m-%d %H:%M} UTC; "
                f"available item ends {pass2.ending:%Y-%m-%d %H:%M} UTC."
            )
    else:
        lines.extend([
            "Source: NOAA MRMS Multi-Sensor QPE 24-Hour Pass 2",
            "Product: Gauge-informed 24-hour accumulation",
            "Raster ID: unavailable",
            "Accumulation window: requested 24-hour window",
            "Local valid time: unavailable",
            "UTC valid time: unavailable",
            "Raw value: unavailable",
            "Displayed value: unavailable",
            pass2_status,
        ])
    for hours in (1, 24):
        row = radar.get(hours)
        if row is None or row[1] is None:
            lines.append(f"Radar-only {hours}-hour estimate: unavailable")
            continue
        raster, radar_raw = row
        if radar_raw is None:
            continue
        displayed = radar_raw if inches else radar_raw * 25.4
        lines.append(
            f"Radar-only {hours}-hour estimate: source NOAA MRMS conus_QPE_{hours:02d}H "
            f"(raster ID {raster.object_id}); "
            f"raw and source unit: {radar_raw:.6f} inches; "
            f"displayed: {format_rain_amount(displayed, inches=inches)}; "
            f"UTC valid time: {raster.ending:%Y-%m-%d %H:%M} UTC; "
            f"local valid time: {local_end_phrase(raster.ending, time_zone)}."
        )
    return "\n".join(lines)
