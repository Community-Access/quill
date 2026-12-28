"""What the Weather Center says about an alert or a forecast period.

Moved out of ``weather_center_dialog.py`` under GATE-11 (2026-10-01) when that
module gained its task-lifetime wrapper (qc.md F-02). Pure text: no wx, no
window, so every sentence is testable on its own. ``weather_center_dialog``
re-exports these names, which is how its tests reach them.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from quill.core.first_task import NextAction, first_task_line
from quill.core.weather import render
from quill.core.weather.attribution import source_label

__all__ = [
    "NO_LOCATIONS",
    "_alert_detail_text",
    "_alert_list_label",
    "_period_detail_text",
    "_spell_out",
    "_temp_words",
    "failed_report_status",
]


def _alert_list_label(alert: Any) -> str:
    """One-line list entry: event, area, tier, and when it expires."""
    bits = [alert.event]
    if alert.area_description:
        bits.append(alert.area_description.split(";")[0].strip())
    bits.append(alert.tier)
    return " -- ".join(b for b in bits if b)


def _spell_out(text: str) -> str:
    """Expand the abbreviations the National Weather Service leaves in its own
    forecast prose, so a screen reader or voice speaks them in full. Only widens
    abbreviations -- it never changes the official wording's meaning."""
    import re

    text = re.sub(r"\bmph\b", "miles per hour", text)
    text = re.sub(r"\bkm/h\b", "kilometers per hour", text)
    return text


def _temp_words(period: Any) -> str:
    scale = "Fahrenheit" if period.temperature_unit == "F" else "Celsius"
    if period.temperature is None:  # the service sent none: say so, keep the rest
        return "temperature unknown"
    return f"{period.temperature} degrees {scale}"


def _period_detail_text(period: Any) -> str:
    """A forecast period as a self-contained, copyable, fully spoken block: the
    day name and temperature at the top, then the full detailed forecast."""
    head = f"{period.name}: {_temp_words(period)}"
    body = _spell_out(period.detailed_forecast or period.short_forecast)
    return f"{head}\n{body}" if body else head


def _alert_detail_text(alert: Any) -> str:
    """The full official alert: headline, instructions, description, timing."""
    lines = [alert.headline or alert.event]
    lines.append(
        f"Severity {alert.severity or 'Unknown'}, urgency {alert.urgency or 'Unknown'}, "
        f"certainty {alert.certainty or 'Unknown'}."
    )
    if alert.area_description:
        lines.append(f"Area: {alert.area_description}")
    if alert.effective or alert.expires:
        lines.append(f"In effect {alert.effective or '?'} to {alert.expires or '?'}.")
    if alert.instruction:
        lines.append("")
        lines.append("Instructions: " + alert.instruction)
    if alert.description:
        lines.append("")
        lines.append(alert.description)
    credit = getattr(alert, "credit", "")
    if credit:
        lines.append("")
        lines.append(credit)
    elif alert.sender_name:
        lines.append("")
        lines.append(f"Issued by {alert.sender_name}.")
    return "\n".join(lines)


#: An empty Weather Center (FUX-09): its own Add Location button's key, and
#: what finding a place needs.
NO_LOCATIONS = first_task_line(
    "No weather location yet.",
    (
        NextAction(
            "Add Location",
            does=(
                "finds a place anywhere in the world by ZIP code, city or address, "
                "over the internet, and its Suggest My Location button offers the town "
                "your internet connection is in"
            ),
            key="Alt+A",
        ),
    ),
)


# -- FUX-13: when this reading was checked, and what a failed refresh leaves ----


def local_time_line(settings: Any, report: Any, place: str, checked: object) -> str:
    """The "Right now it is ..." line, saying when the reading on screen was checked.

    *checked* is when the report was fetched. It used to be left out, so the line
    said "checked just now" also when the same report was drawn again later.
    """
    if not (settings.show_local_time and report.time_zone):
        return ""
    from datetime import UTC, datetime

    from quill.core.weather import render

    return render.time_summary(datetime.now(UTC), report.time_zone, place=place, checked=checked)


