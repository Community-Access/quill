"""QUILL Weather's native main-window view selector and separate alert access."""

from __future__ import annotations

from typing import Any

from quill.ui.accessible_names import set_accessible_name
from quill.ui.weather import home_context, home_hazards, report_text

VIEWS = (
    ("current", "Current conditions"),
    ("forecast", "Forecast periods"),
    ("hourly", "Hourly forecast"),
    ("daily", "Daily outlook"),
    ("next_hour", "Next hour"),
)


def build(host: Any, panel: Any, root: Any, wx: Any) -> None:
    row = wx.BoxSizer(wx.HORIZONTAL)
    host._home_view_label = wx.StaticText(panel, label="&Show weather:")
    row.Add(host._home_view_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
    host._home_views = VIEWS + home_hazards.views()
    host._home_view = wx.Choice(panel, choices=[label for _, label in host._home_views])
    set_accessible_name(host._home_view, "Show weather")
    host._home_view.SetHelpText(
        "Choose which forecast the weather details below show. Arrow to a view, "
        "then Tab to the weather details. Tab past Active alerts if it is present."
    )
    host._home_view.SetSelection(0)
    home_context.init(host, wx)
    host._home_view.Bind(wx.EVT_CHOICE, lambda _event: select_view(host))
    host._home_next_hour_pending = None
    host._home_next_hour_generation = 0
    host._home_hazard_pending = None
    host._home_hazard_generation = 0
    row.Add(host._home_view, 1, wx.EXPAND)
    root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

    host._home_alert_button = wx.Button(panel, label="Active alerts")
    host._home_alert_button.SetHelpText(
        "Open active alerts in the weather service's own words. Press Escape to return "
        "or Tab past this button to read the weather forecast."
    )
    host._home_alert_button.Bind(wx.EVT_BUTTON, lambda _event: open_alerts(host))
    root.Add(host._home_alert_button, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
    host._home_alert_button.Hide()
    host._home_alert_view = None

    host._home_rain_details_text = ""
    rain_row = wx.BoxSizer(wx.HORIZONTAL)
    host._home_rain_details_button = wx.Button(panel, label="Rain &Details")
    host._home_rain_details_button.SetHelpText(
        "Open source, coordinate, timestamp, unit and raster details for Recent Rain."
    )
    host._home_rain_details_button.Bind(wx.EVT_BUTTON, lambda _event: open_rain_details(host))
    rain_row.Add(host._home_rain_details_button, 0, wx.RIGHT, 6)
    host._home_copy_rain_button = wx.Button(panel, label="&Copy Rain Details")
    host._home_copy_rain_button.SetHelpText(
        "Copy the Recent Rain summary and source details to the clipboard."
    )
    host._home_copy_rain_button.Bind(wx.EVT_BUTTON, lambda _event: copy_rain_details(host))
    rain_row.Add(host._home_copy_rain_button, 0)
    host._home_rain_details_button.Hide()
    host._home_copy_rain_button.Hide()
    root.Add(rain_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)


def _place_alerts(host: Any) -> list[Any]:
    from quill.core.weather import render as weather_render

    report = host._home_result
    place = host._home_location()
    if report is None or place is None or report.location.id != place.id:
        return []
    return weather_render.filtered_alerts(report, host._home_settings())


def update_alert_button(host: Any, alerts: list[Any]) -> None:
    import wx

    button = host._home_alert_button
    prev = button.IsShown()
    if alerts:
        count = len(alerts)
        noun = "alert" if count == 1 else "alerts"
        label = f"{count} active {noun}: {alerts[0].event}"
        changed = button.GetLabel() != label
        if changed:
            button.SetLabel(label)
            button.InvalidateBestSize()
        button.Show()
    else:
        if prev and wx.Window.FindFocus() is button:
            host._home_report.SetFocus()
        button.Hide()
        changed = False
    if prev != bool(alerts) or changed:
        button.GetParent().Layout()


def record_alert_revision(host: Any, result: Any) -> None:
    """Compare consecutive successful reports for the same selected place."""
    from quill.core.weather.alert_revisions import summarize_revisions

    previous = host._home_revision_previous
    host._home_revision_previous = result
    if (
        previous is None
        or previous.location.id != result.location.id
        or report_text.alert_status_problem(previous)
        or report_text.alert_status_problem(result)
    ):
        return
    result.alert_revision_summaries = {
        alert.id: previous.alert_revision_summaries[alert.id]
        for alert in result.alerts
        if alert.id in previous.alert_revision_summaries
    }
    result.alert_revision_summaries.update(
        summarize_revisions(previous.alerts, result.alerts, result.time_zone)
    )


def render(host: Any, *, reset_caret: bool = False) -> None:
    place, report = host._home_location(), host._home_result
    if report is None or place is None or report.location.id != place.id or host._safe_mode:
        return
    settings = host._home_settings()
    alerts = _place_alerts(host)
    host._home_alert_ids = tuple(alert.id for alert in alerts)
    update_alert_button(host, alerts)
    update_rain_buttons(host)
    view = selected_view(host)
    if view == "next_hour":
        render_next_hour(host, place, settings, fetch_if_needed=False)
    elif not (home_hazards.is_hazard(view) or home_context.is_contextual(view)):
        text = report_text.compose_view(place.label, report, settings, view, host._home_checked)
        host._home_set_text(text, place_id=place.id, is_report=True, reset_caret=reset_caret)
    refresh_status = getattr(host, "_refresh_weather_status_cells", None)
    if callable(refresh_status):
        refresh_status()
    home_context.probe(host, place, report)


def selected_view(host: Any) -> str:
    index = host._home_view.GetSelection()
    choices = getattr(host, "_home_views", VIEWS)
    return choices[index if 0 <= index < len(choices) else 0][0]


def select_view(host: Any) -> None:
    host._home_next_hour_generation += 1
    host._home_next_hour_pending = None
    host._home_hazard_generation += 1
    host._home_hazard_pending = None
    host._home_context_request += 1
    place = host._home_location()
    view = selected_view(host)
    if home_hazards.is_hazard(view) and place is not None:
        home_hazards.select(host, view)
    elif home_context.is_contextual(view) and place is not None:
        home_context.show(host, view)
    elif view == "next_hour" and place is not None:
        render_next_hour(host, place, host._home_settings(), reset_caret=True)
    else:
        host._home_redraw(reset_caret=True)
    update_rain_buttons(host)


def update_rain_buttons(host: Any) -> None:
    visible = selected_view(host) == "recent_rain"
    details_button = getattr(host, "_home_rain_details_button", None)
    copy_button = getattr(host, "_home_copy_rain_button", None)
    if details_button is not None:
        details_button.Show(visible)
    if copy_button is not None:
        copy_button.Show(visible)
    panel = getattr(details_button, "GetParent", lambda: None)()
    if panel is not None:
        panel.Layout()


def copy_rain_details(host: Any) -> None:
    from quill.ui.say_commands import set_clipboard_text

    text = getattr(host, "_home_rain_details_text", "")
    if not text:
        text = host._home_report.GetValue()
    if set_clipboard_text(text):
        host._announce("Rain details copied to the clipboard.")
    else:
        host._announce("Could not copy. The clipboard is in use by another program. Try again.")
    host._home_copy_rain_button.SetFocus()


def open_rain_details(host: Any) -> None:
    from datetime import UTC, datetime, timedelta
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    import wx

    place = host._home_location()
    if place is None:
        host._announce("No weather location is selected.")
        return
    from quill.core.weather.cocorahs import GAUGE_HEADING
    from quill.ui.weather.rain_details_dialog import RainDetailsDialog

    report = host._home_result
    time_zone = report.time_zone if report is not None else ""
    details = getattr(host, "_home_rain_details_text", "") or host._home_report.GetValue()
    # The home fetch already obtained the daily gauges. They have independent
    # station-local observation times, not the selected NOAA 24-hour window.
    _noaa, marker, gauge_lines = details.partition(f"\n\n{GAUGE_HEADING}\n")
    gauge_snapshot = GAUGE_HEADING + "\n" + gauge_lines if marker else ""
    holder: list[Any] = []

    def on_end_selected(hour: int | None) -> str:
        if hour is None:
            end = None
        else:
            try:
                zone = ZoneInfo(time_zone) if time_zone else UTC
            except ZoneInfoNotFoundError:
                zone = UTC
            now = datetime.now(zone)
            local_end = now.replace(hour=hour, minute=0, second=0, microsecond=0)
            if local_end > now - timedelta(hours=2):
                # Pass 2 is published about two hours after its window ends, so
                # a window ending later than that today means yesterday's.
                local_end -= timedelta(days=1)
            end = local_end.astimezone(UTC)
        from quill.core.weather.rain_recent import recent_rain_details

        inches = host._home_settings().temperature_unit != "C"

        # Called with the task manager's keyword arguments (see home_hazards).
        def fetch(**_kwargs: Any) -> str:
            return recent_rain_details(
                place,
                safe_mode=host._safe_mode,
                inches=inches,
                time_zone=time_zone,
                end_utc=end,
            )

        def landed(text: str) -> None:
            if holder:
                dialog = holder[0]
                if gauge_snapshot:
                    text += (
                        "\n\nDaily gauge snapshot from the home view; its observation times "
                        "are independent of the selected NOAA window.\n" + gauge_snapshot
                    )
                dialog.set_details(text)

        try:
            host._task_manager.submit(
                "weather-rain-details-end",
                fetch,
                on_success=lambda _op, text: wx.CallAfter(landed, text),
                on_failure=lambda _op, _error: wx.CallAfter(
                    landed, "Rain details could not be retrieved."
                ),
            )
        except RuntimeError as error:
            return f"Rain details could not be retrieved: {error}"
        return ""

    dialog = RainDetailsDialog(
        host.frame,
        title="Recent Rain Details",
        details=details,
        announce=host._announce,
        on_end_selected=on_end_selected,
    )
    holder.append(dialog)
    try:
        dialog.show()
    finally:
        holder.clear()
        dialog.destroy()


def render_next_hour(
    host: Any,
    place: Any,
    settings: Any,
    *,
    force: bool = False,
    fetch_if_needed: bool = True,
    reset_caret: bool = False,
) -> None:
    import time

    import wx

    from quill.core.weather import next_hour

    inches = settings.temperature_unit != "C"
    now = int(time.time())
    report = host._home_result
    if report is None or report.location.id != place.id:
        update_alert_button(host, [])
    if host._safe_mode:
        host._home_set_text(
            "Next-hour precipitation is unavailable in Safe Mode.", place_id=place.id
        )
        return
    if not force and report is not None and report.location.id == place.id:
        age = now - report.next_hour_checked
        window = next_hour.forecast_window(report.next_hour_grid, now) if 0 <= age <= 300 else None
        if window is not None:
            host._home_next_hour_generation += 1
            host._home_next_hour_pending = None
            text = next_hour.describe_precipitation(
                window,
                place.label,
                now,
                inches=inches,
                fetched=int(report.next_hour_checked),
                time_zone=report.time_zone,
            )
            host._home_set_text(text, place_id=place.id, is_report=True, reset_caret=reset_caret)
            return
    if not fetch_if_needed or not force and host._home_next_hour_pending == (place.id, inches):
        return
    host._home_next_hour_generation += 1
    generation = host._home_next_hour_generation
    host._home_next_hour_pending = (place.id, inches)
    host._home_set_text(
        f"Getting next-hour precipitation for {place.label}...",
        place_id=place.id,
        is_report=True,
        reset_caret=reset_caret,
    )

    def landed(text: str) -> None:
        shown = host._home_location()
        if (
            generation != host._home_next_hour_generation
            or shown is None
            or shown.id != place.id
            or selected_view(host) != "next_hour"
            or host._safe_mode
        ):
            return
        host._home_next_hour_pending = None
        host._home_set_text(text, place_id=place.id, is_report=True)

    # The place's own zone when the regular report already knows it; otherwise
    # next_hour_report takes the zone Open-Meteo gives for the point.
    zone = report.time_zone if report is not None and report.location.id == place.id else ""

    def work(**_kwargs: Any) -> str:
        return next_hour.next_hour_report(place, safe_mode=False, inches=inches, time_zone=zone)

    def failed(_op: str, _error: BaseException) -> None:
        wx.CallAfter(landed, "The short-range precipitation forecast is unavailable.")

    try:
        host._task_manager.submit(
            "weather-next-hour",
            work,
            on_success=lambda _op, text: wx.CallAfter(landed, text),
            on_failure=failed,
        )
    except RuntimeError as error:
        failed("weather-next-hour", error)


def open_alerts(host: Any) -> None:
    import wx

    from quill.core.weather.nws_pathcasts import official_timing
    from quill.ui.weather.alert_window import WeatherAlertWindow

    place, report = host._home_location(), host._home_result
    if host._safe_mode:
        host._announce("Active alerts are unavailable in Safe Mode.")
        return
    alerts = _place_alerts(host)
    if not alerts:
        if place is None or report is None or report.location.id != place.id:
            host._announce("Active alerts have not been checked for this place.")
        else:
            host._announce(
                report_text.alert_status_problem(report) or "No active alerts in this view."
            )
        return
    if host._home_alert_view is not None and host._home_alert_view.alive:
        if host._home_alert_view_place == place.id and [
            page.alert.id for page in host._home_alert_view.pages
        ] == [alert.id for alert in alerts]:
            host._home_alert_view.present()
            return
        host._home_alert_view.close()
    previous_focus = wx.Window.FindFocus()

    def restore() -> None:
        host._home_alert_view = None
        if not host.frame.IsShown():
            return
        host.frame.Raise()
        if previous_focus is host._home_alert_button and host._home_alert_button.IsShown():
            host._home_alert_button.SetFocus()
        elif previous_focus is host._home_view:
            host._home_view.SetFocus()
        else:
            host._home_report.SetFocus()

    window = WeatherAlertWindow(wx, announce=host._announce, on_closed=restore, owner=host.frame)
    host._home_alert_view = window
    host._home_alert_view_place = place.id
    summaries = dict(report.alert_revision_summaries)
    if not report_text.alert_status_problem(report):
        for alert in alerts:
            timing = official_timing(alert, place)
            if timing:
                summaries[alert.id] = "\n\n".join(filter(None, (summaries.get(alert.id), timing)))
    window.add(alerts, place.label, summaries=summaries)
    window.present()
