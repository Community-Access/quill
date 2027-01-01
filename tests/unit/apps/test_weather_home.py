"""Quill Weather's home screen, Places menu, startup view, and the user's reports.

Behavioural: each test drives the real ``WeatherAppFrame`` (never shown, never
modal) and asserts what a listener would hear or find -- a fetch submitted off
the UI thread, one short headline, the report text replaced, the primary place
left alone, every menu item wired to something.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.weather import locations as loc_store  # noqa: E402
from quill.core.weather import settings as settings_mod  # noqa: E402
from quill.core.weather.models import (  # noqa: E402
    CurrentConditions,
    ForecastPeriod,
    WeatherAlert,
    WeatherLocation,
    WeatherReport,
)


class _Jobs:
    """A task manager that keeps each job for the test to finish by hand."""

    def __init__(self) -> None:
        self.jobs: list[dict[str, Any]] = []

    def submit(self, name: str, work: Any, **kwargs: Any) -> None:
        self.jobs.append({"name": name, "work": work, **kwargs})

    def shutdown(self, wait: bool = False) -> None:
        pass


def _places(data_dir, *names: str) -> list[WeatherLocation]:
    store = loc_store.WeatherLocationStore()
    for number, name in enumerate(names):
        store.add(WeatherLocation(display_name=name, latitude=30.0 + number, longitude=-100.0))
    loc_store.save_locations(data_dir, store)
    return store.locations


def _report(location: WeatherLocation, *, alerts: int = 0, temp: float = 70.0) -> WeatherReport:
    return WeatherReport(
        location=location,
        current=CurrentConditions(temperature_f=temp, text_description="Sunny"),
        periods=[
            ForecastPeriod(
                name="Tonight",
                temperature=55,
                temperature_unit="F",
                short_forecast="Clear",
                detailed_forecast="Clear, with a low around 55.",
            )
        ],
        alerts=[
            WeatherAlert(
                id=f"a{n}",
                event="Flood Warning",
                headline="Flood Warning issued",
                severity="Severe",
                urgency="Immediate",
                certainty="Likely",
            )
            for n in range(alerts)
        ],
    )


@pytest.fixture
def home(tmp_path, monkeypatch, wx_session_app, wx_call_after):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    wx_call_after(lambda fn, *a, **k: fn(*a, **k))  # run hand-offs inline
    _places(tmp_path, "Tucson", "Denver", "Boise")
    from quill.apps.weather import WeatherAppFrame

    # Built in Safe Mode so nothing at startup reaches the network, then let go.
    frame = WeatherAppFrame(safe_mode=True)
    jobs = _Jobs()
    frame._task_manager = jobs
    frame._safe_mode = False
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    frame.frame.IsShown = lambda: True  # type: ignore[method-assign]
    frame.said = said
    frame.jobs = jobs
    frame.data_dir = tmp_path
    try:
        yield frame
    finally:
        from quill.core.weather import monitor

        frame.stop_weather_monitoring(announce=False, persist=False)
        frame._home_auto.stop()
        timer = getattr(frame, "_ipc_timer", None)
        if timer is not None:
            timer.Stop()
        frame._remove_tray_icon()
        del monitor
        if frame.frame:
            frame.frame.Destroy()


def _land(home, report: object) -> None:
    job = home.jobs.jobs[-1]
    job["on_success"]("op", report)


# -- the home screen ------------------------------------------------------------


def test_home_opens_on_the_primary_place_with_a_location_box_and_report(home) -> None:
    assert home._home_choice.GetStringSelection() == "Tucson"
    assert [home._home_choice.GetString(i) for i in range(3)] == ["Tucson", "Denver", "Boise"]
    assert home._home_report.IsShown()
    assert home._home_report.HasFlag(wx.TE_READONLY) and home._home_report.IsMultiLine()
    # The verbs left the window for the menu bar.
    for gone in ("_open_center_btn", "_toggle_monitor_btn", "_add_location_btn"):
        assert not hasattr(home, gone)


def test_switching_place_fetches_off_thread_and_says_only_the_headline(home) -> None:
    places = home._home_places
    home._home_choice.SetSelection(1)
    home._home_on_choice()  # what arrowing in the Location box does
    assert home.jobs.jobs[-1]["name"] == "weather-home"
    assert home.said == []  # the reader already said "Denver"; nothing on top of it
    assert "Getting weather for Denver" in home._home_report.GetValue()
    _land(home, _report(places[1], alerts=1))
    text = home._home_report.GetValue()
    assert text.startswith("Weather for Denver.")
    assert "Active alerts:" not in text and "Current conditions:" in text
    assert "Tonight:" not in text
    assert home._home_alert_button.GetLabel() == "1 active alert: Flood Warning"
    home._home_view.SetSelection(1)
    home._home_redraw(reset_caret=True)
    assert "Forecast:\nForecast from Open-Meteo, for this location.\n\nTonight: 55" in (
        home._home_report.GetValue()
    )
    assert home.said == ["Denver: 70 degrees Fahrenheit, sunny. 1 alert, Flood Warning."]


def test_the_newest_request_wins(home) -> None:
    places = home._home_places
    home._home_choice.SetSelection(1)
    home._home_on_choice()
    slow = home.jobs.jobs[-1]
    home._home_choice.SetSelection(2)
    home._home_on_choice()
    _land(home, _report(places[2]))
    slow["on_success"]("op", _report(places[1]))  # Denver's answer, arriving late
    assert home._home_report.GetValue().startswith("Weather for Boise.")


def test_next_place_from_anywhere_says_the_place_and_wraps(home) -> None:
    home.home_next_place(-1)  # from Tucson, back round to Boise
    assert home._home_choice.GetStringSelection() == "Boise"
    assert home.said == ["Getting weather for Boise."]
    home.home_show_place(0)
    assert home._home_choice.GetStringSelection() == "Tucson"
    home.home_show_place(7)
    assert home.said[-1] == "There is no place 8."


def test_viewing_a_place_never_moves_the_primary_but_the_command_does(home) -> None:
    home.home_show_place(2)
    assert loc_store.load_locations(home.data_dir).primary().label == "Tucson"
    home.home_make_primary()
    assert loc_store.load_locations(home.data_dir).primary().label == "Boise"
    assert home.said[-1] == "Boise is now your primary place. Quick Weather follows it."
    home.home_make_primary()
    assert home.said[-1] == "Boise is already your primary place."


def test_a_failed_fetch_says_why_and_names_f5(home) -> None:
    from quill.core.weather import nws

    home.home_refresh(say_place=False)
    _land(home, nws.WeatherError("The service is down"))
    assert home.said[-1].startswith("Could not load weather for Tucson: The service is down.")
    assert home.said[-1].endswith("Refresh (F5) tries again.")
    home.home_refresh(say_place=False)
    home.jobs.jobs[-1]["on_failure"]("op", RuntimeError("boom"))  # not a WeatherError
    assert "Could not load weather for Tucson: boom." in home.said[-1]


def test_an_automatic_refresh_is_quiet_unless_the_alerts_change(home) -> None:
    place = home._home_places[0]
    home.home_refresh(say_place=False)
    _land(home, _report(place))
    home.said.clear()
    home.home_refresh(automatic=True)
    _land(home, _report(place, temp=72))
    assert home.said == []
    assert "72 degrees" in home._home_report.GetValue()
    home.home_refresh(automatic=True)
    home.frame.IsActive = lambda: True  # type: ignore[method-assign]
    _land(home, _report(place, alerts=2))
    assert home.said == [
        "Tucson: 70 degrees Fahrenheit, sunny. 2 alerts; the most urgent: Flood Warning."
    ]


def test_weather_now_and_active_alerts_have_distinct_destinations(home, monkeypatch) -> None:
    from quill.ui.weather import alert_window

    home.home_refresh(say_place=False)
    _land(home, _report(home._home_places[0], alerts=2))
    expected = []
    returned = []

    class AlertView:
        alive = True

        def __init__(self, _wx, *, on_closed, **_kwargs):
            self.on_closed = on_closed

        def add(self, alerts, place, *, summaries):
            assert summaries == {}
            expected.append(([alert.id for alert in alerts], place))

        def present(self):
            expected.append("opened")

    monkeypatch.setattr(alert_window, "WeatherAlertWindow", AlertView)
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: home._home_alert_button)
    monkeypatch.setattr(home._home_alert_button, "SetFocus", lambda: returned.append("button"))
    monkeypatch.setattr(home._home_report, "SetFocus", lambda: returned.append("report"))
    event = wx.CommandEvent(wx.EVT_BUTTON.typeId, home._home_alert_button.GetId())
    home._home_alert_button.GetEventHandler().ProcessEvent(event)
    assert expected == [(["a0", "a1"], "Tucson"), "opened"]
    assert "Flood Warning issued" not in home._home_report.GetValue()
    home._home_alert_view.on_closed()
    assert returned == ["button"]

    home._home_view.SetSelection(1)
    home.open_weather_center()
    assert home._home_view.GetSelection() == 0
    assert home._home_report.GetInsertionPoint() == 0
    assert returned == ["button", "report"]


def test_native_choice_updates_same_pane_without_moving_focus(home, monkeypatch) -> None:
    home.home_refresh(say_place=False)
    _land(home, _report(home._home_places[0]))
    box = home._home_report
    focused = []
    monkeypatch.setattr(box, "SetFocus", lambda: focused.append(True))
    assert not home._home_alert_button.IsShown()
    home._home_view.SetSelection(2)
    event = wx.CommandEvent(wx.EVT_CHOICE.typeId, home._home_view.GetId())
    home._home_view.GetEventHandler().ProcessEvent(event)
    assert home._home_report is box
    assert "hourly forecast is unavailable" in box.GetValue()
    assert not focused


def test_unavailable_alert_feed_is_not_no_alerts(home) -> None:
    from quill.ui.weather.status_bar import _alert_text

    home.home_refresh(say_place=False)
    report = _report(home._home_places[0])
    report.notes.append("Active alerts could not be checked -- try Refresh.")
    _land(home, report)
    assert _alert_text(home) == "Unavailable"
    assert not home._home_alert_button.IsShown()
    assert "No alerts" not in home.said[-1]
    home.open_weather_center(focus_alerts=True)
    assert "could not be checked" in home.said[-1]


def test_safe_mode_says_so_in_the_report_and_fetches_nothing(home) -> None:
    home._safe_mode = True
    home.home_refresh(say_place=False)
    assert home.jobs.jobs == []
    assert "turned off in Safe Mode" in home._home_report.GetValue()


# -- the menus ------------------------------------------------------------------


def _items(menu: Any) -> list[Any]:
    out = []
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        if item.GetSubMenu() is not None:
            out.extend(_items(item.GetSubMenu()))
        else:
            out.append(item)
    return out


def test_places_menu_lists_every_place_with_its_key(home) -> None:
    bar = home.frame.GetMenuBar()
    titles = [bar.GetMenuLabelText(i) for i in range(bar.GetMenuCount())]
    assert titles[:3] == ["File", "Places", "Weather"]
    labels = [item.GetItemLabel() for item in _items(bar.GetMenu(1))]
    assert "&1 Tucson (primary)\tAlt+1" in labels
    assert "&3 Boise\tAlt+3" in labels
    assert "Make This the &Primary Place\tCtrl+Alt+Shift+Home" in labels
    weather = [item.GetItemLabelText() for item in _items(bar.GetMenu(2))]
    assert "Weather Now" in weather  # switches the current pane
    assert "Active Alerts..." in weather  # opens a separate report


def test_every_enabled_menu_item_and_tray_item_has_a_handler(
    tmp_path, monkeypatch, wx_session_app
) -> None:
    """The user's report: "make sure all menu options have actions"."""
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    _places(tmp_path, "Tucson")
    bound: set[int] = set()
    real_bind = wx.EvtHandler.Bind

    def recording_bind(self, event, handler, source=None, id=wx.ID_ANY, id2=wx.ID_ANY):
        if event in (wx.EVT_MENU, wx.EVT_MENU_RANGE):
            first = int(id) if id != wx.ID_ANY else (source.GetId() if source else -1)
            last = int(id2) if id2 != wx.ID_ANY else first
            bound.update(range(first, last + 1))
        return real_bind(self, event, handler, source, id, id2)

    monkeypatch.setattr(wx.EvtHandler, "Bind", recording_bind)
    from quill.apps.weather import WeatherAppFrame

    frame = WeatherAppFrame(safe_mode=True)
    try:
        dead = [
            item.GetItemLabelText()
            for index in range(frame.frame.GetMenuBar().GetMenuCount())
            for item in _items(frame.frame.GetMenuBar().GetMenu(index))
            if item.IsEnabled() and item.GetId() not in bound
        ]
        tray = wx.Menu()
        frame._build_weather_tray_menu(tray)
        dead += [
            f"tray: {item.GetItemLabelText()}"
            for item in _items(tray)
            if item.IsEnabled() and item.GetId() not in bound
        ]
        assert dead == []
    finally:
        WeatherAppFrame._weather_app_shutdown(frame)
        frame.frame.Destroy()


