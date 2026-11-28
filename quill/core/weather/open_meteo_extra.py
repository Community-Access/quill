"""Two more things Open-Meteo knows, in words: how strong the sun is today, and
whether today is warmer or colder than usual.

**UV.** The air-quality service publishes ``uv_index`` (with the clouds the
forecast expects) and ``uv_index_clear_sky`` for every hour. Today's strongest
hour and the stretch of the day when the sun is strong enough to matter (UV 3
and above, the level at which the World Health Organization advises
protection) become one sentence: ``UV 8, very high, from 11 AM to 3 PM.``

**Warmer or colder than usual.** The archive service holds a long record of daily
highs and lows for any point. The usual high and low for each day of the year
is worked out **once per place** from the last fifteen years (a week either
side of the day, so one odd year does not decide it) and kept, so every later
visit is a lookup and no request. Today's forecast high is then compared with
it, and only a difference worth mentioning is said.

Every request goes through ``open_meteo_limits.get_json`` (the daily budget and
the back-off on 429). The one large request is weighted the way Open-Meteo
counts it, so the budget stays honest. wx-free, strict-typed.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from quill.core.weather import open_meteo_limits
from quill.core.weather.source_cache import SourceCache

GetJson = Callable[..., Any]

UV_SECONDS = 30 * 60
#: Normals are for a place; they change a little a year, so a year is plenty.
NORMALS_SECONDS = 365 * 24 * 3600
NORMALS_YEARS = 15
WINDOW_DAYS = 7
#: Only a difference of at least this many degrees Celsius is worth saying.
NOTABLE_DIFFERENCE_C = 3.0
#: UV from which protection is advised.
PROTECTION_UV = 3.0


# -- UV ----------------------------------------------------------------------------


@dataclass(slots=True)
class UvToday:
    peak: float = 0.0
    peak_clear_sky: float = 0.0
    #: Local hours (0-23) when UV is at or above the protection level.
    strong_hours: list[int] = field(default_factory=list)


def uv_url(lat: float, lon: float) -> str:
    return (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={lat:.4f}&longitude={lon:.4f}"
        "&hourly=uv_index,uv_index_clear_sky&forecast_days=1&timezone=auto"
    )


def uv_from_json(data: object) -> UvToday | None:
    """Pure: one day's hourly UV. None when the reply has no UV (not "zero")."""
    hourly = data.get("hourly") if isinstance(data, dict) else None
    if not isinstance(hourly, dict):
        return None
    times, values = hourly.get("time"), hourly.get("uv_index")
    clear = hourly.get("uv_index_clear_sky")
    if not isinstance(times, list) or not isinstance(values, list):
        return None
    readings = [
        (str(t), v) for t, v in zip(times, values, strict=False) if isinstance(v, int | float)
    ]
    if not readings:
        return None
    uv = UvToday(peak=max(v for _t, v in readings))
    if isinstance(clear, list):
        clears = [v for v in clear if isinstance(v, int | float)]
        uv.peak_clear_sky = max(clears) if clears else uv.peak
    else:
        uv.peak_clear_sky = uv.peak
    for stamp, value in readings:
        if value >= PROTECTION_UV and "T" in stamp:
            try:
                uv.strong_hours.append(int(stamp.split("T", 1)[1][:2]))
            except ValueError:
                continue
    return uv


def uv_category(index: float) -> str:
    """The World Health Organization's bands."""
    rounded = int(round(index))
    if rounded <= 2:
        return "low"
    if rounded <= 5:
        return "moderate"
    if rounded <= 7:
        return "high"
    if rounded <= 10:
        return "very high"
    return "extreme"


def _clock(hour: int) -> str:
    suffix = "AM" if hour < 12 else "PM"
    return f"{hour % 12 or 12} {suffix}"


def uv_sentence(uv: UvToday) -> str:
    peak = int(round(uv.peak))
    words = f"UV {peak}, {uv_category(uv.peak)}"
    if uv.strong_hours:
        start, end = min(uv.strong_hours), max(uv.strong_hours) + 1
        words += f", from {_clock(start)} to {_clock(end % 24)}"
    else:
        words += ", so no sun protection is needed today"
    sentence = words + "."
    if int(round(uv.peak_clear_sky)) - peak >= 2:
        sentence += f" Under a clear sky it would reach {int(round(uv.peak_clear_sky))}."
    return sentence


def fetch_uv(
    lat: float, lon: float, *, cache: SourceCache, get: GetJson = open_meteo_limits.get_json
) -> UvToday | None:
    key = f"om:uv:{lat:.2f},{lon:.2f}"
    stored = cache.get(key, UV_SECONDS)
    data = stored if stored is not None else get(uv_url(lat, lon))
    if stored is None:
        cache.put(key, data)
    return uv_from_json(data)


# -- warmer or colder than usual ---------------------------------------------------


