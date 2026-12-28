"""The home screen's weather report, as one block of readable text.

Quill Weather's window now opens on the weather itself: one read-only box a
screen reader walks line by line, in the PRD's reading order -- active alerts,
then current conditions, then the forecasts -- and the source line last. Every
sentence comes from the same builders the Weather Center uses
(``core/weather/render.py`` and ``center_text``), so the two never disagree;
this module only decides the order, the section headings and the sources.

Laid out for reading: a title line for each section, a blank line between
sections and between forecast periods, one alert or period to a paragraph, and
no hard-wrapped lines -- the box wraps them to its own width.

**Every section names its source (Weather 3.0.1).** A reader with NVDA, who
works with weather data, saw an observed 60 beside a forecast "now" of 66 and
asked which to believe. The report mixes a National Weather Service station's
latest observation, the National Weather Service forecast and Open-Meteo's
model, so each section now says which it holds -- the station by name and the
time of its reading -- and, once, under them all, that figures from different
sources can differ (``DIFFERENT_SOURCES_NOTE``). The note is shown only when
the report really holds figures from more than one source.

**The source line names everyone (Weather 3.2.2).** A tester saw the current
conditions end "Source: National Weather Service" under lines from Open-Meteo
and the NOAA Storm Prediction Center. The last line now lists, once, every
provider whose figures are in the view on screen (``shown_sources``), built from
what was shown rather than typed in; the sections keep their own labels.

**Two styles.** ``sentences`` (the default) is the report as it always read.
``compact`` -- for a braille reader on a 40-cell display -- gives each section
a heading line and then one "Label: value" line per figure, in the order and
behind the switches the sentences use (``core/weather/render_fields.py``); the
chosen Report Fields follow, one to a line, in their chosen order.

Pure text: no wx, so every line is testable on its own.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from quill.core.weather import render
from quill.core.weather.attribution import NWS, OPEN_METEO, spoken_list, unique
from quill.core.weather.history_text import DIFFERENT_SOURCES_NOTE
from quill.core.weather.render_fields import current_conditions_fields, daily_text, hourly_text
from quill.ui.weather.center_text import (
    _alert_detail_text,
    _alert_list_label,
    _period_detail_text,
    _temp_words,
    local_time_line,
    status_line,
)

__all__ = [
    "DIFFERENT_SOURCES_NOTE",
    "HomeReport",
    "compose",
    "headline",
    "shown_sources",
    "source_line",
    "sources_of",
]

#: The heading that starts the alerts section; Active Alerts puts the caret on it.
ALERTS_HEADING = "Active alerts"


@dataclass(frozen=True, slots=True)
class HomeReport:
    """The report text, and where its alerts section starts (a character offset)."""

    text: str
    alerts_at: int
    alert_ids: tuple[str, ...]


def _compact(settings: Any) -> bool:
    return getattr(settings, "report_style", "sentences") == "compact"


# -- sources ---------------------------------------------------------------------


def _clock(iso: str, tz_name: str, checked: object) -> str:
    """'2:54 PM' when the reading is from the day it was checked, there;
    'December 5 at 2:54 PM' when it is older. '' when unparseable."""
    full = render.friendly_datetime(iso, tz_name)
    if not full:
        return ""
    try:
        taken = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return full
    if not (isinstance(checked, datetime) and taken.tzinfo and checked.tzinfo):
        return full
    try:
        from zoneinfo import ZoneInfo

        zone = ZoneInfo(tz_name) if tz_name else None
    except Exception:  # noqa: BLE001 - unknown zone: say the date too
        return full
    if taken.astimezone(zone).date() == checked.astimezone(zone).date():
        return full.split(" at ", 1)[-1]
    return full


def _observed_line(report: Any, settings: Any, checked: object) -> str:
    """Where and when current conditions were measured or estimated."""
    current = report.current
    if current is None:
        return ""
    when = _clock(current.observed_at, report.time_zone, checked) if current.observed_at else ""
    return render.observation_source_line(
        current,
        settings,
        now=checked if isinstance(checked, datetime) else None,
        observed_when=when,
    )


def _model_parts_line(report: Any, settings: Any) -> str:
    """In a National Weather Service report, the current figures that came from
    Open-Meteo rather than the station (the station does not report them)."""
    current = report.current
    if current is None or not current.station_id:
        return ""
    today = report.daily[0] if report.daily else None
    parts: list[str] = []
    if settings.show_cloud_cover and current.cloud_cover_percent is not None:
        parts.append("cloud cover")
    if (
        settings.show_precip_chance
        and today is not None
        and today.precipitation_percent is not None
    ):
        parts.append("the chance of precipitation")
    if settings.show_sunrise_sunset and today is not None and today.sunrise and today.sunset:
        parts.append("sunrise and sunset")
    if settings.show_uv_index and today is not None and today.uv_index is not None:
        parts.append("the ultraviolet index")
    if settings.show_air_quality and getattr(report.air_quality, "us_aqi", None) is not None:
        parts.append("air quality")
    if not parts:
        return ""
    listed = parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"
    return f"{listed[0].upper()}{listed[1:]}: {OPEN_METEO}."


def _forecast_source(report: Any) -> str:
    if report.office:
        return f"the {NWS}, office {report.office}"
    return f"{OPEN_METEO}, for this location"


def sources_of(report: Any, settings: Any) -> set[str]:
    """The providers whose *figures* the report shows (alerts are not figures)."""
    found: set[str] = set()
    current = report.current
    if current is not None:
        found.add(NWS if current.station_id else OPEN_METEO)
        if _model_parts_line(report, settings) or (
            current.location_elevation_m is not None and current.station_elevation_m is not None
        ):
            found.add(OPEN_METEO)
    found.update(getattr(report, "extra_sources", ()))
    if report.periods[: settings.forecast_period_count] or report.hourly:
        found.add(NWS if report.office else OPEN_METEO)
    if report.daily:
        found.add(OPEN_METEO)
    return found


def shown_sources(report: Any, settings: Any, view: str = "all") -> list[str]:
    """Every provider whose figures *view* shows, in reading order, each once.

    ``view`` is a home view key ("current", "forecast", "hourly", "daily") or
    "all" for the whole report. The National Weather Service is named with its
    forecast office when the forecast is on screen.
    """
    names: list[str] = []
    nws_office = False
    if view in ("all", "current"):
        current = report.current
        if current is not None:
            names.append(NWS if current.station_id else OPEN_METEO)
            if _model_parts_line(report, settings) or (
                current.location_elevation_m is not None and current.station_elevation_m is not None
            ):
                names.append(OPEN_METEO)
        names.extend(getattr(report, "extra_sources", ()))
    periods = report.periods[: settings.forecast_period_count]
    forecast = view in ("all", "forecast") and bool(periods)
    hourly = view in ("all", "hourly") and bool(report.hourly)
    if forecast or hourly:
        names.append(NWS if report.office else OPEN_METEO)
        nws_office = bool(report.office)
    if view in ("all", "daily") and report.daily:
        names.append(OPEN_METEO)
    nws = f"{NWS} office {report.office}" if nws_office else NWS
    return unique(nws if name == NWS else name for name in names)


def source_line(
    report: Any, settings: Any, view: str, checked: object, *, names_station: bool = True
) -> str:
    """The last line: every provider on screen, then zone and checked time.
    *names_station* is False where the screen does not name the station (the
    Weather Center), so the line keeps it."""
    station_shown = (
        names_station
        and view in ("all", "current")
        and report.current is not None
        and bool(report.current.station_id)
    )
    return status_line(
        report,
        checked=checked,
        sources=shown_sources(report, settings, view),
        station_shown=station_shown,
    )


def _extras_heading(report: Any) -> str:
    """The line above the extras, naming who supplied them."""
    names = list(getattr(report, "extra_sources", ()))
    if names == [OPEN_METEO]:
        return f"From the {OPEN_METEO} forecast for this location:"
    if names:
        return f"Also for this location, from {spoken_list(names)}:"
    return "Also for this location:"


# -- sections --------------------------------------------------------------------


def _alerts_section(report: Any, alerts: list[Any], compact: bool) -> list[str]:
    problem = alert_status_problem(report)
    if not alerts:
        empty = problem or (
            "none match your alert settings." if report.alerts else "none in effect."
        )
        return [f"{ALERTS_HEADING}: {empty}"]
    n = len(alerts)
    lines = [f"{ALERTS_HEADING}: {n} in effect."]
    for number, alert in enumerate(alerts, start=1):
        if not compact:
            lines.append("")
        lines.append(f"Alert {number} of {n}: {_alert_list_label(alert)}.")
        lines.append(_alert_detail_text(alert))
    if problem:
        lines.append(problem)
    return lines


def _current_section(place: str, report: Any, settings: Any, checked: object) -> list[str]:
    compact = _compact(settings)
    today = report.daily[0] if report.daily else None
    local_time = local_time_line(settings, report, place, checked)
    lines = ["Current conditions" if compact else "Current conditions:"]
    if local_time:
        lines.append(local_time)
    if report.current is not None:
        if compact:
            fields = current_conditions_fields(report.current, today, settings, report.air_quality)
            lines.extend(f"{label}: {value}" for label, value in fields)
        else:
            lines.append(
                render.current_conditions_block(report.current, today, settings, report.air_quality)
            )
        lines.append(_observed_line(report, settings, checked))
        lines.append(_model_parts_line(report, settings))
    else:
        lines.append("Current conditions are unavailable right now.")
    if report.extras:
        lines.append(_extras_heading(report))
        for extra in report.extras:
            lines.extend(extra.split("\n"))  # compact Report Fields: one to a line
    return [line for line in lines if line]


def _forecast_section(report: Any, settings: Any, *, include_outlooks: bool = True) -> list[str]:
    compact = _compact(settings)
    lines: list[str] = []
    periods = report.periods[: settings.forecast_period_count]
    if periods:
        lines.append("Forecast" if compact else "Forecast:")
        lines.append(f"Forecast from {_forecast_source(report)}.")
    else:
        lines.append("Forecast: unavailable.")
    for period in periods:
        if compact:
            lines.append(f"{period.name}: {_temp_words(period)}, {period.short_forecast}.")
            continue
        lines.append("")  # one period to a paragraph
        if settings.show_detailed_forecast:
            lines.append(_period_detail_text(period).replace("\n", ". ", 1))
        else:
            lines.append(f"{period.name}: {_temp_words(period)}, {period.short_forecast}.")
    if include_outlooks and report.hourly:
        if not compact:
            lines.append("")
        source = NWS if report.office else OPEN_METEO
        lines.append(f"Hourly, the next {len(report.hourly)} hours ({source}):")
        lines.extend(hourly_text(hour, settings) for hour in report.hourly)
    if include_outlooks and report.daily:
        if not compact:
            lines.append("")
        lines.append(f"Daily outlook, {len(report.daily)} days ({OPEN_METEO}):")
        lines.extend(daily_text(day, settings) for day in report.daily)
    return lines


def compose(place: str, report: Any, settings: Any, checked: object = None) -> HomeReport:
    """The whole report for *place*, in the order Settings keeps (alerts first by default)."""
    alerts = render.filtered_alerts(report, settings)
    compact = _compact(settings)
    sections = {
        "alerts": _alerts_section(report, alerts, compact),
        "current": _current_section(place, report, settings, checked),
        "forecast": _forecast_section(report, settings),
    }
    lines = [f"Weather for {place}."]
    alerts_at = 0
    for name in settings.section_order:
        lines.append("")
        if name == "alerts":
            alerts_at = len("\n".join(lines)) + 1
        lines.extend(sections[name])
    if "alerts" not in settings.section_order:
        alerts_at = 0
    lines.append("")
    if len(sources_of(report, settings)) > 1:
        lines.append(DIFFERENT_SOURCES_NOTE)
    lines.append(source_line(report, settings, "all", checked))
    return HomeReport("\n".join(lines), alerts_at, tuple(a.id for a in alerts))


def compose_view(place: str, report: Any, settings: Any, view: str, checked: object = None) -> str:
    """A selected home-pane view. Official alerts live in their own window."""
    if view == "current":
        lines = _current_section(place, report, settings, checked)
    elif view == "hourly":
        source = NWS if report.office else OPEN_METEO
        lines = (
            [f"Hourly forecast, {len(report.hourly)} hours ({source}):"]
            if report.hourly
            else ["The hourly forecast is unavailable right now."]
        )
        lines.extend(hourly_text(hour, settings) for hour in report.hourly)
    elif view == "daily":
        lines = (
            [f"Daily outlook, {len(report.daily)} days ({OPEN_METEO}):"]
            if report.daily
            else ["The daily outlook is unavailable right now."]
        )
        lines.extend(daily_text(day, settings) for day in report.daily)
    else:
        lines = _forecast_section(report, settings, include_outlooks=False)
    return "\n".join([
        f"Weather for {place}.",
        "",
        *lines,
        "",
        source_line(report, settings, view, checked),
    ])


def alert_status_problem(report: Any) -> str:
    """Do not conflate missing coverage or failed feeds with a clear result."""
    for note in getattr(report, "notes", ()):
        if note.startswith((
            "Active alerts could not be checked",
            "Quill Weather does not have a weather alert service",
        )):
            return note
    return ""


def headline(place: str, report: Any, settings: Any) -> str:
    """The one short sentence said when a report lands -- never the whole report."""
    alerts = render.filtered_alerts(report, settings)
    bits = [f"{place}:"]
    current = report.current
    if current is not None and current.temperature_f is not None:
        sky = f", {current.text_description.lower()}" if current.text_description else ""
        bits.append(f"{render.temp_phrase(current.temperature_f, settings)}{sky}.")
    n = len(alerts)
    if n == 0:
        bits.append(
            alert_status_problem(report)
            or ("No alerts match your settings." if report.alerts else "No alerts.")
        )
    elif n == 1:
        bits.append(f"1 alert, {alerts[0].event}.")
    else:
        bits.append(f"{n} alerts; the most urgent: {alerts[0].event}.")
    return " ".join(bits)