def test_app_sounds_says_it_is_a_switch(home) -> None:
    bar = home.frame.GetMenuBar()
    options = bar.GetMenu(bar.FindMenu("Options"))
    labels = [item.GetItemLabelText() for item in _items(options)]
    assert "App Sounds On" in labels and "App Sounds Play On..." in labels
    assert "Start minimized to the tray" not in labels  # Settings > General now


# -- exit and the tray (GATE-13) --------------------------------------------------


def test_exit_closes_without_showing_or_saying_anything(home, monkeypatch) -> None:
    shown: list[bool] = []
    closed: list[bool] = []
    monkeypatch.setattr(home.frame, "Show", lambda *_a: shown.append(True))
    monkeypatch.setattr(home.frame, "Close", lambda *_a: closed.append(True))
    home._exit_application()
    assert closed == [True] and shown == [] and home.said == []
    assert home._exit_requested is True


def test_the_tray_says_only_that_the_app_is_still_there(home, monkeypatch) -> None:
    monkeypatch.setattr(home.frame, "Hide", lambda: True)
    home._send_to_tray()
    assert home.said == ["In the tray."]
    monkeypatch.setattr(home, "_weather_monitoring_active", lambda: True)
    home._send_to_tray()
    assert home.said[-1] == "Still watching, in the tray."


