"""On-demand NOAA Weather Radio report and optional external listening."""

from __future__ import annotations

from typing import Any

from quill.core.safe_url import open_external_url
from quill.core.weather.weather_radio import RadioReport, Stream, lookup


def append_menu(host: Any, menu_bar: Any) -> None:
    import wx

    index = menu_bar.FindMenu("Weather")
    # Customize Features can turn NOAA Weather Radio off: all three rows go.
    if index == wx.NOT_FOUND or not host._weather_area_enabled("noaa_radio"):
        return
    item_id = wx.NewIdRef()
    menu_bar.GetMenu(index).Append(item_id, "NOAA Weather Radio...")
    host.frame.Bind(wx.EVT_MENU, lambda _event: show(host), id=item_id)
    host._keep_menu_ids(item_id)


def _listen(host: Any, streams: tuple[Stream, ...]) -> None:
    import wx

    if host._safe_mode:
        return
    stream = streams[0]
    if len(streams) > 1:
        picker = wx.SingleChoiceDialog(
            host.frame,
            "Choose a GWES stream to open in your browser.",
            "Listen on GWES",
            [option.label for option in streams],
        )
        try:
            if picker.ShowModal() != wx.ID_OK:
                return
            selected = picker.GetSelection()
            if not 0 <= selected < len(streams):
                return
            stream = streams[selected]
        finally:
            picker.Destroy()
    if not open_external_url(stream.url):
        host._announce("Could not open the GWES stream in your browser.")


def show(host: Any) -> None:
    import wx

    from quill.ui.weather.text_report_dialog import TextReportDialog

    place = host._home_location()
    if place is None:
        host._announce("Choose a weather location first.")
        host._focus_initial_control()
        return
    pending = getattr(host, "_home_weather_radio_pending", None)
    if pending is not None and pending[1] == place:
        return
    token = object()
    host._home_weather_radio_pending = token, place

    def landed(result: RadioReport) -> None:
        current = getattr(host, "_home_weather_radio_pending", None)
        if current is None or current[0] is not token:
            return
        host._home_weather_radio_pending = None
        if not host.frame or host._home_location() != place:
            return
        if host._safe_mode:
            result = RadioReport("NOAA Weather Radio is unavailable in Safe Mode.")
        TextReportDialog(
            host.frame,
            intro=f"NOAA Weather Radio for {place.label}.",
            text=result.text,
            box_name="Weather radio stations",
            box_help="Read the station list with the arrow keys. Press Escape to return.",
            credits="National Weather Service county coverage and GWES WeatherRadio.",
            announce_cb=host._announce,
            title="NOAA Weather Radio",
            action=(
                ("&Listen on GWES...", lambda: _listen(host, result.streams))
                if result.streams
                else None
            ),
        ).show()

    if host._safe_mode:
        landed(RadioReport("NOAA Weather Radio is unavailable in Safe Mode."))
        return
    host._announce(f"Checking NOAA Weather Radio for {place.label}.")

    def failed(_op: str, _error: BaseException) -> None:
        result = RadioReport(f"NOAA Weather Radio coverage data is unavailable for {place.label}.")
        wx.CallAfter(landed, result)

    try:
        host._task_manager.submit(
            "weather-radio-stations",
            lambda **_kwargs: lookup(place),
            on_success=lambda _op, result: wx.CallAfter(landed, result),
            on_failure=failed,
        )
    except RuntimeError as error:
        failed("weather-radio-stations", error)
