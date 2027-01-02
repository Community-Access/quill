"""On-demand weather reports that share the Weather home reading pane."""

from __future__ import annotations

import os
from importlib.util import find_spec
from typing import Any

_HAZARDS = {
    "recent_rain": ("Recent Rain", "rain_recent"),
    "flood_risk": ("Flood Risk", "flood_risk"),
    "storms_nearby": ("Storms Nearby", "storms_nearby"),
    "lightning": ("Lightning Nearby", "lightning_nearby"),
}


def views() -> tuple[tuple[str, str], ...]:
    return tuple(
        (key, title)
        for key, (title, module) in _HAZARDS.items()
        if find_spec(f"quill.core.weather.{module}") is not None
        and (
            key != "lightning"
            or (
                os.environ.get("QUILL_WEATHER_EXPERIMENTAL_LIGHTNING") == "1"
                and find_spec("netCDF4") is not None
            )
        )
    )


def is_hazard(view: str) -> bool:
    return view in _HAZARDS


def _fetch(host: Any, key: str, place: Any) -> Any:
    safe = host._safe_mode
    if key == "recent_rain":
        from quill.core.weather.cocorahs import nearby_gauge_report
        from quill.core.weather.rain_recent import recent_rain

        inches = host._home_settings().temperature_unit != "C"
        report = host._home_result
        time_zone = report.time_zone if report is not None else ""

        # The task manager calls every task with cancellation_token=,
        # operation_id= and progress_callback=. Weather 3.2.1 shipped this as
        # ``def fetch()``, so every Recent Rain request raised TypeError before
        # it asked NOAA anything, and every place read "unavailable".
        def fetch(**_kwargs: Any) -> tuple[str, str]:
            summary, details = recent_rain(
                place, safe_mode=safe, inches=inches, time_zone=time_zone
            )
            try:
                gauges = nearby_gauge_report(
                    place, safe_mode=safe, inches=inches, time_zone=time_zone
                )
            except Exception:  # noqa: BLE001 - the NOAA estimate still stands
                gauges = ""
            if gauges:
                return f"{summary}\n\n{gauges}", f"{details}\n\n{gauges}"
            return summary, details

        return fetch
    if key == "storms_nearby":
        from quill.core.weather.storms_nearby import storms_nearby_report

        return lambda **_kwargs: storms_nearby_report(place, safe_mode=safe)
    if key == "lightning":
        from quill.core.weather.lightning_nearby import lightning_report

        return lambda **_kwargs: lightning_report(place, safe_mode=safe)
    from quill.core.weather.flood_risk import flood_report

    data_dir = host._weather_data_dir()
    return lambda **_kwargs: flood_report(place, safe_mode=safe, data_dir=data_dir)


def failure_text(title: str, place: str, error: BaseException) -> str:
    """A fetch that could not finish: unavailable, and why when that is known."""
    from quill.core.weather._http import HTTP_ERRORS

    if isinstance(error, TimeoutError):
        why = "The weather service took too long to answer."
    elif isinstance(error, HTTP_ERRORS):
        why = "The weather service could not be reached."
    else:
        why = "Something went wrong while getting it."
    return f"{title} is unavailable for {place}. {why} Try again with Refresh (F5)."


def select(host: Any, key: str, *, force: bool = False) -> None:
    import wx

    from quill.ui.weather import home_views

    place = host._home_location()
    if place is None:
        return
    title = _HAZARDS[key][0]
    if host._safe_mode:
        host._home_set_text(f"{title} is unavailable in Safe Mode.", place_id=place.id)
        return
    if host._home_result is None or host._home_result.location.id != place.id:
        home_views.update_alert_button(host, [])
    request = (key, place.id)
    if host._home_hazard_pending == request and not force:
        return
    host._home_hazard_generation += 1
    generation = host._home_hazard_generation
    host._home_hazard_pending = request
    host._home_set_text(
        f"Getting {title.lower()} for {place.label}...",
        place_id=place.id,
        is_report=True,
        reset_caret=True,
    )

    def landed(result: Any) -> None:
        shown = host._home_location()
        if (
            generation != host._home_hazard_generation
            or shown is None
            or shown.id != place.id
            or home_views.selected_view(host) != key
            or host._safe_mode
        ):
            return
        host._home_hazard_pending = None
        if isinstance(result, tuple) and len(result) == 2:
            text, details = result
            host._home_rain_details_text = details
        else:
            text = str(result)
            host._home_rain_details_text = text
        host._home_set_text(text, place_id=place.id, is_report=True, reset_caret=True)

    def failed(_op: str, error: BaseException) -> None:
        wx.CallAfter(landed, failure_text(title, place.label, error))

    try:
        host._task_manager.submit(
            f"weather-{key}",
            _fetch(host, key, place),
            on_success=lambda _op, text: wx.CallAfter(landed, text),
            on_failure=failed,
        )
    except (RuntimeError, ImportError) as error:
        failed(f"weather-{key}", error)


def open_view(host: Any, key: str) -> None:
    """Weather > Recent Rain and its neighbours, and their palette rows."""
    from quill.ui.weather import home_views

    if host._home_location() is None:
        host._focus_initial_control()
        return
    host._home_view.SetSelection([name for name, _ in host._home_views].index(key))
    home_views.select_view(host)
    host._home_report.SetFocus()


def append_menu(host: Any, menu_bar: Any) -> None:
    """The menu selects the same view and reading pane as Show weather."""
    import wx

    index = menu_bar.FindMenu("Weather")
    if index == wx.NOT_FOUND:
        return
    choices = views()
    if not choices:
        return
    menu = menu_bar.GetMenu(index)
    menu.AppendSeparator()
    for key, title in choices:
        item_id = wx.NewIdRef()
        menu.Append(item_id, title)

        def choose(_event: Any, selected: str = key) -> None:
            open_view(host, selected)

        host.frame.Bind(wx.EVT_MENU, choose, id=item_id)
        host._keep_menu_ids(item_id)
