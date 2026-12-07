"""The home screen's weather report, as one block of readable text.

Quill Weather's window now opens on the weather itself: one read-only box a
screen reader walks line by line, in the PRD's reading order -- active alerts,
then current conditions, then the forecasts -- and the source line last. Every
sentence comes from the same builders the Weather Center uses
(``core/weather/render.py`` and ``center_text``), so the two never disagree;
this module only decides the order and the section headings.

Laid out for reading: a title line for each section, a blank line between
sections and between forecast periods, one alert or period to a paragraph, and
no hard-wrapped lines -- the box wraps them to its own width.

Pure text: no wx, so every line is testable on its own.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from quill.core.weather import render
from quill.ui.weather.center_text import (
    _alert_detail_text,
    _alert_list_label,
    _period_detail_text,
    _temp_words,
    local_time_line,
    status_line,
)

__all__ = ["HomeReport", "compose", "headline"]

#: The heading that starts the alerts section; Active Alerts puts the caret on it.
ALERTS_HEADING = "Active alerts"


@dataclass(frozen=True, slots=True)
class HomeReport:
    """The report text, and where its alerts section starts (a character offset)."""

    text: str
    alerts_at: int
    alert_ids: tuple[str, ...]


def _alerts_section(alerts: list[Any]) -> list[str]:
    if not alerts:
        return [f"{ALERTS_HEADING}: none in effect."]
    n = len(alerts)
    lines = [f"{ALERTS_HEADING}: {n} in effect."]
    for number, alert in enumerate(alerts, start=1):
        lines.append("")
        lines.append(f"Alert {number} of {n}: {_alert_list_label(alert)}.")
        lines.append(_alert_detail_text(alert))
    return lines


def _current_section(place: str, report: Any, settings: Any, checked: object) -> list[str]:
    today = report.daily[0] if report.daily else None
    local_time = local_time_line(settings, report, place, checked)
    lines = ["Current conditions:"]
    if local_time:
        lines.append(local_time)
    if report.current is not None:
        block = render.current_conditions_block(report.current, today, settings, report.air_quality)
        if report.current.observed_at:
            observed = render.friendly_datetime(report.current.observed_at, report.time_zone)
            block += f" Observed {observed}."
        lines.append(block)
    else:
        lines.append("Current conditions are unavailable right now.")
    lines.extend(report.extras)
    return lines


def _forecast_section(report: Any, settings: Any) -> list[str]:
    lines: list[str] = []
    periods = report.periods[: settings.forecast_period_count]
    lines.append("Forecast:" if periods else "Forecast: unavailable.")
    for period in periods:
        lines.append("")  # one period to a paragraph
        if settings.show_detailed_forecast:
            lines.append(_period_detail_text(period).replace("\n", ". ", 1))
        else:
            lines.append(f"{period.name}: {_temp_words(period)}, {period.short_forecast}.")
    if report.hourly:
        lines.append("")
        lines.append(f"Hourly, the next {len(report.hourly)} hours:")
        lines.extend(hour.line for hour in report.hourly)
    if report.daily:
        lines.append("")
        lines.append(f"Daily outlook, {len(report.daily)} days:")
        lines.extend(day.line for day in report.daily)
    return lines


def compose(place: str, report: Any, settings: Any, checked: object = None) -> HomeReport:
    """The whole report for *place*, in the order Settings keeps (alerts first by default)."""
    alerts = render.filtered_alerts(report, settings)
    sections = {
        "alerts": _alerts_section(alerts),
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
    lines.append(status_line(report))
    return HomeReport("\n".join(lines), alerts_at, tuple(a.id for a in alerts))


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
        bits.append("No alerts.")
    elif n == 1:
        bits.append(f"1 alert, {alerts[0].event}.")
    else:
        bits.append(f"{n} alerts; the most urgent: {alerts[0].event}.")
    return " ".join(bits)
