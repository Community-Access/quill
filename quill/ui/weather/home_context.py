"""Context-only NOAA outlooks, with no blocking work in the Weather window."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from typing import Any

_CONTEXTS = {
    "tropical": ("Tropical Systems", "tropical"),
    "coastal": ("Coastal Water Levels", "coastal"),
    "aurora": ("Aurora", "aurora"),
}
_TTL = 600
_Status = tuple[str, str]


def is_contextual(view: str) -> bool:
    return view in _CONTEXTS


def available() -> tuple[tuple[str, str], ...]:
    return tuple(
        (key, title)
        for key, (title, module) in _CONTEXTS.items()
        if find_spec(f"quill.core.weather.{module}") is not None
    )


def _candidate(key: str, place: Any, report: Any) -> bool:
    if key == "tropical":
        from quill.core.weather.tropical import tropical_candidate

        return tropical_candidate(place) or bool(_tropical_alerts(place, report))
    if key == "coastal":
        from quill.core.weather.coastal import coastal_candidate

        return coastal_candidate(place)
    from quill.core.weather.aurora import aurora_candidate

    return aurora_candidate(place)


def _tropical_alerts(place: Any, report: Any) -> list[Any]:
    from quill.core.weather.tropical import is_tropical_alert

    if report is None or report.location.id != place.id:
        return []
    return [alert for alert in report.alerts if is_tropical_alert(alert.event_key or alert.event)]


def _read(key: str, place: Any, report: Any, inches: bool) -> _Status:
    if key == "tropical":
        from quill.core.weather.alert_text import window_text
        from quill.core.weather.tropical import tropical_report

        matching = _tropical_alerts(place, report)
        result = tropical_report(place)
        if matching:
            warnings = "\n\n".join(window_text(alert, place.label) for alert in matching)
            return "relevant", f"Official tropical alerts\n{warnings}\n\n{result.text}"
        return result.state, result.text
    if key == "coastal":
        from quill.core.weather.coastal import coastal_report

        result = coastal_report(place, inches=inches)
        return result.status, result.text
    from quill.core.weather.aurora import aurora_report

    result = aurora_report(place)
    return result.status, result.text


def _unavailable(key: str, place: Any) -> _Status:
    return "unavailable", f"{_CONTEXTS[key][0]} data is unavailable for {place.label}."


def _read_safely(key: str, place: Any, report: Any, inches: bool) -> _Status:
    from quill.core.weather._http import HTTP_ERRORS

    try:
        return _read(key, place, report, inches)
    except HTTP_ERRORS + (ImportError,):
        return _unavailable(key, place)


def init(host: Any, wx: Any) -> None:
    host._home_context_cache = {}
    host._home_context_pending = None
    host._home_context_request = 0
    host._home_view.Bind(wx.EVT_KILL_FOCUS, lambda event: _finish_navigation(host, wx, event))


def _finish_navigation(host: Any, wx: Any, event: Any) -> None:
    event.Skip()
    wx.CallAfter(sync_choices, host)


def _key(host: Any, place: Any) -> tuple[str, bool]:
    return place.id, host._home_settings().temperature_unit != "C"


def sync_choices(host: Any) -> None:
    """Don't change a selector under someone's caret or clear the chosen view."""
    import wx

    from quill.ui.weather import home_hazards, home_views

    if not host._home_view or wx.Window.FindFocus() is host._home_view:
        return
    current = home_views.selected_view(host)
    place = host._home_location()
    ordinary = home_views.VIEWS + home_hazards.views()
    previous = dict(host._home_views)
    results = {} if place is None else host._home_context_cache.get(_key(host, place), (0, {}))[1]
    contextual = tuple(
        (key, title)
        for key, title in available()
        if key == current or results.get(key, ("", ""))[0] == "relevant"
    )
    choices = ordinary + contextual
    if current not in dict(choices) and current in previous and is_contextual(current):
        choices += ((current, previous[current]),)
    if choices != host._home_views:
        host._home_views = choices
        host._home_view.SetItems([label for _, label in choices])
        host._home_view.SetSelection([key for key, _ in choices].index(current))


def probe(host: Any, place: Any, report: Any) -> None:
    """Gather only eligible context off-thread, after ordinary weather is visible."""
    import wx

    if host._safe_mode or not host.frame.IsShown():
        return
    key = _key(host, place)
    old_stamp, _old_results = host._home_context_cache.get(key, (0, {}))
    if (
        old_stamp and time.monotonic() - old_stamp < _TTL
    ) or host._home_context_pending is not None:
        return
    choices = tuple(name for name, _ in available() if _candidate(name, place, report))
    if not choices:
        host._home_context_cache[key] = (time.monotonic(), {})
        sync_choices(host)
        return
    host._home_context_pending = key

    def work(**_kwargs: Any) -> dict[str, _Status]:
        with ThreadPoolExecutor(
            max_workers=len(choices), thread_name_prefix="weather-context"
        ) as pool:
            results = pool.map(lambda name: _read_safely(name, place, report, key[1]), choices)
            return dict(zip(choices, results, strict=True))

    def landed(results: dict[str, _Status]) -> None:
        if not host._home_view:
            return
        host._home_context_pending = None
        cache = host._home_context_cache
        while len(cache) >= 8:
            cache.pop(next(iter(cache)))
        cache[key] = (time.monotonic(), results)
        sync_choices(host)
        shown = host._home_location()
        if shown is not None and shown.id != place.id and host._home_result is not None:
            if host._home_result.location.id == shown.id:
                probe(host, shown, host._home_result)

    def failed(_op: str, _error: BaseException) -> None:
        wx.CallAfter(landed, {name: _unavailable(name, place) for name in choices})

    try:
        host._task_manager.submit(
            "weather-context",
            work,
            on_success=lambda _op, value: wx.CallAfter(landed, value),
            on_failure=failed,
        )
    except RuntimeError as error:
        failed("weather-context", error)


def show(host: Any, view: str, *, explicit: bool = False) -> None:
    """Select a contextual pane, or open a status report when it is hidden."""
    import wx

    from quill.ui.weather import home_views

    place = host._home_location()
    if place is None:
        return
    title = _CONTEXTS[view][0]
    host._home_context_request += 1
    generation = host._home_context_request

    def landed(status: _Status) -> None:
        if not host._home_view:
            return
        shown = host._home_location()
        if (
            generation != host._home_context_request
            or shown is None
            or shown.id != place.id
            or (host._safe_mode and status[0] != "unavailable")
        ):
            return
        if explicit and view not in dict(host._home_views):
            from quill.ui.weather.text_report_dialog import TextReportDialog

            TextReportDialog(
                host.frame,
                intro=f"{title} for {place.label}.",
                text=status[1],
                box_name=title,
                box_help="Read this report with the arrow keys. Press Escape to return.",
                announce_cb=host._announce,
                title=title,
            ).show()
        elif home_views.selected_view(host) == view:
            host._home_set_text(status[1], place_id=place.id, is_report=True, reset_caret=True)

    if host._safe_mode:
        landed(("unavailable", f"{title} is unavailable in Safe Mode."))
        return
    key = _key(host, place)
    stamp, saved = host._home_context_cache.get(key, (0, {}))
    if not explicit and view in saved and time.monotonic() - stamp < _TTL:
        landed(saved[view])
        return
    report = host._home_result
    if explicit and view not in dict(host._home_views):
        host._announce(f"Checking {title.lower()} for {place.label}.")
    else:
        host._home_set_text(
            f"Checking {title.lower()} for {place.label}...",
            place_id=place.id,
            is_report=True,
            reset_caret=True,
        )

    def failed(_op: str, _error: BaseException) -> None:
        wx.CallAfter(landed, _unavailable(view, place))

    try:
        host._task_manager.submit(
            f"weather-context-{view}",
            lambda **_kwargs: _read_safely(view, place, report, key[1]),
            on_success=lambda _op, value: wx.CallAfter(landed, value),
            on_failure=failed,
        )
    except RuntimeError as error:
        failed(view, error)


def menu_choices() -> tuple[tuple[str, str], ...]:
    """(view, title) of each Check row; Tropical Storms has its own, in Forecast Sources."""
    return tuple((key, title) for key, title in available() if key != "tropical")


def append_menu(host: Any, menu_bar: Any) -> None:
    """Explicit menu checks explain unsupported, no event, and unavailable."""
    import wx

    index = menu_bar.FindMenu("Weather")
    choices = menu_choices()
    if index == wx.NOT_FOUND or not choices:
        return
    menu = menu_bar.GetMenu(index)
    menu.AppendSeparator()
    for key, title in choices:
        item_id = wx.NewIdRef()
        menu.Append(item_id, f"Check {title}")

        def choose(_event: Any, view: str = key) -> None:
            choose_context(host, view)

        host.frame.Bind(wx.EVT_MENU, choose, id=item_id)
        host._keep_menu_ids(item_id)


def choose_context(host: Any, view: str) -> None:
    from quill.ui.weather import home_views

    if not host.frame.IsShown() or host.frame.IsIconized():
        host._restore_from_tray()
    if host._home_location() is None:
        host._focus_initial_control()
        return
    keys = [name for name, _ in host._home_views]
    if view in keys:
        host._home_view.SetSelection(keys.index(view))
        home_views.select_view(host)
        host._home_report.SetFocus()
    else:
        show(host, view, explicit=True)