def failed_status(error: object, *, checked: object, shown_place: str, place: str) -> str:
    """A refresh that failed: why, what the window still shows and from when, and Refresh.

    The lists keep the last report; this says it is not current, and, when it is
    for another place than the one chosen, which place it is for.
    """
    said = f"Could not load weather for {place}: {str(error).rstrip('.')}."
    if shown_place:
        when = ""
        if isinstance(checked, datetime):
            when = f", checked at {checked.astimezone().strftime('%I:%M %p').lstrip('0')}"
        whose = "" if shown_place == place else f" for {shown_place}"
        said += f" Still showing the earlier reading{whose}{when}."
    return f"{said} Refresh (Alt+R) tries again."


def failed_report_status(result: object, *, checked: object, shown_place: str, place: str) -> str:
    """A worker failure or unusable answer, worded like any failed refresh."""
    error = (
        result
        if isinstance(result, BaseException)
        else RuntimeError("The weather service returned no report.")
    )
    return failed_status(error, checked=checked, shown_place=shown_place, place=place)


def status_line(
    report: Any,
    *,
    checked: object = None,
    sources: list[str] | None = None,
    station_shown: bool = False,
) -> str:
    """The source line under the Weather Center: where this report came from.

    *sources* is every provider whose figures are on screen
    (``report_text.shown_sources``); the line is then sentences, because JAWS
    reads " -- " as "dash dash" or runs the fields together, depending on its
    punctuation level. *station_shown* drops the station, which the screen
    already names. Without *sources*: the forecast's provider, as before.
    """
    if sources:
        bits = [source_label(sources)]
        if report.forecast_zone:
            bits.append(f"Zone {report.forecast_zone}")
        if report.current and report.current.station_id and not station_shown:
            bits.append(f"Observed at {report.current.station_id}")
        when = getattr(report, "retrieved_at", "")
        if not when and isinstance(checked, datetime):
            when = checked.isoformat()
        label = render.friendly_datetime(when, getattr(report, "time_zone", "")) if when else ""
        if label:
            bits.append(f"Checked {label}")
        bits.extend(report.notes)
        return " ".join(f"{bit.rstrip('.')}." for bit in bits if bit)
    bits = [
        f"Source: National Weather Service office {report.office}"
        if report.office
        else "Source: Open-Meteo forecast"
    ]
    if report.forecast_zone:
        bits.append(f"zone {report.forecast_zone}")
    if report.current and report.current.station_id:
        bits.append(f"observed at {report.current.station_id}")
    when = getattr(report, "retrieved_at", "")
    if not when and isinstance(checked, datetime):
        when = checked.isoformat()
    if when:
        label = render.friendly_datetime(when, getattr(report, "time_zone", ""))
        if label:
            bits.append(f"Checked {label}")
    bits.extend(report.notes)
    return " -- ".join(bits)


def current_conditions_text(place: str, report: Any, settings: Any, checked: Any) -> str:
    """Compose the Weather Center's current conditions in Sentence mode."""
    local_time = local_time_line(settings, report, place, checked)
    lead = f"{local_time} " if local_time else ""
    extra = "".join(f" {line}" for line in report.extras)
    current = report.current
    if current is None:
        return f"Weather for {place}. {lead}Current conditions are unavailable right now.{extra}"

    today = report.daily[0] if report.daily else None
    block = render.current_conditions_block(current, today, settings, report.air_quality)
    observed = (
        render.friendly_datetime(current.observed_at, report.time_zone)
        if current.observed_at
        else ""
    )
    source = render.observation_source_line(
        current,
        settings,
        now=checked if isinstance(checked, datetime) else None,
        observed_when=observed,
    )
    return f"Weather for {place}. {lead}{block} {source}{extra}"