# -- startup view -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("view", "argv", "expected"),
    [
        ("report", [], "shown"),
        ("tray", [], "tray"),
        ("center", [], "center"),
        ("tray", ["--window"], "shown"),
    ],
)
def test_the_startup_view_is_applied(home, monkeypatch, view, argv, expected) -> None:
    import sys

    from quill.apps import weather as weather_app

    monkeypatch.setattr(sys, "argv", ["quill-weather", *argv])
    events: list[str] = []
    monkeypatch.setattr(home, "_send_to_tray", lambda **_k: events.append("tray"))
    monkeypatch.setattr(home.frame, "Show", lambda *_a: events.append("shown"))
    monkeypatch.setattr(home.frame, "Raise", lambda: None)
    monkeypatch.setattr(home, "_focus_initial_control", lambda: None)
    monkeypatch.setattr(home, "open_weather_center_lists", lambda: events.append("center"))
    weather_app._present(home, view)
    assert events[-1] == expected


def test_startup_view_is_saved_and_an_old_start_in_tray_carries_over(tmp_path) -> None:
    import json

    (tmp_path / "weather_settings.json").write_text(
        json.dumps({"app_start_in_tray": True}), encoding="utf-8"
    )
    assert settings_mod.load_settings(tmp_path).app_startup_view == "tray"
    s = settings_mod.load_settings(tmp_path)
    s.app_startup_view = "center"
    settings_mod.save_settings(tmp_path, s)
    raw = json.loads((tmp_path / "weather_settings.json").read_text(encoding="utf-8"))
    assert raw["app_startup_view"] == "center"
    assert raw["app_start_in_tray"] is False  # what an older build reads
    assert settings_mod.load_settings(tmp_path).app_startup_view == "center"
    (tmp_path / "weather_settings.json").write_text(
        json.dumps({"app_startup_view": "nonsense"}), encoding="utf-8"
    )
    assert settings_mod.load_settings(tmp_path).app_startup_view == "report"


