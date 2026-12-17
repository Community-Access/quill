"""Main UI routes for NOAA reports without needing a window or radar feed."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.weather.models import WeatherLocation, WeatherReport
from quill.core.weather.settings import WeatherSettings
from quill.ui.weather import home_context, home_hazards, home_views

PLACE = WeatherLocation("Tucson", 32.22, -110.97, country_code="US")


def test_old_noaa_reply_does_not_overwrite_current_conditions(monkeypatch, wx_call_after):
    pytest.importorskip("wx")
    wx_call_after()
    view = Mock()
    view.GetSelection.return_value = len(home_views.VIEWS)
    host = SimpleNamespace(
        _safe_mode=False,
        _home_views=home_views.VIEWS + (("flood_risk", "Flood Risk"),),
        _home_view=view,
        _home_location=lambda: PLACE,
        _home_result=WeatherReport(location=PLACE),
        _home_hazard_pending=None,
        _home_hazard_generation=0,
        _home_set_text=Mock(),
        _task_manager=SimpleNamespace(submit=Mock()),
    )
    monkeypatch.setattr(home_hazards, "_fetch", lambda *_a: lambda: "Flood outlook")
    home_hazards.select(host, "flood_risk")
    callback = host._task_manager.submit.call_args.kwargs["on_success"]
    host._home_set_text.reset_mock()
    view.GetSelection.return_value = 0
    callback("weather-flood_risk", "Late flood outlook")
    host._home_set_text.assert_not_called()


def test_context_picker_waits_until_focus_leaves_and_hides_unavailable(monkeypatch):
    wx = pytest.importorskip("wx")
    monkeypatch.setattr(home_hazards, "views", lambda: ())
    monkeypatch.setattr(
        home_context, "available", lambda: (("aurora", "Aurora"), ("tropical", "Tropical Systems"))
    )
    selector = Mock()
    selector.GetSelection.return_value = 0
    host = SimpleNamespace(
        _home_view=selector,
        _home_views=home_views.VIEWS,
        _home_location=lambda: PLACE,
        _home_settings=WeatherSettings,
        _home_context_cache={
            (PLACE.id, True): (
                1,
                {
                    "tropical": ("relevant", "Near land"),
                    "aurora": ("unavailable", "No source"),
                },
            )
        },
    )
    focus = [selector]
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: focus[0])
    home_context.sync_choices(host)
    selector.SetItems.assert_not_called()
    focus[0] = None
    home_context.sync_choices(host)
    offered = selector.SetItems.call_args.args[0]
    assert "Tropical Systems" in offered and "Aurora" not in offered
    selector.SetSelection.assert_called_once_with(0)


def test_lightning_is_not_advertised_by_default(monkeypatch):
    monkeypatch.delenv("QUILL_WEATHER_EXPERIMENTAL_LIGHTNING", raising=False)
    assert "lightning" not in dict(home_hazards.views())


def test_storms_menu_selects_the_same_pane_as_the_picker(monkeypatch):
    wx = pytest.importorskip("wx")
    items = home_hazards.views()
    assert ("storms_nearby", "Storms Nearby") in items
    menu = Mock()
    menu_bar = Mock()
    menu_bar.FindMenu.return_value = 0
    menu_bar.GetMenu.return_value = menu
    selector = Mock()
    host = SimpleNamespace(
        _home_views=home_views.VIEWS + items,
        _home_view=selector,
        _home_location=lambda: PLACE,
        _home_report=Mock(),
        _keep_menu_ids=Mock(),
        frame=Mock(),
    )
    ids = iter(range(10, 20))
    monkeypatch.setattr(wx, "NewIdRef", lambda: next(ids))
    choose_view = Mock()
    monkeypatch.setattr(home_views, "select_view", choose_view)
    home_hazards.append_menu(host, menu_bar)
    storm_id = next(c.args[0] for c in menu.Append.call_args_list if c.args[1] == "Storms Nearby")
    chosen = next(c.args[1] for c in host.frame.Bind.call_args_list if c.kwargs["id"] == storm_id)
    chosen(None)
    assert host._home_views[selector.SetSelection.call_args.args[0]][0] == "storms_nearby"
    choose_view.assert_called_once_with(host)
    host._home_report.SetFocus.assert_called_once()
