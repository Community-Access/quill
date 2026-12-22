"""One alert pipeline for every service that can speak for a place.

``fetch_alerts`` is what Weather Guardian, the background check and Weather Now
call for a place's alerts. It asks only the services that cover the place (the
National Weather Service for the United States, Environment Canada for Canada,
MET Norway for Norway), folds what they return into one list of
:class:`WeatherAlert`, and records each service's outcome in
``source_health``. From there on the alerts are the same as ever: alert
choices, quiet hours, Extreme break-through, the alert list and the status
report do not know or care who issued them.

Three rules, in this order of importance:

1. **A failure is never "no alerts".** If a service that covers the place could
   not be reached and no other service answered, :class:`AlertSourceError` is
   raised, naming the service, so the caller records a failed check.
2. **Outside coverage is silent.** A service is only asked about places it
   covers. The National Weather Service answers "out of bounds" for a point it
   does not cover (which happens near the Canadian border, where the coarse
   outlines overlap); that is read as "not covered", remembered for a month so
   it is not asked again, and never as a failure.
3. **One answer is enough to speak, not to be silent.** Where two services both
   cover a place, one failing does not hide the other's alerts, and the failure
   is still recorded for the status report.

wx-free, strict-typed.
"""

from __future__ import annotations

import time
import urllib.error
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.weather import coverage, eccc, met_no, meteoalarm, nws, source_health
from quill.core.weather.models import WeatherAlert, WeatherReport
from quill.core.weather.source_cache import SourceCache, shared

_NOT_COVERED_SECONDS = 30 * 24 * 3600
_OUT_OF_BOUNDS = (400, 404)

Fetcher = Callable[..., list[WeatherAlert]]


class AlertSourceError(nws.WeatherError):
    """No service that covers the place could be asked. ``service_name`` says
    which (or which), for the words a person reads."""

    code = "QUILL-WEATHER-ALERTS-SOURCE"

    def __init__(self, message: str, *, service_name: str = "") -> None:
        super().__init__(message)
        self.service_name = service_name


class _NotCovered(CodedError):
    """A service said the place is outside its area."""

    code = "QUILL-WEATHER-ALERTS-NOT-COVERED"


def _is_out_of_bounds(error: BaseException) -> bool:
    seen: BaseException | None = error
    for _ in range(4):
        if isinstance(seen, urllib.error.HTTPError) and seen.code in _OUT_OF_BOUNDS:
            return True
        seen = None if seen is None else (seen.__cause__ or seen.__context__)
    return False


def _ask_nws(lat: float, lon: float, cache: SourceCache, zone: str = "") -> list[WeatherAlert]:
    if zone:  # a zone or county is the United States by definition
        return nws.active_alerts(lat, lon, zone=zone)
    key = f"nws:out:{lat:.2f},{lon:.2f}"
    if cache.get(key, _NOT_COVERED_SECONDS):
        raise _NotCovered
    try:
        return nws.active_alerts(lat, lon)
    except nws.WeatherError as error:
        if _is_out_of_bounds(error):
            cache.put(key, True)
            raise _NotCovered from error
        raise


def _ask_meteoalarm(
    lat: float, lon: float, cache: SourceCache, data_dir: Path | None, lang: str
) -> list[WeatherAlert]:
    from quill.core.paths import app_data_dir

    try:
        return meteoalarm.active_alerts(
            lat,
            lon,
            data_dir=data_dir if data_dir is not None else app_data_dir(),
            language=coverage.language_code(lang if lang != "en" else ""),
            cache=cache,
        )
    except meteoalarm.NoAreas as error:  # in Europe's box, in no MeteoAlarm area
        raise _NotCovered from error