# -- Quick Weather: every outcome speaks --------------------------------------------


@pytest.fixture
def quick(home, monkeypatch):
    toasts: list[tuple[str, str]] = []
    monkeypatch.setattr(home, "_show_weather_toast", lambda t, b: toasts.append((t, b)))
    home.toasts = toasts
    return home


def test_quick_weather_speaks_a_failure_that_is_not_a_weather_error(quick) -> None:
    quick.weather_quick()
    assert quick.said == ["Getting weather for Tucson."]
    quick.jobs.jobs[-1]["on_failure"]("op", RuntimeError("socket closed"))
    assert quick.said[-1] == "Could not get weather. socket closed."


def test_quick_weather_speaks_a_result_that_is_neither(quick) -> None:
    quick.weather_quick()
    quick.jobs.jobs[-1]["on_success"]("op", None)
    assert quick.said[-1] == "Could not get weather."


def test_quick_weather_speaks_a_report_it_cannot_read(quick, monkeypatch) -> None:
    from quill.core.weather import render

    monkeypatch.setattr(render, "quick_weather_line", lambda *_a: 1 / 0)
    quick.weather_quick()
    _land(quick, _report(quick._home_places[0]))
    assert quick.said[-1] == "Could not read the weather report."


def test_quick_weather_from_the_tray_is_also_a_notification(quick, monkeypatch) -> None:
    monkeypatch.setattr(quick.frame, "IsShown", lambda: False)
    quick.weather_quick()
    _land(quick, _report(quick._home_places[0]))
    # The reader reads the notification itself: spoken as well, it is heard twice.
    assert quick.said == ["Getting weather for Tucson."]
    assert len(quick.toasts) == 1
    title, body = quick.toasts[0]
    assert title == "Quick Weather" and body.startswith("Here is the weather for Tucson.")


