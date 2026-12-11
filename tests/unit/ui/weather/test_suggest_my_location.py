"""Suggest My Location (Weather 3.0.3): the lookup, and the window that offers it."""

from __future__ import annotations

import io
import urllib.error
from types import SimpleNamespace

import pytest
import wx

from quill.core.weather import ip_location
from quill.core.weather.geocoding import GeocodeResult, WeatherGeocodeError
from quill.core.weather.locations import WeatherLocationStore
from quill.core.weather.models import WeatherLocation
from quill.core.weather.settings import WeatherSettings, load_settings, save_settings
from quill.ui.weather import add_location_dialog as ald
from tests.wx_session import patch_call_after, shared_wx_app

IPAPI = {
    "ip": "203.0.113.9",
    "org": "Example ISP",
    "city": "Tucson",
    "region": "Arizona",
    "country_name": "United States",
    "country_code": "US",
    "latitude": 32.2217,
    "longitude": -110.9265,
}
IPWHOIS = {
    "success": True,
    "ip": "203.0.113.9",
    "city": "Tucson",
    "region": "Arizona",
    "country": "United States",
    "country_code": "US",
    "latitude": 32.22,
    "longitude": -110.93,
    "connection": {"org": "Example ISP"},
}


def _fetcher(replies):
    """A fake fetch: each URL answers with its reply, or raises it."""
    asked = []

    def fetch(url):
        asked.append(url)
        reply = replies[url]
        if isinstance(reply, BaseException):
            raise reply
        return reply

    fetch.asked = asked
    return fetch


IPAPI_URL, IPWHOIS_URL = (url for url, _parse in ip_location.PROVIDERS)


# -- the lookup ------------------------------------------------------------------


def test_ipapi_is_asked_first_and_its_place_is_marked_approximate():
    fetch = _fetcher({IPAPI_URL: IPAPI})
    result = ip_location.suggest_location(fetch=fetch)
    assert fetch.asked == [IPAPI_URL]
    assert result.display_name == "Tucson, Arizona, United States (approximate)"
    assert (result.latitude, result.longitude, result.country_code) == (32.2217, -110.9265, "US")


def test_nothing_but_the_place_is_kept_never_the_address_or_provider():
    result = ip_location.suggest_location(fetch=_fetcher({IPAPI_URL: IPAPI}))
    kept = repr(result)
    assert "203.0.113.9" not in kept and "Example ISP" not in kept


def test_a_rate_limit_under_http_200_falls_through_to_ipwhois():
    limited = {"error": True, "reason": "RateLimited", "message": "Visit ipapi.co"}
    fetch = _fetcher({IPAPI_URL: limited, IPWHOIS_URL: IPWHOIS})
    result = ip_location.suggest_location(fetch=fetch)
    assert fetch.asked == [IPAPI_URL, IPWHOIS_URL]
    assert result.display_name.startswith("Tucson, Arizona")


def test_both_busy_says_busy():
    refused = urllib.error.HTTPError(IPAPI_URL, 429, "Too Many", {}, io.BytesIO())
    fetch = _fetcher({IPAPI_URL: refused, IPWHOIS_URL: {"success": False, "message": "x"}})
    with pytest.raises(ip_location.IpLocationError) as caught:
        ip_location.suggest_location(fetch=fetch)
    assert caught.value.args[0] == ip_location.BUSY


def test_offline_says_offline():
    down = urllib.error.URLError("no route")
    fetch = _fetcher({IPAPI_URL: down, IPWHOIS_URL: TimeoutError()})
    with pytest.raises(ip_location.IpLocationError) as caught:
        ip_location.suggest_location(fetch=fetch)
    assert caught.value.args[0] == ip_location.OFFLINE


