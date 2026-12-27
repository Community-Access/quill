"""Home forecast view routing without opening a display or contacting a provider."""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.weather.models import CurrentConditions, WeatherLocation, WeatherReport
from quill.core.weather.settings import WeatherSettings
from quill.ui.weather import home_views, report_text


def test_render_current_keeps_alerts_and_other_forecasts_out_of_the_reading_pane():
    from quill.core.weather.models import ForecastPeriod, WeatherAlert

    place = WeatherLocation(display_name="Tucson", latitude=32, longitude=-110)
    report = WeatherReport(
        location=place,
        current=CurrentConditions(temperature_f=71, text_description="Sunny"),
        periods=[
            ForecastPeriod(
                name="Tonight",
                temperature=55,
                temperature_unit="F",
                short_forecast="Clear",
                detailed_forecast="Clear, with a low around 55.",
            )
        ],
        alerts=[WeatherAlert(id="123", event="Flood Warning", instruction="Move to higher ground")],
    )
    settings = WeatherSettings()
    current = report_text.compose_view("Tucson", report, settings, "current")
    assert "71 degrees" in current
    assert "Move to higher ground" not in current
    assert "Tonight" not in current
    assert "Tonight" in report_text.compose_view("Tucson", report, settings, "forecast")


def test_next_hour_uses_fresh_regular_forecast_without_submitting_another_job(monkeypatch):
    import time

    place = WeatherLocation(display_name="Tucson", latitude=32, longitude=-110)
    report = WeatherReport(
        location=place,
        next_hour_checked=1800.0,
        next_hour_grid={
            "minutely_15_units": {"precipitation": "mm"},
            "minutely_15": {"time": [2700, 3600, 4500, 5400], "precipitation": [0, 1, 2, 0]},
        },
    )
    host = SimpleNamespace(
        _home_result=report,
        _safe_mode=False,
        _home_next_hour_generation=0,
        _home_next_hour_pending=None,
        _home_set_text=Mock(),
        _task_manager=SimpleNamespace(submit=Mock()),
    )
    monkeypatch.setattr(time, "time", lambda: 1800)
    home_views.render_next_hour(host, place, WeatherSettings(temperature_unit="C"))
    host._task_manager.submit.assert_not_called()
    rendered = host._home_set_text.call_args.args[0]
    assert "(15 to 30 minutes from now)" in rendered
    assert "3.0 millimeters" in rendered
    assert "not live radar" in rendered


def test_late_next_hour_reply_does_not_replace_forecast_pane(wx_call_after):
    import pytest

    pytest.importorskip("wx")
    wx_call_after()
    place = WeatherLocation(display_name="Tucson", latitude=32, longitude=-110)
    index = [4]
    host = SimpleNamespace(
        _home_result=WeatherReport(location=place),
        _safe_mode=False,
        _home_next_hour_generation=0,
        _home_next_hour_pending=None,
        _home_set_text=Mock(),
        _home_location=lambda: place,
        _home_view=SimpleNamespace(GetSelection=lambda: index[0]),
        _task_manager=SimpleNamespace(submit=Mock()),
    )
    home_views.render_next_hour(host, place, WeatherSettings())
    callback = host._task_manager.submit.call_args.kwargs["on_success"]
    host._home_set_text.reset_mock()
    index[0] = 0
    callback("weather-next-hour", "An old next-hour response")
    host._home_set_text.assert_not_called()


def test_rain_details_window_change_retains_existing_daily_snow_snapshot(
    monkeypatch, wx_call_after
):
    from quill.core.weather import cocorahs, rain_recent
    from quill.ui.weather import rain_details_dialog

    wx_call_after()
    place = WeatherLocation(display_name="Asheville", latitude=35.59, longitude=-82.55)
    gauges = f"{cocorahs.GAUGE_HEADING}\nNew snowfall depth: 2 inches."
    seen = []

    class Dialog:
        def __init__(self, _parent, *, title, details, announce, on_end_selected):
            self.choose = on_end_selected
            seen.append(details)

        def show(self):
            assert self.choose(7) == ""

        def set_details(self, text):
            seen.append(text)

        def destroy(self):
            pass

    class Manager:
        def submit(self, _name, work, *, on_success, on_failure):
            on_success("id", work(cancellation_token=None))

    def no_gauge(*_a, **_k):
        raise AssertionError("changing NOAA end must not fetch new gauge data")

    monkeypatch.setattr(cocorahs, "nearby_gauge_report", no_gauge)
    monkeypatch.setattr(rain_recent, "recent_rain_details", lambda *_a, **_k: "New NOAA window.")
    monkeypatch.setattr(rain_details_dialog, "RainDetailsDialog", Dialog)
    host = SimpleNamespace(
        frame=None,
        _home_location=lambda: place,
        _home_result=SimpleNamespace(time_zone="America/New_York"),
        _home_rain_details_text="Original NOAA window.\n\n" + gauges,
        _home_settings=WeatherSettings,
        _safe_mode=False,
        _announce=lambda _text: None,
        _task_manager=Manager(),
    )
    home_views.open_rain_details(host)
    assert seen[0].endswith(gauges)
    assert seen[1].startswith("New NOAA window.")
    assert "independent of the selected NOAA window" in seen[1]
    assert seen[1].endswith(gauges)
    assert "Original NOAA window" not in seen[1]
