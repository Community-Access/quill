"""The keyless sources, put in front of a person in plain sentences.

Each function here asks one source, records how it went with ``data_feed_health``
(so a failure is spoken as a failure, with its reason, never as an empty
answer), and returns a :class:`Spoken`: the sentence, and whether it is a
problem. The Weather Center, Weather Now and the Weather menu commands all use
them, so the same words reach the person whichever way they ask.

A source that does not cover the place is not asked and says nothing: no error,
no "unavailable". ``report_lines`` is what Weather Now appends, and it holds only
what has something to say.

wx-free, strict-typed.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from quill.core.weather import (
    coverage,
    data_feed_health,
    nws_extra,
    open_meteo_extra,
    severe_outlook,
)
from quill.core.weather._http import HTTP_ERRORS
from quill.core.weather.attribution import NHC, OPEN_METEO, SPC
from quill.core.weather.models import WeatherLocation, WeatherReport
from quill.core.weather.nws import WeatherError
from quill.core.weather.settings import WeatherSettings
from quill.core.weather.source_cache import SourceCache, shared


@dataclass(slots=True)
class Spoken:
    text: str
    #: True when the text says a source could not be reached.
    failed: bool = False
    #: Who supplied the text (``attribution`` names); '' for a "not covered" note.
    source: str = ""


@dataclass(slots=True)
class Context:
    data_dir: Path | None = None
    cache: SourceCache | None = None
    health: data_feed_health.DataFeedHealth | None = None
    clock: Callable[[], float] = time.time
    #: Overrides for tests: feed name -> a ``get`` function.
    gets: dict[str, Any] | None = None

    def store(self) -> SourceCache:
        return self.cache if self.cache is not None else shared(self.data_dir)

    def get(self, name: str) -> dict[str, Any]:
        found = (self.gets or {}).get(name)
        return {"get": found} if found is not None else {}

    def save_health(self) -> None:
        if self.health is not None and self.data_dir is not None:
            data_feed_health.save(self.data_dir, self.health)


def _attempt(ctx: Context, feed: str, work: Callable[[], Any]) -> tuple[Any, str]:
    """Run one fetch, record it, and return (value, problem sentence)."""
    try:
        value = work()
    except (*HTTP_ERRORS, WeatherError) as error:
        if ctx.health is not None:
            ctx.health.record_failure(feed, error, ctx.clock())
        return None, data_feed_health.failure_sentence(feed, error)
    if ctx.health is not None:
        ctx.health.record_success(feed, ctx.clock())
    return value, ""


def _place(location: WeatherLocation) -> tuple[float, float]:
    return location.latitude, location.longitude


# -- the Weather menu's own commands ------------------------------------------------


def right_now(location: WeatherLocation, settings: WeatherSettings, ctx: Context) -> Spoken:
    """The latest station reading, with its age."""
    lat, lon = _place(location)
    if not coverage.severe_outlook_applies(lat, lon):
        return Spoken(
            "Station readings come from the National Weather Service, which covers the "
            "United States. Weather Now has the current conditions for this place."
        )
    reading, problem = _attempt(
        ctx,
        "nws_observation",
        lambda: nws_extra.latest_reading(lat, lon, cache=ctx.store(), **ctx.get("nws")),
    )
    if reading is None:
        return Spoken(problem, True)
    return Spoken(nws_extra.reading_sentence(reading, settings, now=datetime.now(UTC)))


def forecaster_text(location: WeatherLocation, code: str, ctx: Context) -> Spoken:
    """The Area Forecast Discussion (``AFD``) or Hazardous Weather Outlook (``HWO``)."""
    lat, lon = _place(location)
    if not coverage.severe_outlook_applies(lat, lon):
        return Spoken(
            "The forecasters' discussion comes from the National Weather Service, "
            "which covers the United States."
        )
    product, problem = _attempt(
        ctx,
        "nws_discussion",
        lambda: nws_extra.fetch_product(code, lat, lon, cache=ctx.store(), **ctx.get("nws")),
    )
    if product is None:
        return Spoken(problem, True)
    return Spoken(nws_extra.product_text(product))


def uv_line(location: WeatherLocation, ctx: Context) -> Spoken:
    lat, lon = _place(location)
    uv, problem = _attempt(
        ctx,
        "open_meteo_uv",
        lambda: open_meteo_extra.fetch_uv(lat, lon, cache=ctx.store(), **ctx.get("uv")),
    )
    if problem:
        return Spoken(problem, True)
    if uv is None:
        return Spoken("Open-Meteo has no UV forecast for this place.")
    return Spoken(open_meteo_extra.uv_sentence(uv), source=OPEN_METEO)


def _forecast_high_c(report: WeatherReport | None) -> float | None:
    if report is None:
        return None
    if report.daily and report.daily[0].high_temp is not None:
        high, unit = float(report.daily[0].high_temp), report.daily[0].temperature_unit
    else:
        day = next((p for p in report.periods if p.is_daytime and p.temperature is not None), None)
        if day is None:
            return None
        high, unit = float(day.temperature or 0), day.temperature_unit
    return (high - 32) * 5 / 9 if unit == "F" else high


def forecast_for(location: WeatherLocation, settings: WeatherSettings) -> WeatherReport | None:
    """Just today's high, for comparing with the usual one: one Open-Meteo request,
    or None when it cannot be had (the comparison then says so)."""
    from quill.core.weather import open_meteo

    try:
        extended = open_meteo.fetch(
            location.latitude, location.longitude, days=1, unit=settings.temperature_unit
        )
    except (*HTTP_ERRORS, open_meteo.OpenMeteoError):
        return None
    return WeatherReport(location=location, daily=extended.daily)


def compared_with_usual(
    location: WeatherLocation,
    settings: WeatherSettings,
    ctx: Context,
    report: WeatherReport | None = None,
    *,
    today: date | None = None,
    always: bool = False,
) -> Spoken:
    """Warmer or colder than usual. ``always`` (the command) says something even
    when today is ordinary; Weather Now says nothing then."""
    lat, lon = _place(location)
    today = today or date.today()
    normals, problem = _attempt(
        ctx,
        "open_meteo_normals",
        lambda: open_meteo_extra.fetch_normals(
            lat, lon, today, cache=ctx.store(), **ctx.get("normals")
        ),
    )
    if problem:
        return Spoken(problem, True)
    if normals is None:
        return Spoken("Open-Meteo has no history to compare with for this place." if always else "")
    fahrenheit = settings.temperature_unit != "C"
    high = _forecast_high_c(report)
    line = open_meteo_extra.compare_sentence(high, normals, today, fahrenheit=fahrenheit)
    if not always:
        return Spoken(line, source=OPEN_METEO)
    usual = open_meteo_extra.usual_sentence(normals, today, fahrenheit=fahrenheit)
    if high is None:
        line = "Today's forecast high could not be had just now, so it cannot be compared."
    elif not line:
        line = "Today is about as warm as usual."
    return Spoken(" ".join(s for s in (line, usual) if s), source=OPEN_METEO)


def severe_outlook_text(location: WeatherLocation, ctx: Context, *, always: bool) -> Spoken:
    """The three-day severe storm outlook. Weather Now (``always`` False) only
    hears about a risk; the command always answers."""
    lat, lon = _place(location)
    if not coverage.severe_outlook_applies(lat, lon):
        return Spoken("The severe storm outlook covers the United States." if always else "")
    days, problem = _attempt(
        ctx,
        "spc_outlook",
        lambda: severe_outlook.fetch_days(lat, lon, cache=ctx.store(), **ctx.get("spc")),
    )
    if problem:
        return Spoken(problem, True)
    text = severe_outlook.full_text(days) if always else severe_outlook.summary_line(days)
    return Spoken(text, source=SPC)


def storms_text(
    location: WeatherLocation, settings: WeatherSettings, ctx: Context, *, always: bool
) -> Spoken:
    lat, lon = _place(location)
    if not coverage.severe_outlook_applies(lat, lon):
        return Spoken("Hurricane Center storms cover the United States." if always else "")
    storms, problem = _attempt(
        ctx,
        "nhc_storms",
        lambda: severe_outlook.fetch_storms(cache=ctx.store(), **ctx.get("nhc")),
    )
    if problem:
        return Spoken(problem, True)
    metric = settings.temperature_unit == "C"
    if always:
        return Spoken(severe_outlook.storms_full_text(storms, lat, lon, metric=metric), source=NHC)
    return Spoken(severe_outlook.storms_summary(storms, lat, lon, metric=metric), source=NHC)


# -- Weather Now ---------------------------------------------------------------------


def report_lines(
    location: WeatherLocation,
    settings: WeatherSettings,
    ctx: Context,
    report: WeatherReport | None = None,
    *,
    today: date | None = None,
) -> list[str]:
    """What Weather Now appends: UV, warmer or colder than usual, a severe storm
    outlook and nearby storms. Only what has something to say."""
    return [item.text for item in report_items(location, settings, ctx, report, today=today)]


def report_items(
    location: WeatherLocation,
    settings: WeatherSettings,
    ctx: Context,
    report: WeatherReport | None = None,
    *,
    today: date | None = None,
) -> list[Spoken]:
    """:func:`report_lines` with each line's source, for the source line."""
    jobs: list[Callable[[], Spoken]] = [
        lambda: uv_line(location, ctx),
        lambda: compared_with_usual(location, settings, ctx, report, today=today),
        lambda: severe_outlook_text(location, ctx, always=False),
        lambda: storms_text(location, settings, ctx, always=False),
    ]
    # These four feeds do not depend on one another.  Their answers are
    # collected in menu/report order even though the requests overlap.
    with ThreadPoolExecutor(max_workers=len(jobs), thread_name_prefix="weather-area") as pool:
        futures = [pool.submit(work) for work in jobs]
        spoken = [future.result() for future in futures]
    return [item for item in spoken if item.text]


def attach(report: Any, settings: WeatherSettings, ctx: Context) -> Any:
    """Add the sources' lines to a fetched report."""
    if not isinstance(report, WeatherReport):
        return report
    items = report_items(report.location, settings, ctx, report)
    report.extras.extend(item.text for item in items)
    for item in items:
        if item.source and not item.failed and item.source not in report.extra_sources:
            report.extra_sources.append(item.source)
    ctx.save_health()
    return report