@pytest.mark.parametrize(
    "reply",
    [
        {"city": "Tucson"},  # no coordinates
        {"latitude": 0, "longitude": 0},  # "null island"
        {"latitude": "nan", "longitude": 5},
        {"latitude": 95, "longitude": 5},
        ["not", "a", "mapping"],
    ],
)
def test_a_reply_without_a_usable_place_gives_no_suggestion(reply):
    assert ip_location.result_from_ipapi(reply) is None
    fetch = _fetcher({IPAPI_URL: reply, IPWHOIS_URL: reply})
    with pytest.raises(ip_location.IpLocationError) as caught:
        ip_location.suggest_location(fetch=fetch)
    assert caught.value.args[0] == ip_location.NO_PLACE


def test_safe_mode_sends_nothing():
    fetch = _fetcher({})
    with pytest.raises(WeatherGeocodeError):
        ip_location.suggest_location(safe_mode=True, fetch=fetch)
    assert fetch.asked == []


def test_a_saved_place_nearby_is_found_by_distance():
    tucson = GeocodeResult(32.2217, -110.9265, "Tucson", "Arizona", "q")
    saved = [
        SimpleNamespace(latitude=33.45, longitude=-112.07),
        SimpleNamespace(latitude=32.25, longitude=-110.97, display_name="Home"),
    ]
    assert ip_location.nearby_saved(tucson, saved).display_name == "Home"
    assert ip_location.nearby_saved(tucson, saved[:1]) is None  # Phoenix is 160 km away


def test_ask_first_is_on_by_default_and_persists(tmp_path):
    assert WeatherSettings().suggest_location_ask_first is True
    settings = WeatherSettings()
    settings.suggest_location_ask_first = False
    save_settings(tmp_path, settings)
    assert load_settings(tmp_path).suggest_location_ask_first is False


# -- the window ------------------------------------------------------------------


class _InlineTasks:
    """Runs the work at once, as the real task manager would off the UI thread."""

    def submit(self, _name, work, *, on_success=None, on_failure=None):
        try:
            result = work()
        except BaseException as error:  # noqa: BLE001
            on_failure("op", error)
        else:
            on_success("op", result)


@pytest.fixture
def window(tmp_path, monkeypatch):
    shared_wx_app()
    patch_call_after(monkeypatch)
    monkeypatch.setattr(wx, "CallLater", lambda _ms, fn, *a, **k: fn(*a, **k))
    spoken = []
    store = WeatherLocationStore()
    dlg = ald.AddLocationDialog(
        None,
        store=store,
        data_dir=tmp_path,
        task_manager=_InlineTasks(),
        safe_mode=False,
        announce_cb=spoken.append,
    )
    dlg.spoken = spoken
    yield dlg
    dlg.dialog.Destroy()


def _answer(monkeypatch, *, answer, dont_ask=False):
    """Answer the native question without showing it; count how often it is asked."""
    asked = []

    class _Box:
        def __init__(self, *_a, **_k):
            asked.append(True)

        def SetExtendedMessage(self, _text):
            pass

        def SetOKCancelLabels(self, *_labels):
            pass

        def ShowCheckBox(self, label):
            assert label == ald.DONT_ASK

        def IsCheckBoxChecked(self):
            return dont_ask

        def Destroy(self):
            pass

    monkeypatch.setattr(wx, "RichMessageDialog", _Box)
    monkeypatch.setattr(ald, "apply_modal_ids", lambda *a, **k: None)
    monkeypatch.setattr("quill.ui.dialog_contract.show_modal_dialog", lambda *a, **k: answer)
    return asked


def _found(monkeypatch, result=None, error=None):
    sent = []

    def suggest(*, safe_mode=False):
        sent.append(safe_mode)
        if error is not None:
            raise error
        return result

    monkeypatch.setattr(ip_location, "suggest_location", suggest)
    return sent


TUCSON = GeocodeResult(
    32.2217,
    -110.9265,
    "Tucson",
    "Arizona",
    "Suggest My Location",
    full_name="Tucson, Arizona, United States (approximate)",
    country_code="US",
)


def test_declining_the_question_looks_nothing_up(window, monkeypatch):
    _answer(monkeypatch, answer=wx.ID_CANCEL)
    sent = _found(monkeypatch, TUCSON)
    window._suggest()
    assert sent == []
    assert window._results_list.GetCount() == 0
    assert window.spoken == []  # focus returning to the button says enough


