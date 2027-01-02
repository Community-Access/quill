"""Every row on Quill Weather's Weather, Places and View menus is in the Command
Palette, turned-off areas leave both, and one rule decides the place.

Recent Rain, Flood Risk and Storms Nearby were on the menu and not in the
palette, NOAA Weather Radio... stayed after its area was turned off, and Tropical
Storms answered for the place showing while the rows beside it answered for the
primary place. Each test reads the real window.
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.weather import locations as loc_store  # noqa: E402
from quill.core.weather.models import WeatherLocation  # noqa: E402

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


class _Jobs:
    def __init__(self) -> None:
        self.names: list[str] = []

    def submit(self, name: str, _work: Any, **_kwargs: Any) -> None:
        self.names.append(name)

    def shutdown(self, wait: bool = False) -> None:
        pass


@pytest.fixture
def build(tmp_path, monkeypatch: pytest.MonkeyPatch, wx_session_app):
    from quill.apps.weather import WeatherAppFrame

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    store = loc_store.WeatherLocationStore()
    for number, name in enumerate(("Tucson", "Denver", "Boise")):
        store.add(WeatherLocation(display_name=name, latitude=30.0 + number, longitude=-100.0))
    loc_store.save_locations(tmp_path, store)
    monkeypatch.setattr(WeatherAppFrame, "_weather_app_startup_monitoring", lambda self: None)
    frames = []

    def make(*off: str) -> Any:
        monkeypatch.setattr(WeatherAppFrame, "_app_area_enabled", lambda _s, area: area not in off)
        frame = WeatherAppFrame(safe_mode=True)  # nothing at startup reaches the network
        frame.frame.IsShown = lambda: True
        frame._task_manager = _Jobs()
        frame._home_report.SetFocus = lambda: None  # focus would bring the window forward
        frame._safe_mode = False
        frame.said = []
        frame._announce = lambda message, **_kw: frame.said.append(str(message))
        frames.append(frame)
        return frame

    yield make
    for frame in frames:
        frame._home_auto.stop()
        WeatherAppFrame._weather_app_shutdown(frame)
        frame.frame.Destroy()


def _rows(frame: Any, *titles: str) -> list[wx.MenuItem]:
    bar = frame.frame.GetMenuBar()

    def walk(menu: wx.Menu) -> list[wx.MenuItem]:
        found: list[wx.MenuItem] = []
        for item in menu.GetMenuItems():
            if item.GetSubMenu():
                found += walk(item.GetSubMenu())
            elif not item.IsSeparator():
                found.append(item)
        return found

    return [item for title in titles for item in walk(bar.GetMenu(bar.FindMenu(title)))]


def _plain(text: str) -> str:
    return text.split("\t")[0].rstrip(".").casefold()


#: A switch's row says what it does now; its palette row says both.
_SWITCHES = {
    "start weather monitoring": "start or stop weather monitoring",
    "pause alert checks": "pause or resume alert checks",
    "compact report": "compact report on or off",
}


def _palette(frame: Any) -> set[str]:
    return {_plain(c.title.partition(": ")[2]) for c in frame.commands.list()}


@pytest.mark.parametrize(
    "off", [(), ("noaa_radio",), ("monitoring",), ("noaa_radio", "monitoring")]
)
def test_every_weather_places_and_view_row_is_in_the_palette(build, off) -> None:
    frame = build(*off)
    places = {f"alt+{n}" for n in range(1, 10)}  # one row per saved place, by number
    missing = []
    for item in _rows(frame, "Weather", "Places", "View"):
        label = _plain(item.GetItemLabelText())
        key = item.GetItemLabel().partition("\t")[2].casefold()
        if key in places:
            continue
        label = _SWITCHES.get(label, label).split(" (")[0]
        if label not in _palette(frame):
            missing.append(label)
    assert missing == []


def test_turning_noaa_weather_radio_off_hides_all_of_it(build) -> None:
    frame = build("noaa_radio")
    assert not [i for i in _rows(frame, "Weather") if "NOAA" in i.GetItemLabelText()]
    assert not [c.title for c in frame.commands.list() if "NOAA" in c.title]


def test_turning_alert_monitoring_off_leaves_no_palette_rows(build) -> None:
    ids = {c.id for c in build("monitoring").commands.list()}
    assert "weather.now" in ids and not {"weather.monitor_toggle", "weather.monitor_pause"} & ids


def test_the_palette_opens_the_views_the_menu_opens(build) -> None:
    from quill.ui.weather import home_views

    frame = build()
    for command, view in (
        ("weather.recent_rain", "recent_rain"),
        ("weather.flood_risk", "flood_risk"),
        ("weather.storms_nearby", "storms_nearby"),
    ):
        frame.commands.run(command)
        assert home_views.selected_view(frame) == view


_ONE_PLACE = (
    "weather_right_now",
    "weather_forecast_discussion",
    "weather_hazard_outlook",
    "weather_uv_index",
    "weather_usual_temperature",
    "weather_severe_outlook",
    "weather_tropical_storms",
    "weather_around_me",
    "weather_next_hours",
    "listen_local_noaa_radio",
)


@pytest.mark.parametrize("command", _ONE_PLACE)
def test_each_command_answers_for_the_place_showing(build, command: str) -> None:
    frame = build()
    frame._home_choice.SetSelection(1)
    getattr(frame, command)()
    assert "Denver" in frame.said[-1] and "Tucson" not in frame.said[-1]


def test_quick_weather_still_follows_the_primary_place(build) -> None:
    frame = build()
    frame._home_choice.SetSelection(1)
    frame.weather_quick()
    assert frame.said == ["Getting weather for Tucson."]


def test_should_i_go_out_asks_about_the_place_showing(build) -> None:
    frame = build()
    frame._home_choice.SetSelection(1)
    frame._weather_ai_with_report(lambda _report: None)
    assert frame.said == ["Getting weather for Denver."]


def test_watch_this_place_is_the_place_showing(build) -> None:
    from quill.core.weather import monitor

    frame = build()
    frame.home_show_place(1)
    frame.toggle_weather_current_place()
    denver = frame._home_places[1].id
    assert monitor.load_config(frame._weather_data_dir()).muted_ids == [denver]
    assert not frame._weather_watch_item.IsChecked()
    frame.home_show_place(0)
    assert frame._weather_watch_item.IsChecked()  # Tucson is watched


def test_windows_with_a_place_box_open_on_the_place_showing(build, monkeypatch) -> None:
    from quill.ui.weather import history_dialog, past_date_dialog, weather_center_dialog

    frame = build()
    frame._home_choice.SetSelection(1)
    seen: list[str] = []
    for module, name in (
        (past_date_dialog, "PastDateDialog"),
        (history_dialog, "WeatherHistoryDialog"),
        (weather_center_dialog, "WeatherCenterDialog"),
    ):

        class Opened:
            def __init__(self, *_args: Any, place_id: str = "", **_kwargs: Any) -> None:
                seen.append(place_id)

            def show(self, **_kwargs: Any) -> None: ...

        monkeypatch.setattr(module, name, Opened)
    frame.open_weather_past_date()
    frame.open_weather_history()
    frame.open_weather_center_lists()
    assert seen == [frame._home_places[1].id] * 3


def test_opening_weather_center_on_a_place_does_not_make_it_primary(build, tmp_path) -> None:
    from quill.ui.weather.weather_center_dialog import WeatherCenterDialog

    frame = build()
    center = WeatherCenterDialog(
        frame.frame,
        data_dir=tmp_path,
        task_manager=frame._task_manager,
        safe_mode=True,
        place_id=frame._home_places[1].id,
    )
    try:
        center._reload_location_choice()  # as after each report
        assert center._location_choice.GetStringSelection() == "Denver"
        assert loc_store.load_locations(tmp_path).primary().label == "Tucson"
    finally:
        center._win.Destroy()
