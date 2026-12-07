"""Quill Weather 3.0.1 build 2 reliability fixes: the monitor restart (#3833),
failures said after "Getting..." (#3833), HTTPS-only redirects (#2767) and a
null field in an NWS reply (#2767/#2408)."""

from __future__ import annotations

import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest
import wx

from quill.core.weather import nws
from quill.core.weather._http import _HttpsOnlyRedirects
from quill.core.weather.models import WeatherLocation
from tests.wx_session import shared_wx_app


@pytest.fixture
def app():
    return shared_wx_app()


# -- the monitor restart (#3833) ---------------------------------------------------


def _monitor_host(tmp_path):
    from quill.core.weather import locations as loc_store
    from quill.ui.main_frame_weather import WeatherMixin

    store = loc_store.WeatherLocationStore()
    store.add(WeatherLocation(display_name="Tucson, AZ", latitude=32.22, longitude=-110.97))
    loc_store.save_locations(tmp_path, store)
    jobs: list[dict] = []

    class _Host(WeatherMixin):
        def __init__(self) -> None:
            self.frame = wx.Frame(None)
            self._wx = wx
            self._safe_mode = False
            self._task_manager = SimpleNamespace(
                submit=lambda _n, work, **k: jobs.append({"work": work, **k})
            )
            self.said: list[str] = []

        def _announce(self, message, **_k) -> None:
            self.said.append(message)

        def _show_message_box(self, *_a) -> None:
            pass

        def _weather_data_dir(self):
            return tmp_path

    return _Host(), jobs


def test_a_restart_unbinds_the_old_timer(app, tmp_path) -> None:
    host, _jobs = _monitor_host(tmp_path)
    unbound: list[object] = []
    real_unbind = host.frame.Unbind

    def spy(event, *a, **k):
        unbound.append(k.get("source"))
        return real_unbind(event, *a, **k)

    host.frame.Unbind = spy
    host.start_weather_monitoring(announce=False)
    first = host._weather_monitor_timer
    host.stop_weather_monitoring(announce=False, persist=False)
    host.start_weather_monitoring(announce=False)
    assert unbound == [first]
    assert host._weather_monitor_timer is not first
    host.stop_weather_monitoring(announce=False)
    host.frame.Destroy()


def test_a_poll_from_before_a_restart_is_not_counted_in_the_new_round(app, tmp_path) -> None:
    host, jobs = _monitor_host(tmp_path)
    host.start_weather_monitoring(announce=False)
    host._wx = SimpleNamespace(CallAfter=lambda fn, *a: fn(*a), EVT_TIMER=wx.EVT_TIMER)
    stale = jobs[-1]
    host.stop_weather_monitoring(announce=False, persist=False)
    host._wx = wx
    host.start_weather_monitoring(announce=False)
    pending = host._weather_monitor_round_pending
    finished: list[int] = []
    host._finish_weather_monitor_round = lambda: finished.append(1)  # the round, not its speech
    host._weather_handle_poll = lambda *_a: None  # a failed check, recorded elsewhere
    host._wx = SimpleNamespace(CallAfter=lambda fn, *a: fn(*a), EVT_TIMER=wx.EVT_TIMER)
    stale["on_failure"]("weather-monitor", RuntimeError("old run"))
    assert host._weather_monitor_round_pending == pending  # dropped, not counted
    jobs[-1]["on_failure"]("weather-monitor", RuntimeError("this run"))
    assert host._weather_monitor_round_pending == pending - 1
    assert finished == [1]  # the new round finished once, on its own poll
    host._wx = wx
    host.stop_weather_monitoring(announce=False)
    host.frame.Destroy()


# -- failures after "Getting..." are said (#3833) -----------------------------------


def test_quick_weather_says_an_unexpected_failure() -> None:
    from quill.ui.main_frame_weather_quick import WeatherQuickMixin

    said: list[str] = []
    host = SimpleNamespace(_weather_quick_say=said.append)
    WeatherQuickMixin._weather_quick_done(host, RuntimeError("socket closed"), None)  # type: ignore[arg-type]
    assert said == ["Could not get weather. socket closed."]


def test_noaa_directory_update_says_an_unexpected_failure() -> None:
    from quill.ui.main_frame_weather_noaa import WeatherNoaaMixin

    said: list[str] = []
    host = SimpleNamespace(_announce=said.append)
    WeatherNoaaMixin._noaa_radio_directory_updated(host, RuntimeError("socket closed"))  # type: ignore[arg-type]
    assert said == ["Could not update the NOAA Weather Radio directory. socket closed"]


def test_noaa_listen_says_an_unexpected_failure() -> None:
    from quill.ui.main_frame_weather_noaa import WeatherNoaaMixin

    shown: list[str] = []
    host = SimpleNamespace(
        _show_message_box=lambda text, *_a: shown.append(text),
        _wx=SimpleNamespace(OK=1, ICON_INFORMATION=2),
    )
    WeatherNoaaMixin._play_local_noaa_station(host, RuntimeError("boom"), "Tucson")  # type: ignore[arg-type]
    assert shown == ["Could not find a NOAA Weather Radio station near Tucson."]


# -- HTTPS only, every hop (#2767) ----------------------------------------------------


def test_a_redirect_to_plain_http_is_refused() -> None:
    handler = _HttpsOnlyRedirects()
    request = urllib.request.Request("https://api.weather.gov/points/1,2")
    with pytest.raises(urllib.error.URLError, match="away from HTTPS"):
        handler.redirect_request(request, None, 301, "Moved", {}, "http://api.weather.gov/x")


def test_a_redirect_that_stays_on_https_is_followed() -> None:
    handler = _HttpsOnlyRedirects()
    request = urllib.request.Request("https://api.weather.gov/points/1,2")
    follow = handler.redirect_request(request, None, 301, "Moved", {}, "https://api.weather.gov/y")
    assert follow is not None and follow.full_url == "https://api.weather.gov/y"


# -- a null field degrades only that field (#2767, #2408) -----------------------------


def test_a_null_period_temperature_keeps_the_rest_of_the_forecast() -> None:
    data = {
        "properties": {
            "periods": [
                {"name": "Tonight", "temperature": None, "shortForecast": None, "windSpeed": None},
                {"name": "Friday", "temperature": 61, "shortForecast": "Sunny"},
            ]
        }
    }
    periods = nws.periods_from_json(data)
    assert [p.name for p in periods] == ["Tonight", "Friday"]
    assert periods[0].temperature is None
    assert periods[0].short_forecast == ""  # not the word "None"
    assert periods[0].wind_speed == ""
    assert periods[1].temperature == 61


def test_a_null_relative_location_keeps_the_point() -> None:
    data = {
        "properties": {
            "gridId": "TWC",
            "gridX": None,
            "gridY": 50,
            "forecast": "https://api.weather.gov/f",
            "relativeLocation": None,
        }
    }
    point = nws.point_from_json(data)
    assert point.office == "TWC" and point.grid_x == 0 and point.grid_y == 50
    assert point.city == ""


def test_an_unknown_temperature_is_said_as_unknown() -> None:
    from quill.ui.weather.center_text import _temp_words

    period = nws.periods_from_json({
        "properties": {"periods": [{"name": "Tonight", "temperature": None}]}
    })[0]
    assert _temp_words(period) == "temperature unknown"