def test_the_suggestion_leads_the_results_selected_and_adding_saves_a_normal_place(
    window, monkeypatch
):
    _answer(monkeypatch, answer=wx.ID_OK)
    _found(monkeypatch, TUCSON)
    window._suggest()
    assert window._results_list.GetString(0).endswith("(approximate)")
    assert window._results_list.GetSelection() == 0
    # The reader says the selected place on focus; the app says only where it came from.
    assert window.spoken[-1] == "Suggested from your internet address. Add Selected saves it."
    assert "Tucson, Arizona, United States (approximate)" in window._status.GetLabel()
    window._name.SetValue("Home")
    window._add_selected()
    saved = window._store.locations
    assert len(saved) == 1 and isinstance(saved[0], WeatherLocation)
    assert "approximate" not in saved[0].resolved_name
    assert (saved[0].display_name, saved[0].latitude, saved[0].country_code) == (
        "Home",
        32.2217,
        "US",
    )


def test_dont_ask_again_is_remembered_and_the_next_press_skips_the_question(
    window, monkeypatch, tmp_path
):
    asked = _answer(monkeypatch, answer=wx.ID_OK, dont_ask=True)
    _found(monkeypatch, TUCSON)
    window._suggest()
    assert load_settings(tmp_path).suggest_location_ask_first is False
    window._suggest()
    assert len(asked) == 1


def test_a_place_already_saved_nearby_is_not_offered_again(window, monkeypatch):
    window._store.add(WeatherLocation(display_name="Home", latitude=32.25, longitude=-110.97))
    _answer(monkeypatch, answer=wx.ID_OK)
    _found(monkeypatch, TUCSON)
    window._suggest()
    assert window._results_list.GetCount() == 0
    assert "already one of your places" in window.spoken[-1]


def test_a_failure_is_said_and_the_window_is_left_as_it_was(window, monkeypatch):
    _answer(monkeypatch, answer=wx.ID_OK)
    _found(monkeypatch, error=ip_location.IpLocationError(ip_location.OFFLINE))
    window._suggest()
    assert window.spoken[-1] == ip_location.OFFLINE
    assert window._results_list.GetCount() == 0
    assert window._suggest_btn.IsEnabled() and window._search_btn.IsEnabled()


def test_a_search_and_a_suggestion_never_leave_a_button_dead(window, monkeypatch):
    _answer(monkeypatch, answer=wx.ID_OK)
    _found(monkeypatch, TUCSON)
    window._search_btn.Enable(False)  # a search still running when Suggest is pressed
    window._suggest()
    assert window._search_btn.IsEnabled() and window._suggest_btn.IsEnabled()
    window._reset_results()  # clearing the box makes a late suggestion stale
    window._suggesting = True
    window._suggested(window._search_request - 1, TUCSON)
    assert not window._suggesting and window._results_list.GetCount() == 0


def test_without_a_friendly_name_the_saved_name_drops_approximate(window, monkeypatch):
    _answer(monkeypatch, answer=wx.ID_OK)
    _found(monkeypatch, TUCSON)
    window._suggest()
    window._add_selected()
    assert window._store.locations[0].display_name == "Tucson, Arizona, United States"


def test_safe_mode_dims_the_button_and_refuses(tmp_path, monkeypatch):
    shared_wx_app()
    spoken = []
    dlg = ald.AddLocationDialog(
        None,
        store=WeatherLocationStore(),
        data_dir=tmp_path,
        task_manager=_InlineTasks(),
        safe_mode=True,
        announce_cb=spoken.append,
    )
    try:
        sent = _found(monkeypatch, TUCSON)
        assert dlg._suggest_btn.IsEnabled()  # reachable by Tab, and pressing it explains
        dlg._suggest()
        assert sent == [] and "Safe Mode" in spoken[-1]
    finally:
        dlg.dialog.Destroy()
