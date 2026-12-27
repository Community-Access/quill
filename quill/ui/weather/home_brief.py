"""An on-demand summary of the selected place's cached weather."""

from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

from quill.core.weather import next_hour, render
from quill.ui.weather.report_text import alert_status_problem


def compose(label: str, report: Any, settings: Any, *, now: int, stale: bool = False) -> str:
    """Use only matching cached data; never imply that unchecked means clear."""
    if report is None or stale:
        reason = "The saved report is out of date." if stale else "Weather has not been checked."
        return (
            f"Weather Brief for {label}.\n{reason}\n"
            "Current conditions, next-hour precipitation and active alerts are unavailable. "
            "Close this window and press F5 to refresh."
        )
    alerts = render.filtered_alerts(report, settings)
    problem = alert_status_problem(report)
    if alerts:
        count = len(alerts)
        count_label = "1 active alert" if count == 1 else f"{count} active alerts"
        alerts_line = f"{count_label}: {alerts[0].event}. Read the full text under Active Alerts."
        if problem:
            alerts_line = f"{alerts_line} {problem}"
    elif problem:
        alerts_line = problem
    elif report.alerts:
        alerts_line = "No active alerts match your alert settings."
    else:
        alerts_line = "No active alerts in the latest check for this place."
    current = (
        render.current_conditions_line(report.current, settings).rstrip(".") + "."
        if report.current is not None
        else "Current conditions are unavailable."
    )
    if report.current is not None:
        current += " " + render.observation_source_line(
            report.current, settings, now=datetime.fromtimestamp(now, UTC)
        )
    checked = report.next_hour_checked
    window = (
        next_hour.forecast_window(report.next_hour_grid, now) if 0 <= now - checked <= 300 else None
    )
    precipitation = (
        next_hour.describe_precipitation(
            window,
            label,
            now,
            inches=settings.temperature_unit != "C",
            fetched=int(checked),
            time_zone=str(getattr(report, "time_zone", "") or ""),
        )
        if window is not None
        else "A current next-hour precipitation forecast is unavailable."
    )
    return f"Weather Brief for {label}.\n\n{alerts_line}\n\n{current}\n\n{precipitation}"


def open_brief(host: Any) -> None:
    """Show a snapshot on demand; automatic refresh never opens this dialog."""
    from quill.ui.weather.text_report_dialog import TextReportDialog

    if host._safe_mode:
        host._announce("Weather Brief is unavailable in Safe Mode.")
        return
    place = host._home_location()
    if place is None:
        host._announce("Choose a weather location first.")
        host._focus_initial_control()
        return
    report = host._home_result
    if report is not None and report.location.id != place.id:
        report = None
    text = compose(
        place.label,
        report,
        host._home_settings(),
        now=int(time.time()),
        stale=report is not None and host._home_stale(),
    )
    TextReportDialog(
        host.frame,
        title="Weather Brief",
        intro="Current conditions, next-hour precipitation, and active alerts.",
        text=text,
        box_name="Weather Brief report",
        box_help="Read with the arrow keys. Escape returns to the weather window.",
        announce_cb=host._announce,
    ).show()


def append_menu(host: Any, menu_bar: Any) -> None:
    import wx

    index = menu_bar.FindMenu("Weather")
    if index == wx.NOT_FOUND:
        return
    item_id = wx.NewIdRef()
    menu_bar.GetMenu(index).Append(item_id, "Weather &Brief...\tCtrl+Shift+B")
    host.frame.Bind(wx.EVT_MENU, lambda _event: open_brief(host), id=item_id)
    host._keep_menu_ids(item_id)
