"""On-demand model precipitation report; no radar or alert inference."""

from __future__ import annotations

import math
import time
import urllib.parse
from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from quill.core.weather._http import HTTP_ERRORS
from quill.core.weather.models import WeatherLocation
from quill.core.weather.open_meteo import format_time
from quill.core.weather.open_meteo_limits import get_json

_STEP = 900
_SOURCE = "Source: Open-Meteo model forecast, not live radar."


@dataclass(frozen=True, slots=True)
class PrecipitationWindow:
    """One hour of complete 15-minute model periods."""

    start: int
    amounts_mm: tuple[float, float, float, float]
    partial_mm: float | None = None


def _amount(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) and number >= 0 else None


def normalize_shared_grid(data: dict[str, object]) -> dict[str, object] | None:
    """Reuse the regular report's local-time data, without converting nulls to dry."""
    block, units = data.get("minutely_15"), data.get("minutely_15_units")
    if not isinstance(block, dict) or not isinstance(units, dict):
        return None
    times, values = block.get("time"), block.get("precipitation")
    unit, zone = units.get("precipitation"), data.get("timezone")
    if unit not in ("mm", "inch") or not isinstance(zone, str):
        return None
    if not isinstance(times, list) or not isinstance(values, list) or len(times) != len(values):
        return None
    try:
        tz = ZoneInfo(zone)
        stamps = []
        amounts = []
        for stamp, raw in zip(times, values, strict=True):
            if not isinstance(stamp, str):
                continue
            local = datetime.fromisoformat(stamp)
            if local.tzinfo is not None:
                return None
            first = local.replace(tzinfo=tz, fold=0)
            # Repeated or nonexistent local times are ambiguous. Do not invent an ETA.
            if first.utcoffset() != local.replace(tzinfo=tz, fold=1).utcoffset():
                continue
            stamps.append(int(first.timestamp()))
            amount = _amount(raw)
            amounts.append(amount * (25.4 if unit == "inch" else 1) if amount is not None else None)
    except (ValueError, OverflowError, ZoneInfoNotFoundError):
        return None
    return {
        "minutely_15": {"time": stamps, "precipitation": amounts},
        "minutely_15_units": {"precipitation": "mm"},
    }