def test_quick_weather_in_the_window_is_not_a_notification(quick) -> None:
    quick.weather_quick()
    _land(quick, _report(quick._home_places[0]))
    assert quick.said[-1].startswith("Here is the weather for Tucson.")
    assert quick.toasts == []


# -- Settings in categories ---------------------------------------------------------


def _page_of(dlg: Any, control: Any) -> int:
    window = control
    while window is not None and window not in dlg._pages:
        window = window.GetParent()
    return dlg._pages.index(window)


def test_every_setting_is_on_exactly_one_page_and_saved(wx_session_app, tmp_path) -> None:
    from quill.ui.weather.settings_dialog import WeatherSettingsDialog

    dlg = WeatherSettingsDialog(
        None, settings=settings_mod.WeatherSettings(), data_dir=tmp_path, app_options=True
    )
    try:
        controls = {
            "temperature_unit": dlg._temp,
            "wind_unit": dlg._wind,
            "app_startup_view": dlg._startup,
            "forecast_period_count": dlg._periods,
            "show_detailed_forecast": dlg._detailed,
            "hourly_hours": dlg._hourly_hours,
            "daily_outlook_days": dlg._daily_days,
            "refresh_minutes": dlg._refresh,
            "refresh_on_open": dlg._refresh_open,
            "announce_alert_count_on_open": dlg._announce_open,
            **dlg._detail_checks,
            "quick_include_feels_like": dlg._q_feels,
            "quick_include_wind": dlg._q_wind,
            "quick_include_humidity": dlg._q_humidity,
            "quick_include_alert_count": dlg._q_alerts,
            "quick_include_data_age": dlg._q_age,
            "alert_severity_floor": dlg._severity,
            "muted_events": dlg._muted,
            "alert_sound_enabled": dlg._alert_sound,
            "alert_sound_path": dlg._alert_sound_path,
            "alert_sound_repeat": dlg._alert_sound_repeat,
        }
        pages = {name: _page_of(dlg, ctrl) for name, ctrl in controls.items()}
        names = [dlg._categories.GetString(i) for i in range(dlg._categories.GetCount())]
        assert names == [
            "General",
            "Report and Forecast",
            "Current Conditions",
            "Quick Weather",
            "Alerts",
            "Alert Sound",
        ]
        assert pages["app_startup_view"] == pages["temperature_unit"] == 0
        assert pages["show_feels_like"] == 2 and pages["quick_include_feels_like"] == 3
        # Each page is a group named for its category: entering it says where you are.
        for index, page in enumerate(dlg._pages):
            box = page.GetChildren()[0]
            assert isinstance(box, wx.StaticBox) and box.GetLabel() == names[index]
        dlg.go_to_category(3)
        assert dlg._pages[3].IsShown() and not dlg._pages[0].IsShown()
        dlg._startup.SetSelection(2)
        dlg._q_feels.SetValue(False)
        dlg._detail_checks["show_feels_like"].SetValue(True)
        dlg._save()
    finally:
        dlg.dialog.Destroy()
    saved = settings_mod.load_settings(tmp_path)
    assert saved.app_startup_view == "tray" and saved.app_start_in_tray is True
    assert saved.quick_include_feels_like is False and saved.show_feels_like is True