def fetch_alerts(
    lat: float,
    lon: float,
    *,
    safe_mode: bool = False,
    data_dir: Path | None = None,
    language: str = "",
    cache: SourceCache | None = None,
    health: source_health.SourceHealth | None = None,
    now: datetime | None = None,
    clock: Callable[[], float] = time.time,
    fetchers: dict[str, Fetcher] | None = None,
    zone: str = "",
    on_partial: Callable[[list[str]], None] | None = None,
) -> list[WeatherAlert]:
    """Every live alert for a place from the services that cover it, most
    severe first. Raises :class:`AlertSourceError` when none could answer."""
    nws.refuse_in_safe_mode(safe_mode)
    sources = [coverage.NWS] if zone else coverage.alert_sources_for(lat, lon)
    if not sources:
        return []
    store = cache if cache is not None else shared(data_dir)
    record = (
        health
        if health is not None
        else (source_health.shared(data_dir) if data_dir is not None else None)
    )
    lang = coverage.preferred_language(language)
    ask: dict[str, Fetcher] = {
        coverage.NWS: lambda: _ask_nws(lat, lon, store, zone),
        coverage.ECCC: lambda: eccc.active_alerts(lat, lon, language=lang, cache=store, now=now),
        coverage.METEOALARM: lambda: _ask_meteoalarm(lat, lon, store, data_dir, lang),
        coverage.METNO: lambda: met_no.active_alerts(
            lat, lon, language=lang, cache=store, now=now, clock=clock
        ),
    }
    ask.update(fetchers or {})

    alerts: dict[str, WeatherAlert] = {}
    answered = False
    failures: list[tuple[str, BaseException]] = []
    for source in sources:
        try:
            found = ask[source]()
        except _NotCovered:
            continue
        except Exception as error:  # noqa: BLE001 - one service down is not the others
            failures.append((source, error))
            if record is not None:
                record.record_failure(source, lat, lon, error, clock())
            continue
        answered = True
        if record is not None:
            record.record_success(source, lat, lon, found, clock())
        for alert in found:
            alerts.setdefault(alert.id or f"{source}:{alert.event}", alert)
    if record is not None and data_dir is not None:
        source_health.save(data_dir, record)
    if not answered and failures:
        names = [coverage.SOURCES[s].name for s, _e in failures]
        service = " and ".join(names)
        first = failures[0][1]
        raise AlertSourceError(
            f"Could not check {service} for alerts: {first}", service_name=service
        ) from first
    if failures and on_partial is not None:
        on_partial([coverage.SOURCES[source].name for source, _error in failures])
    return sorted(alerts.values(), key=lambda a: a.tier_rank)


def fetcher_for_place(
    data_dir: Path | None, *, safe_mode: bool = False
) -> Callable[[float, float], list[WeatherAlert]]:
    """A ``(lat, lon) -> alerts`` function with the data folder and Safe Mode
    bound in, the shape the watch and the headless check take."""

    def _fetch(lat: float, lon: float, zone: str = "") -> list[WeatherAlert]:
        return fetch_alerts(lat, lon, safe_mode=safe_mode, data_dir=data_dir, zone=zone)

    return _fetch


def attach_alerts(
    report: WeatherReport, *, safe_mode: bool = False, data_dir: Path | None = None
) -> None:
    """Give a report that has no National Weather Service alerts its alerts from
    the service that covers the place, or a note saying why there are none to
    show: a service that could not be asked, or a place no service covers."""
    lat, lon = report.location.latitude, report.location.longitude
    try:
        report.alerts = fetch_alerts(
            lat, lon, safe_mode=safe_mode, data_dir=data_dir, zone=report.location.zone_id
        )
    except AlertSourceError as error:
        report.notes.append(
            f"Active alerts could not be checked from {error.service_name or 'the alert service'}"
            " -- try Refresh."
        )
        return
    note = coverage_note(lat, lon, data_dir)
    if note:
        report.notes.append(note)


def coverage_note(lat: float, lon: float, data_dir: Path | None = None) -> str:
    """A sentence for a place no alert service covers, else ''. A place only
    MeteoAlarm might cover is uncovered once MeteoAlarm has said it is in no area."""
    sources = coverage.alert_sources_for(lat, lon)
    if not sources:
        return coverage.no_alert_coverage_sentence()
    if sources == [coverage.METEOALARM]:
        held = shared(data_dir).get_stale(f"meteoalarm:areas:{lat:.3f},{lon:.3f}")
        if held is not None and held[0] == []:
            return coverage.no_alert_coverage_sentence()
    return ""