def forecast_window(data: object, now: int) -> PrecipitationWindow | None:
    """Use four contiguous periods ahead; each time marks the end of its period.

    The first partial period is deliberately not prorated or counted as dry.
    """
    if not isinstance(data, dict):
        return None
    block, units = data.get("minutely_15"), data.get("minutely_15_units")
    if not isinstance(block, dict) or not isinstance(units, dict):
        return None
    if units.get("precipitation") != "mm":
        return None
    timestamps, amounts = block.get("time"), block.get("precipitation")
    if not isinstance(timestamps, list) or not isinstance(amounts, list):
        return None
    if len(timestamps) != len(amounts) or len(timestamps) > 32:
        return None
    start = ((now + _STEP - 1) // _STEP) * _STEP
    ends = {start + _STEP * i for i in range(1, 5)}
    bins: dict[int, float] = {}
    partial_mm: float | None = None
    for stamp, raw in zip(timestamps, amounts, strict=True):
        if type(stamp) is not int:
            continue
        if start > now and stamp == start:
            partial_mm = _amount(raw)
        if stamp not in ends:
            continue
        amount = _amount(raw)
        if stamp in bins or amount is None:
            return None
        bins[stamp] = amount
    if len(bins) != 4:
        return None
    return PrecipitationWindow(
        start,
        (
            bins[start + _STEP],
            bins[start + 2 * _STEP],
            bins[start + 3 * _STEP],
            bins[start + 4 * _STEP],
        ),
        partial_mm,
    )


def _utc(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, UTC).strftime("%Y-%m-%d %H:%M UTC")


def _zone(time_zone: str) -> ZoneInfo | None:
    if not time_zone:
        return None
    try:
        return ZoneInfo(time_zone)
    except (ValueError, ZoneInfoNotFoundError):
        return None


def _clock(timestamp: int, zone: ZoneInfo | None) -> str:
    """'10:15 AM' in the place's own time, through Weather's one clock formatter.

    Without a known zone the time is UTC and says so, rather than passing off
    UTC as the place's local time.
    """
    moment = datetime.fromtimestamp(timestamp, zone or UTC)
    clock = format_time(moment.strftime("%Y-%m-%dT%H:%M"))
    return clock if zone is not None else f"{clock} UTC"


def _display_amount(mm: float, inches: bool) -> str:
    value, unit = (mm / 25.4, "inches") if inches else (mm, "millimeters")
    digits = 2 if inches else 1
    label = f"{value:.{digits}f}"
    if value > 0 and float(label) == 0:
        return f"less than {10 ** (-digits):.{digits}f} {unit}"
    return f"{label} {unit}"


def describe_precipitation(
    window: PrecipitationWindow | None,
    location: str,
    checked: int,
    *,
    inches: bool = True,
    fetched: int | None = None,
    time_zone: str = "",
) -> str:
    """Speak timing windows rather than precise start or stop claims.

    The model's 15-minute periods end on the quarter hour, so a check at 10:07
    skips the 10:00 to 10:15 period already under way and covers 10:15 to
    11:15. Weather 3.2.2 called that "the first partial forecast period", which
    a tester could not decode; every boundary is now a clock time in the
    place's own time zone (*time_zone*, an IANA name), with the minutes from
    now beside it.
    """
    lines = [f"Next-hour precipitation for {location}."]
    if window is None:
        lines.append("The short-range precipitation forecast is unavailable.")
    else:
        zone = _zone(time_zone)

        def at(index: int) -> str:
            return _clock(window.start + index * _STEP, zone)

        delay = max(0, (window.start - checked + 59) // 60)
        wet = [index for index, amount in enumerate(window.amounts_mm) if amount > 0]
        if delay:
            lines.append(
                f"This forecast covers {at(0)} to {at(4)}, in four 15-minute periods. "
                f"The 15 minutes under way now, until {at(0)}, are not counted in the total."
            )
            if window.partial_mm is not None and window.partial_mm > 0:
                lines.append(
                    f"Precipitation is forecast for the 15 minutes under way now, until "
                    f"{at(0)}, but the model can't say how much will fall between now "
                    f"and {at(0)}."
                )
        else:
            lines.append(
                f"This forecast covers the next 60 minutes, {at(0)} to {at(4)}, "
                "in four 15-minute periods."
            )
        if not wet:
            lines.append("No precipitation forecast in that window.")
        else:
            first, last = wet[0], wet[-1]
            low, high = delay + first * 15, delay + (first + 1) * 15
            lines.append(
                f"Precipitation is first forecast between {at(first)} and {at(first + 1)} "
                f"({low} to {high} minutes from now)."
            )
            if last == 3:
                lines.append(
                    f"Precipitation is still forecast in the last period, {at(3)} to {at(4)}, "
                    f"so it may go on after {at(4)}."
                )
            else:
                lines.append(
                    f"The last wet period ends at {at(last + 1)}, "
                    f"in about {delay + (last + 1) * 15} minutes."
                )
            if len(wet) != last - first + 1:
                lines.append("The forecast includes breaks in precipitation.")
            peak_mmh = max(window.amounts_mm) * 4
            lines.append(
                f"Peak 15-minute average rate: {_display_amount(peak_mmh, inches)} per hour."
            )
        total = _display_amount(sum(window.amounts_mm), inches)
        lines.append(f"Estimated total: {total} (liquid equivalent).")
    stamp = checked if fetched is None else fetched
    lines.extend((_SOURCE, f"Forecast fetched {_utc(stamp)}. Model run time not provided."))
    return "\n".join(lines)


def next_hour_report(
    location: WeatherLocation, *, safe_mode: bool, inches: bool = True, time_zone: str = ""
) -> str:
    """For an explicit user request; invoke off the UI thread.

    Clock times are in *time_zone* when the caller knows it, else in the zone
    Open-Meteo reports for the point (``timezone=auto``). Unix timestamps stay
    UTC either way, so the window arithmetic does not change.
    """
    if safe_mode:
        return "Next-hour precipitation is unavailable in Safe Mode. No request was sent."
    params = urllib.parse.urlencode({
        "latitude": location.latitude,
        "longitude": location.longitude,
        "minutely_15": "precipitation",
        "forecast_minutely_15": 7,
        "precipitation_unit": "mm",
        "timeformat": "unixtime",
        "timezone": "auto",
    })
    try:
        data = get_json(f"https://api.open-meteo.com/v1/forecast?{params}")
    except HTTP_ERRORS:
        data = None
    checked = int(time.time())
    zone = time_zone
    if not zone and isinstance(data, dict) and isinstance(data.get("timezone"), str):
        zone = data["timezone"]
    return describe_precipitation(
        forecast_window(data, checked), location.label, checked, inches=inches, time_zone=zone
    )