def test_qu_ill_and_radio_settings_leave_the_startup_view_out(wx_session_app, tmp_path) -> None:
    from quill.ui.weather.settings_dialog import WeatherSettingsDialog

    s = settings_mod.WeatherSettings(app_startup_view="tray")
    dlg = WeatherSettingsDialog(None, settings=s, data_dir=tmp_path)
    try:
        assert dlg._startup is None
        dlg._save()
    finally:
        dlg.dialog.Destroy()


def test_ctrl_tab_moves_between_categories(wx_session_app, tmp_path) -> None:
    from quill.ui.weather.settings_dialog import WeatherSettingsDialog

    dlg = WeatherSettingsDialog(None, settings=settings_mod.WeatherSettings(), data_dir=tmp_path)
    try:
        event = SimpleNamespace(
            GetKeyCode=lambda: wx.WXK_TAB,
            ControlDown=lambda: True,
            ShiftDown=lambda: True,
            Skip=lambda: None,
        )
        dlg._on_char_hook(event)  # Ctrl+Shift+Tab from General: round to the last
        assert dlg._categories.GetSelection() == len(dlg._pages) - 1
        assert dlg._pages[-1].IsShown()
    finally:
        dlg.dialog.Destroy()


def test_another_place_opens_at_the_top_and_the_same_place_keeps_the_caret(home) -> None:
    places = home._home_places
    home.home_refresh(say_place=False)
    _land(home, _report(places[0]))
    home._home_report.SetInsertionPoint(40)
    home.home_refresh(automatic=True)
    _land(home, _report(places[0], temp=71))
    assert home._home_report.GetInsertionPoint() == 40
    home.home_show_place(1)
    _land(home, _report(places[1]))
    assert home._home_report.GetInsertionPoint() == 0


def test_f5_with_the_summary_off_still_ends_in_something(home) -> None:
    s = settings_mod.load_settings(home.data_dir)
    s.announce_alert_count_on_open = False
    settings_mod.save_settings(home.data_dir, s)
    home.home_refresh(say_place=True)
    _land(home, _report(home._home_places[0]))
    assert home.said == ["Getting weather for Tucson.", "Updated."]


def test_a_failure_for_a_new_place_does_not_claim_an_earlier_reading(home) -> None:
    from quill.core.weather import nws

    places = home._home_places
    home.home_refresh(say_place=False)
    _land(home, _report(places[0]))
    home.home_show_place(1)
    _land(home, nws.WeatherError("down"))
    assert "Still showing" not in home._home_report.GetValue()


def test_view_compact_report_switches_redraws_and_says_the_style(home) -> None:
    """Weather 3.0.1: View > Compact Report (Ctrl+Shift+K) for braille readers."""
    location = home._home_location()
    home.home_refresh(say_place=False)
    home.jobs.jobs[-1]["on_success"]("weather-home", _report(location))
    assert "Right now it is 70 degrees" in home._home_report.GetValue()
    item = home.frame.GetMenuBar().FindItemById(home._report_style_item_id)
    assert "\tCtrl+Shift+K" in item.GetItemLabel()
    assert not item.IsChecked()
    home.toggle_report_style()
    text = home._home_report.GetValue()
    assert "Temperature: 70 degrees Fahrenheit" in text.splitlines()
    assert settings_mod.load_settings(home.data_dir).report_style == "compact"
    assert item.IsChecked()
    assert home.said[-1] == "Compact report, one figure to a line. At the top of the report."
    assert home._home_report.GetInsertionPoint() == 0
    home.toggle_report_style()
    assert "Right now it is 70 degrees" in home._home_report.GetValue()
    assert home.said[-1] == "Report in sentences. At the top of the report."