@dataclass(slots=True)
class Normals:
    """The usual high and low for each day of the year (index 0 is January 1),
    in degrees Celsius. Day 366 only exists in leap years but the table always
    has it, so a date never falls off the end."""

    highs: list[float] = field(default_factory=list)
    lows: list[float] = field(default_factory=list)

    def for_day(self, day: date) -> tuple[float, float] | None:
        index = _index(day)
        if index < 0 or index >= len(self.lows) or index >= len(self.highs):
            return None
        return self.highs[index], self.lows[index]


def archive_url(lat: float, lon: float, today: date) -> str:
    end = today - timedelta(days=7)  # the archive trails real time by a few days
    start = date(end.year - NORMALS_YEARS, end.month, max(1, min(end.day, 28)))
    return (
        "https://archive-api.open-meteo.com/v1/archive"
        f"?latitude={lat:.4f}&longitude={lon:.4f}"
        f"&start_date={start.isoformat()}&end_date={end.isoformat()}"
        "&daily=temperature_2m_max,temperature_2m_min&timezone=auto"
    )


def normals_from_json(data: object) -> Normals | None:
    """Pure: average the record by day of year, a week either side, in Celsius."""
    daily = data.get("daily") if isinstance(data, dict) else None
    if not isinstance(daily, dict):
        return None
    days, maxima, minima = (
        daily.get("time"),
        daily.get("temperature_2m_max"),
        daily.get("temperature_2m_min"),
    )
    if not (isinstance(days, list) and isinstance(maxima, list) and isinstance(minima, list)):
        return None
    sums_hi = [0.0] * 366
    sums_lo = [0.0] * 366
    count_hi = [0] * 366
    count_lo = [0] * 366
    for stamp, hi, lo in zip(days, maxima, minima, strict=False):
        try:
            d = date.fromisoformat(str(stamp))
        except ValueError:
            continue
        # Count leap and common years onto the same calendar position.
        index = _index(d)
        if isinstance(hi, int | float):
            sums_hi[index] += hi
            count_hi[index] += 1
        if isinstance(lo, int | float):
            sums_lo[index] += lo
            count_lo[index] += 1
    highs, lows = _smooth(sums_hi, count_hi), _smooth(sums_lo, count_lo)
    if highs is None or lows is None:
        return None
    return Normals(highs=highs, lows=lows)


def _index(d: date) -> int:
    """A day's place in the 366-entry table: leap and common years share one
    calendar, so March 1 is always the same entry."""
    return (d.timetuple().tm_yday - 1) + (1 if d.month > 2 and not _leap(d.year) else 0)


def _leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _smooth(sums: list[float], counts: list[int]) -> list[float] | None:
    out: list[float] = []
    for index in range(366):
        total = 0.0
        n = 0
        for offset in range(-WINDOW_DAYS, WINDOW_DAYS + 1):
            j = (index + offset) % 366
            total += sums[j]
            n += counts[j]
        if n == 0:
            return None
        out.append(round(total / n, 1))
    return out


def normals_weight() -> int:
    """How many calls Open-Meteo counts the long request as: its rule is about
    one call per fourteen days of one variable group of ten, so fifteen years of
    two variables is a good many."""
    return max(1, math.ceil(NORMALS_YEARS * 365 * 2 / 140))


def fetch_normals(
    lat: float,
    lon: float,
    today: date,
    *,
    cache: SourceCache,
    get: GetJson = open_meteo_limits.get_json,
) -> Normals | None:
    """The place's usual temperatures: from the cache, or worked out once."""
    key = f"om:normals:{lat:.2f},{lon:.2f}"
    stored = cache.get(key, NORMALS_SECONDS)
    if isinstance(stored, dict) and stored.get("highs") and stored.get("lows"):
        return Normals(highs=list(stored["highs"]), lows=list(stored["lows"]))
    data = get(archive_url(lat, lon, today), weight=normals_weight())
    normals = normals_from_json(data)
    if normals is not None:
        cache.put(key, {"highs": normals.highs, "lows": normals.lows})
    return normals


def compare_sentence(
    forecast_high_c: float | None, normals: Normals | None, today: date, *, fahrenheit: bool
) -> str:
    """'Today's high of 63 is 9 degrees warmer than usual.' or '' when there is
    nothing worth saying (or nothing to compare)."""
    if forecast_high_c is None or normals is None:
        return ""
    usual = normals.for_day(today)
    if usual is None:
        return ""
    difference = forecast_high_c - usual[0]
    if abs(difference) < NOTABLE_DIFFERENCE_C:
        return ""
    scaled = abs(difference) * (9 / 5 if fahrenheit else 1)
    degrees = int(round(scaled))
    word = "warmer" if difference > 0 else "colder"
    return f"Today is about {degrees} degrees {word} than usual for this date."


def usual_sentence(normals: Normals, today: date, *, fahrenheit: bool) -> str:
    usual = normals.for_day(today)
    if usual is None:
        return ""

    def show(c: float) -> int:
        return int(round(c * 9 / 5 + 32 if fahrenheit else c))

    return (
        f"The usual high for this date is {show(usual[0])} and the usual low is {show(usual[1])}."
    )
