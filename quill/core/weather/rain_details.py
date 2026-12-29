"""Detailed NOAA liquid-equivalent precipitation estimate evidence for Recent Rain."""

from __future__ import annotations

import re
from datetime import datetime

from quill.core.weather.models import WeatherLocation
from quill.core.weather.rain_recent import (
    RainEvidence,
    format_rain_amount,
    gather_evidence,
    local_end_phrase,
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
    evidence: RainEvidence | None = None,
) -> str:
    if safe_mode:
        return "Recent rain details are unavailable in Safe Mode. No request was sent."
    if not (24 <= location.latitude <= 50 and -125 <= location.longitude <= -66):
        return "Recent rain details are not available outside the contiguous United States."

    found = evidence if evidence is not None else gather_evidence(location, end_utc=end_utc)
    requested = found.requested_end
    pass2, pass2_status, radar = found.pass2, found.pass2_status, found.rows

    lines = [
        f"Resolved place: {location.label}",
        f"Coordinate basis: {_zip_coordinate_basis(location)}",
        f"Sampled coordinates: {location.latitude:.6f}, {location.longitude:.6f}",
        "NOAA QPE is liquid-equivalent precipitation. These rasters do not supply precipitation "
        "type or snowfall depth; a covered zero is not missing data.",
    ]
    if pass2 is not None:
        raw = pass2.raw_mm
        raw_text = f"{raw:.6f} millimeters"
        displayed = pass2.inches if inches else raw
        displayed_text = format_rain_amount(displayed, inches=inches)
        lines.extend([
            "Source: NOAA MRMS Multi-Sensor QPE 24-Hour Pass 2",
            "Product: Gauge-informed 24-hour liquid-equivalent precipitation accumulation",
            f"Raster ID: {pass2.item_id}",
            "Accumulation window: 24 hours",
            f"Gauge-informed local valid time: {local_end_phrase(pass2.ending, time_zone)}",
            f"Gauge-informed UTC valid time: {pass2.ending:%Y-%m-%d %H:%M} UTC",
            f"Gauge-informed raw value: {raw_text}",
            f"Gauge-informed displayed value: {displayed_text}",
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
            "Product: Gauge-informed 24-hour liquid-equivalent precipitation accumulation",
            "Raster ID: unavailable",
            "Accumulation window: requested 24-hour window",
            "Gauge-informed local valid time: unavailable",
            "Gauge-informed UTC valid time: unavailable",
            "Gauge-informed raw value: unavailable",
            "Gauge-informed displayed value: unavailable",
            pass2_status,
        ])
    for hours in (1, 24):
        row = radar.get(hours)
        if row is None or row[1] is None:
            reason = f" ({found.radar_status})" if found.radar_status else ""
            lines.append(f"Radar-only {hours}-hour estimate: unavailable{reason}")
            continue
        raster, radar_raw = row
        if radar_raw is None:
            continue
        displayed = radar_raw / 25.4 if inches else radar_raw
        lines.append(
            f"Radar-only {hours}-hour estimate: source NOAA MRMS conus_QPE_{hours:02d}H "
            f"(raster ID {raster.object_id}); "
            f"raw and source unit: {radar_raw:.6f} millimeters; "
            f"displayed: {format_rain_amount(displayed, inches=inches)}; "
            f"UTC valid time: {raster.ending:%Y-%m-%d %H:%M} UTC; "
            f"local valid time: {local_end_phrase(raster.ending, time_zone)}."
        )
    return "\n".join(lines)