def test_tab_reaches_show_weather_between_location_and_the_report(home) -> None:
    """3.1 bug: Tab skipped Show weather, because the status row's Tab list
    named only Location and the report. Only Alt+S reached the dropdown."""
    controls = home._weather_app_tab_controls()
    assert home._home_view in controls
    order = [c for c in controls if c in (home._home_choice, home._home_view, home._home_report)]
    assert order == [home._home_choice, home._home_view, home._home_report]
    home._home_alert_button.Show(False)
    assert home._home_alert_button not in home._weather_app_tab_controls()
    home._home_alert_button.Show(True)
    controls = home._weather_app_tab_controls()
    assert controls.index(home._home_view) < controls.index(home._home_alert_button)
    assert controls.index(home._home_alert_button) < controls.index(home._home_report)


def test_tab_reaches_the_rain_buttons_only_while_they_show(home) -> None:
    """Tab walked past Rain Details and Copy Rain Details; only Alt+D and Alt+C worked."""
    buttons = [home._home_rain_details_button, home._home_copy_rain_button]
    assert not set(buttons) & set(home._weather_app_tab_controls())
    for button in buttons:
        button.Show(True)
    controls = home._weather_app_tab_controls()
    at = controls.index(buttons[0])
    assert controls[at : at + 3] == [*buttons, home._home_report]


def test_native_refresh_and_tray_keep_the_window_tree_and_ids_bounded(home, monkeypatch) -> None:
    """Use actual wx menus, controls and reservations without a blocking tray popup."""
    import gc
    import weakref

    from quill.ui.weather import home_context

    def tree(window):
        return (int(window.GetId()), tuple(tree(child) for child in window.GetChildren()))

    def windows():
        return sorted(int(top.GetId()) for top in wx.GetTopLevelWindows()), tree(home.frame)

    # Reuse the fixture's inert task manager and return synthetic results directly.
    # No OS icon or provider call. Navigate the live menu before it is destroyed.
    monkeypatch.setattr(home_context, "probe", lambda *_: None)
    monkeypatch.setattr(home, "_weather_monitoring_active", lambda: False)
    monkeypatch.setattr(
        home, "weather_place_label_states", lambda: [("Tucson", True), ("Denver", False)]
    )
    selected = []
    monkeypatch.setattr(home, "toggle_weather_place_by_index", selected.append)
    seen = []

    def inspect_menu(menu):
        labels = [row.GetItemLabelText() for row in menu.GetMenuItems() if not row.IsSeparator()]
        assert "Quick Weather" in labels and "Watched Places" in labels
        places = next(row.GetSubMenu() for row in menu.GetMenuItems() if row.GetSubMenu())
        event = wx.CommandEvent(wx.wxEVT_MENU, places.GetMenuItems()[1].GetId())
        assert menu.ProcessEvent(event)
        seen.append(len(labels))

    previous = home._tray_icon
    home._tray_icon = SimpleNamespace(PopupMenu=inspect_menu)
    report = _report(home._home_location())

    def run_cycle():
        home.home_refresh(automatic=True)
        _land(home, report)
        home.jobs.jobs.clear()
        home._home_rebuild_place_rows()
        home._on_tray_right_click(home._build_weather_tray_menu)

    try:
        run_cycle()
        expected = windows()
        pinned = len(home._menu_id_refs)
        native = wx.NewIdRef
        refs = []

        def tracked():
            ref = native()
            refs.append(weakref.ref(ref))
            return ref

        monkeypatch.setattr(wx, "NewIdRef", tracked)
        for _ in range(1000):
            run_cycle()
        gc.collect()
        assert len(seen) == 1001
        assert selected == [1] * 1001
        assert len(refs) >= 8000 and not any(ref() is not None for ref in refs)
        assert len(home._menu_id_refs) == pinned
        assert windows() == expected
    finally:
        home._tray_icon = previous
