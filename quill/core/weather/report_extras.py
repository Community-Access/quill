"""The extra lines of a Weather Now report: rain starting soon, the glance
ahead, the change in daylight, the fields chosen in Report Fields, pollen and
the sea.

``gather`` makes at most three requests -- the one nowcast request (only when
one of its lines is wanted), pollen (only in Europe) and marine (only where a
place has sea data; an inland place is remembered for the session so it is not
asked again) -- and records each with ``data_feed_health``. A failed request
becomes a sentence saying so, never a missing line that reads as "nothing to
report".

wx-free and strict-typed.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Literal

from quill.core.weather import data_feed_health, nowcast, sea_and_pollen
from quill.core.weather._http import HTTP_ERRORS
from quill.core.weather.attribution import OPEN_METEO
from quill.core.weather.models import WeatherLocation, WeatherReport
from quill.core.weather.settings import WeatherSettings

_INLAND: set[str] = set()
_INLAND_LOCK = threading.Lock()


#: An observation younger than this is "fresh": the glance ahead then leaves out
#: its own figure for this hour, which is a forecast (nowcast.glance_text).
FRESH_OBSERVATION_SECONDS = 60 * 60


@dataclass(slots=True)
class Extras:
    rain_soon: str = ""
    glance: str = ""
    #: The glance without the forecast figure for this hour.
    glance_later: str = ""
    daylight: str = ""
    fields: str = ""
    pollen: str = ""
    marine: str = ""
    problems: list[str] = field(default_factory=list)
    next_hour_grid: dict[str, object] | None = None
    next_hour_checked: float = 0.0

    def lines(self, *, fresh_observation: bool = False) -> list[str]:
        """The lines in report order; with a *fresh_observation* shown above,
        the glance drops its forecast figure for this hour."""
        glance = self.glance_later if fresh_observation and self.glance_later else self.glance
        lines = (
            self.rain_soon,
            glance,
            self.daylight,
            self.fields,
            self.pollen,
            self.marine,
        )
        return [line for line in lines if line] + self.problems

    def sources(self) -> list[str]:
        """Who supplied the lines: every extra here is Open-Meteo's (a failure is
        a sentence about a source, not a figure from it)."""
        shown = (self.rain_soon, self.glance, self.daylight, self.fields, self.pollen, self.marine)
        return [OPEN_METEO] if any(shown) else []


def wind_word(settings: WeatherSettings) -> str:
    words = {
        "mph": "miles per hour",
        "km/h": "kilometres per hour",
        "kts": "knots",
        "m/s": "metres per second",
    }
    return words.get(settings.wind_unit, "miles per hour")


class _Recorder:
    """Feed-health bookkeeping and the failure sentences for one gather."""

    def __init__(
        self, extras: Extras, health: data_feed_health.DataFeedHealth | None, now: float
    ) -> None:
        self.extras, self.health, self.now = extras, health, now

    def ok(self, feed: str) -> None:
        if self.health is not None:
            self.health.record_success(feed, self.now)

    def failed(self, feed: str, label: str, error: BaseException) -> None:
        if self.health is not None:
            self.health.record_failure(feed, error, self.now)
        sentence = data_feed_health.failure_sentence(feed, error)
        self.extras.problems.append(f"{label}: {sentence}")


def gather(
    location: WeatherLocation,
    settings: WeatherSettings,
    *,
    health: data_feed_health.DataFeedHealth | None = None,
    now: float | None = None,
    get: Callable[..., Any] | None = None,
    nowcast_only: bool = False,
) -> Extras:
    """Fetch and word whatever the settings ask for (the nowcast lines only, and
    all of them, when ``nowcast_only``, for Next Few Hours). Never raises a
    network error."""
    now = time.time() if now is None else now
    kinds: list[Literal["nowcast", "pollen", "marine"]] = []
    if (
        nowcast_only
        or settings.show_rain_soon
        or settings.show_glance_ahead
        or settings.show_daylight_change
        or settings.report_fields
    ):
        kinds.append("nowcast")
    if (
        not nowcast_only
        and settings.show_pollen
        and sea_and_pollen.in_europe(location.latitude, location.longitude)
    ):
        kinds.append("pollen")
    if not nowcast_only and settings.show_marine:
        kinds.append("marine")

    pieces: list[Extras] = []
    if len(kinds) == 1:
        pieces = [
            _gather_piece(
                location, settings, health, now, kinds[0], nowcast_only=nowcast_only, get=get
            )
        ]
    elif kinds:
        with ThreadPoolExecutor(
            max_workers=len(kinds), thread_name_prefix="weather-extras"
        ) as pool:
            futures = [
                pool.submit(
                    _gather_piece,
                    location,
                    settings,
                    health,
                    now,
                    kind,
                    nowcast_only=nowcast_only,
                    get=get,
                )
                for kind in kinds
            ]
            # Merge in the same order as the report has always used: nowcast,
            # pollen, marine, followed by each feed's problem sentence.
            pieces = [future.result() for future in futures]

    extras = Extras()
    for piece in pieces:
        extras.rain_soon = extras.rain_soon or piece.rain_soon
        extras.glance = extras.glance or piece.glance
        extras.glance_later = extras.glance_later or piece.glance_later
        extras.daylight = extras.daylight or piece.daylight
        extras.fields = extras.fields or piece.fields
        extras.pollen = extras.pollen or piece.pollen
        extras.marine = extras.marine or piece.marine
        extras.problems.extend(piece.problems)
        if piece.next_hour_grid is not None:
            extras.next_hour_grid = piece.next_hour_grid
            extras.next_hour_checked = piece.next_hour_checked
    return extras


def _gather_piece(
    location: WeatherLocation,
    settings: WeatherSettings,
    health: data_feed_health.DataFeedHealth | None,
    now: float,
    kind: Literal["nowcast", "pollen", "marine"],
    *,
    nowcast_only: bool,
    get: Callable[..., Any] | None,
) -> Extras:
    """One independent extra feed, with its own result list for deterministic merging."""
    extras = Extras()
    record = _Recorder(extras, health, now)
    if kind == "nowcast":
        _gather_nowcast(location, settings, record, get=get, everything=nowcast_only)
    elif kind == "pollen":
        _gather_pollen(location, record, get=get)
    else:
        _gather_marine(location, settings, record, get=get)
    return extras


def _gather_nowcast(
    location: WeatherLocation,
    settings: WeatherSettings,
    record: _Recorder,
    *,
    get: Callable[..., Any] | None,
    everything: bool,
) -> None:
    extras = record.extras
    want_rain = everything or settings.show_rain_soon
    want_glance = everything or settings.show_glance_ahead
    want_daylight = everything or settings.show_daylight_change
    fields = [] if everything else list(settings.report_fields)
    if not (want_rain or want_glance or want_daylight or fields):
        return
    try:
        cast = nowcast.fetch(
            location.latitude,
            location.longitude,
            unit=settings.temperature_unit,
            wind_unit=settings.wind_unit,
            extra_fields=fields,
            get=get,
        )
    except HTTP_ERRORS as error:
        record.failed("open_meteo_nowcast", "The next few hours", error)
        return
    record.ok("open_meteo_nowcast")
    extras.next_hour_grid = cast.precipitation_grid
    extras.next_hour_checked = record.now
    if want_rain:
        extras.rain_soon = nowcast.rain_soon_text(cast)
    if want_glance:
        extras.glance = nowcast.glance_text(cast, wind_word=wind_word(settings))
        extras.glance_later = nowcast.glance_text(
            cast, wind_word=wind_word(settings), first_figure=False
        )
    if want_daylight:
        extras.daylight = nowcast.daylight_text(cast)
    if fields:
        # Compact report style: one field to a line ("Label: value."), for a
        # 40-cell braille display; Sentences keeps them on one line.
        joiner = "\n" if settings.report_style == "compact" else " "
        extras.fields = nowcast.extras_text(cast, fields, joiner=joiner)


def _place_key(location: WeatherLocation) -> str:
    return f"{location.latitude:.2f},{location.longitude:.2f}"


def _gather_pollen(
    location: WeatherLocation,
    record: _Recorder,
    *,
    get: Callable[..., Any] | None,
) -> None:
    extras = record.extras
    lat, lon = location.latitude, location.longitude
    if sea_and_pollen.in_europe(lat, lon):
        try:
            extras.pollen = sea_and_pollen.pollen_text(
                sea_and_pollen.fetch_pollen(lat, lon, get=get)
            )
        except HTTP_ERRORS as error:
            record.failed("open_meteo_pollen", "Pollen", error)
        else:
            record.ok("open_meteo_pollen")


def _gather_marine(
    location: WeatherLocation,
    settings: WeatherSettings,
    record: _Recorder,
    *,
    get: Callable[..., Any] | None,
) -> None:
    extras = record.extras
    lat, lon = location.latitude, location.longitude
    key = _place_key(location)
    with _INLAND_LOCK:
        inland = key in _INLAND
    if inland:
        return
    try:
        marine = sea_and_pollen.fetch_marine(lat, lon, get=get)
    except HTTP_ERRORS as error:
        record.failed("open_meteo_marine", "Sea conditions", error)
        return
    record.ok("open_meteo_marine")
    if marine is None:
        with _INLAND_LOCK:
            _INLAND.add(key)
    extras.marine = sea_and_pollen.marine_text(marine, metric=settings.temperature_unit == "C")


def fresh_observation(report: Any, now: float | None = None) -> bool:
    """Whether *report* shows a station reading under an hour old.

    Only a real observation counts (it names a station); the worldwide
    report's current conditions come from the same forecast model as the
    glance, so its figure is not a second source to reconcile.
    """
    from datetime import datetime

    current = getattr(report, "current", None)
    if current is None or not current.station_id or not current.observed_at:
        return False
    try:
        taken = datetime.fromisoformat(current.observed_at.replace("Z", "+00:00"))
    except ValueError:
        return False
    if taken.tzinfo is None:
        return False
    moment = time.time() if now is None else now
    return 0 <= moment - taken.timestamp() < FRESH_OBSERVATION_SECONDS


def forget_inland() -> None:
    """For tests: forget which places had no sea data."""
    with _INLAND_LOCK:
        _INLAND.clear()


def attach(report: Any, settings: WeatherSettings, data_dir: Any) -> Any:
    """Gather the extras for a fetched report and keep them on it (for the
    Weather Center's worker). Returns the report, so it wraps a fetch call."""
    from quill.core.weather.models import WeatherReport

    if not isinstance(report, WeatherReport):
        return report
    health = data_feed_health.shared(data_dir) if data_dir is not None else None
    extras = gather(report.location, settings, health=health)
    report.extras = extras.lines(fresh_observation=fresh_observation(report))
    report.extra_sources = extras.sources()
    report.next_hour_grid = extras.next_hour_grid
    report.next_hour_checked = extras.next_hour_checked
    if health is not None:
        data_feed_health.save(data_dir, health)
    return report


def fetch_report(
    location: WeatherLocation, settings: WeatherSettings, data_dir: Any, *, safe_mode: bool
) -> Any:
    """The Weather Center's whole fetch: the report as the settings shape it,
    then its extras. Raises ``nws.WeatherError`` like the report fetch does."""
    from quill.core.weather import nws

    health = data_feed_health.shared(data_dir) if data_dir is not None else None
    # The base report and the separately requested next-hours/pollen/sea pieces
    # use only the location and settings.  Fetch them together; a slow optional
    # feed no longer serially delays the period forecast (or vice versa).
    with ThreadPoolExecutor(max_workers=2, thread_name_prefix="weather-full-report") as pool:
        report_future = pool.submit(
            nws.fetch_report_worldwide,
            location,
            safe_mode=safe_mode,
            daily_days=settings.daily_outlook_days,
            hourly_hours=settings.hourly_hours,
            temperature_unit=settings.temperature_unit,
            data_dir=data_dir,
        )
        extras_future = pool.submit(gather, location, settings, health=health)
        report = report_future.result()
        extras = extras_future.result()
    if isinstance(report, WeatherReport):
        report.extras = extras.lines(fresh_observation=fresh_observation(report))
        report.extra_sources = extras.sources()
        report.next_hour_grid = extras.next_hour_grid
        report.next_hour_checked = extras.next_hour_checked
    if health is not None:
        data_feed_health.save(data_dir, health)
    from quill.core.weather import area_sources

    ctx = area_sources.Context(data_dir=data_dir, health=health)
    return area_sources.attach(report, settings, ctx)
