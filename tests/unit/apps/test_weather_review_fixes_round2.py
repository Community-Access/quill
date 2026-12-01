"""Seven more Weather bugs from the 3.0.0 documentation pass (3932-3938).

Each test names its bug and was written to fail on the code that shipped.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core import settings_recovery
from quill.core.weather import alert_source_registry, monitor
from quill.core.weather import locations as loc_store
from quill.core.weather import settings as settings_mod
from quill.core.weather.models import WeatherAlert, WeatherLocation

wx = pytest.importorskip("wx")


# -- 3935: never "all clear" in the start summary -------------------------------


def test_3935_the_multi_place_summary_never_says_all_clear() -> None:
    said = monitor.start_summary_multi(
        {"Tucson": 0, "Boston": 0, "Reno": 0}, monitor.MonitorConfig()
    )
    assert "all clear" not in said.lower()
    assert "No active alerts right now." in said


def test_3935_the_single_place_summary_still_says_no_active_alerts() -> None:
    said = monitor.start_summary_multi({"Tucson": 0}, monitor.MonitorConfig())
    assert "all clear" not in said.lower()
    assert "No active alerts right now." in said


# -- 3932: a damaged settings or watch file is kept, said once, never overwritten --


@pytest.fixture
def fresh_recovery():
    settings_recovery._forget()
    yield
    settings_recovery._forget()


@pytest.mark.parametrize(
    ("name", "load"),
    [
        ("weather_settings.json", settings_mod.load_settings),
        ("weather_monitor.json", monitor.load_config),
    ],
)
def test_3932_a_file_that_is_not_json_is_kept_beside_itself(
    tmp_path: Path, fresh_recovery, name: str, load: Any
) -> None:
    path = tmp_path / name
    path.write_text("{", encoding="utf-8")
    load(tmp_path)
    kept = list(tmp_path.glob(f"{path.stem}.damaged-*"))
    assert len(kept) == 1
    assert kept[0].read_text(encoding="utf-8") == "{"
    assert "could not be read" in settings_recovery.take_notice("Quill Weather")


def test_3932_a_healthy_file_makes_no_copy_and_no_notice(tmp_path: Path, fresh_recovery) -> None:
    settings_mod.save_settings(tmp_path, settings_mod.WeatherSettings(temperature_unit="C"))
    assert settings_mod.load_settings(tmp_path).temperature_unit == "C"
    assert list(tmp_path.glob("*.damaged-*")) == []
    assert settings_recovery.take_notice("Quill Weather") == ""


def test_3932_no_file_at_all_is_not_damage(tmp_path: Path, fresh_recovery) -> None:
    settings_mod.load_settings(tmp_path)
    monitor.load_config(tmp_path)
    assert list(tmp_path.glob("*.damaged-*")) == []
    assert settings_recovery.take_notice("Quill Weather") == ""


# -- 3933: the live watch merges Quillin-contributed alerts -----------------------


@pytest.fixture
def one_source():
    alert_source_registry.clear_sources()
    alert_source_registry.register_source(
        "test", lambda: [{"id": "q1", "event": "Community Advisory", "severity": "Minor"}]
    )
    yield
    alert_source_registry.clear_sources()


def test_3933_merge_into_adds_contributed_alerts_once(one_source) -> None:
    feed = [WeatherAlert(id="nws1", event="Flood Watch")]
    merged = alert_source_registry.merge_into(feed)
    assert [a.id for a in merged] == ["nws1", "q1"]
    assert [a.id for a in alert_source_registry.merge_into(merged)] == ["nws1", "q1"]
    assert [a.id for a in feed] == ["nws1"]  # the feed's own list is untouched


def test_3933_with_no_sources_nothing_changes() -> None:
    alert_source_registry.clear_sources()
    feed = [WeatherAlert(id="nws1", event="Flood Watch")]
    assert alert_source_registry.merge_into(feed) == feed


class _Now:
    """Runs a submitted task at once, handing its result to the callbacks."""

    def __init__(self) -> None:
        self.results: list[object] = []

    def submit(self, _name, work, *, on_success=None, on_failure=None):
        self.results.append(work())

    def shutdown(self, *_a, **_k) -> None:
        pass


@pytest.fixture
def weather(tmp_path, monkeypatch, wx_session_app):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    from quill.apps.weather import WeatherAppFrame

    frame = WeatherAppFrame(safe_mode=True)
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    frame.said = said
    try:
        yield frame
    finally:
        WeatherAppFrame._weather_app_shutdown(frame)
        if frame.frame:
            frame.frame.Destroy()


def test_3933_the_live_poll_merges_what_a_quillin_contributes(
    weather, monkeypatch, one_source
) -> None:
    from quill.core.weather import alert_sources

    monkeypatch.setattr(
        alert_sources,
        "fetch_alerts",
        lambda *a, **k: [WeatherAlert(id="nws1", event="Flood Watch")],
    )
    tasks = _Now()
    weather._task_manager = tasks
    weather._weather_monitor_locations = [WeatherLocation("Home", 32.2, -110.9, id="h")]
    monkeypatch.setattr(weather, "_weather_locations_to_poll", lambda locs: locs)
    weather._weather_monitor_poll()
    (result,) = tasks.results
    assert [a.id for a in result] == ["nws1", "q1"]


def test_3933_a_failed_fetch_stays_a_failure(weather, monkeypatch, one_source) -> None:
    from quill.core.weather import alert_sources

    def boom(*_a, **_k):
        raise RuntimeError("down")

    monkeypatch.setattr(alert_sources, "fetch_alerts", boom)
    tasks = _Now()
    weather._task_manager = tasks
    weather._weather_monitor_locations = [WeatherLocation("Home", 32.2, -110.9, id="h")]
    monkeypatch.setattr(weather, "_weather_locations_to_poll", lambda locs: locs)
    weather._weather_monitor_poll()
    assert isinstance(tasks.results[0], Exception)


# -- 3934 and 3936: the NOAA rows -------------------------------------------------


class _Registry:
    def __init__(self) -> None:
        self.ids: list[str] = []
        self.titles: dict[str, str] = {}

    def try_register(self, command_id, title, _handler, _binding, feature_id=""):
        self.ids.append(command_id)
        self.titles[command_id] = title


class _Host:
    """Just enough host for ``register_weather_commands``."""

    def __init__(self, *, noaa_on: bool, can_play: bool) -> None:
        self.commands = _Registry()
        self._noaa_on = noaa_on
        self._NOAA_CAN_PLAY = can_play

    def _binding_for(self, _command_id: str) -> None:
        return None

    def _weather_area_enabled(self, area_id: str) -> bool:
        return self._noaa_on if area_id == "noaa_radio" else True

    def __getattr__(self, name: str) -> Any:
        return lambda *a, **k: None


def test_3934_no_noaa_commands_when_the_area_is_off() -> None:
    from quill.apps.weather_commands import register_weather_commands

    host = _Host(noaa_on=False, can_play=True)
    register_weather_commands(host)
    assert "weather.now" in host.commands.ids
    assert "weather.noaa_listen" not in host.commands.ids
    assert "weather.noaa_update" not in host.commands.ids


def test_3934_the_noaa_commands_are_there_when_the_area_is_on() -> None:
    from quill.apps.weather_commands import register_weather_commands

    host = _Host(noaa_on=True, can_play=True)
    register_weather_commands(host)
    assert "weather.noaa_listen" in host.commands.ids
    assert "weather.noaa_update" in host.commands.ids


def test_3936_a_host_that_cannot_play_does_not_say_listen() -> None:
    from quill.apps.weather_commands import register_weather_commands

    host = _Host(noaa_on=True, can_play=False)
    register_weather_commands(host)
    assert "Listen" not in host.commands.titles["weather.noaa_listen"]
    assert "Find" in host.commands.titles["weather.noaa_listen"]
    playing = _Host(noaa_on=True, can_play=True)
    register_weather_commands(playing)
    assert "Listen" in playing.commands.titles["weather.noaa_listen"]


def _menu_labels(menu_bar) -> list[str]:
    labels: list[str] = []

    def walk(menu) -> None:
        for item in menu.GetMenuItems():
            if item.GetSubMenu() is not None:
                walk(item.GetSubMenu())
            elif not item.IsSeparator():
                labels.append(item.GetItemLabel())

    for index in range(menu_bar.GetMenuCount()):
        walk(menu_bar.GetMenu(index))
    return labels


def test_3936_quill_weather_menu_says_find_not_listen(weather) -> None:
    labels = _menu_labels(weather.frame.GetMenuBar())
    noaa = [lbl for lbl in labels if "NOAA Weather Radio Station" in lbl or "Local NOAA" in lbl]
    assert noaa, labels
    assert not any(lbl.startswith("&Listen to your Local NOAA") for lbl in noaa)
    assert any("Find your Local NOAA Weather &Radio Station" in lbl for lbl in noaa)


# -- 3937: Test Alert plays the sound chosen for a severity -------------------------


def test_3937_test_alert_plays_the_sound_chosen_for_its_severity(
    weather, monkeypatch, tmp_path: Path
) -> None:
    from quill.platform import alert_sound

    played: list[tuple[str, int]] = []
    monkeypatch.setattr(
        alert_sound, "play_alert_sound", lambda path, repeat=1: played.append((path, repeat))
    )
    monkeypatch.setattr(weather, "_show_weather_toast", lambda *a, **k: None)
    monkeypatch.setattr(weather, "_show_message_box", lambda *a, **k: 0)
    monkeypatch.setattr(weather, "_weather_open_alert_window", lambda *a, **k: True)
    weather.weather_test_alert("Extreme", {"Extreme": "siren.wav", "Minor": "chime.wav"})
    assert played and played[0][0] == "siren.wav"
    played.clear()
    weather.weather_test_alert("Minor", {"Extreme": "siren.wav", "Minor": "chime.wav"})
    assert played[0][0] == "chime.wav"


def test_3937_the_plain_menu_test_alert_still_uses_the_settings_sound(weather, monkeypatch) -> None:
    from quill.platform import alert_sound

    played: list[str] = []
    monkeypatch.setattr(alert_sound, "play_alert_sound", lambda path, repeat=1: played.append(path))
    monkeypatch.setattr(weather, "_show_weather_toast", lambda *a, **k: None)
    monkeypatch.setattr(weather, "_show_message_box", lambda *a, **k: 0)
    monkeypatch.setattr(weather, "_weather_open_alert_window", lambda *a, **k: True)
    weather.weather_test_alert()
    assert played == [""]


def test_3937_the_alert_choices_test_button_sends_severity_and_unsaved_sounds(tmp_path) -> None:
    from quill.ui.weather.alert_choices_dialog import AlertChoicesDialog

    calls: list[tuple] = []
    dlg = AlertChoicesDialog(
        None,
        data_dir=tmp_path,
        places=[("home", "Home")],
        announce_cb=lambda _m: None,
        test_alert_cb=lambda severity, sounds: calls.append((severity, sounds)),
    )
    try:
        dlg._sound_paths["Extreme"] = "siren.wav"
        dlg._sample.SetSelection(0)
        dlg._run_test_alert()
    finally:
        dlg.dialog.Destroy()
    assert len(calls) == 1
    severity, sounds = calls[0]
    assert severity in {"Extreme", "Severe", "Moderate", "Minor", "Unknown"}
    assert sounds.get("Extreme") == "siren.wav"


# -- 3938: the first place saved in a running app starts the watch -------------------


def test_3938_a_first_place_saved_while_running_starts_the_watch(
    weather, monkeypatch, tmp_path: Path
) -> None:
    from quill.apps import weather_first_task

    started: list[bool] = []

    def fake_start(*, announce: bool = True) -> None:
        started.append(announce)
        monitor.save_config(tmp_path, monitor.MonitorConfig(enabled=True))  # as a real start does

    monkeypatch.setattr(weather, "start_weather_monitoring", fake_start)
    weather._safe_mode = False
    weather._weather_app_startup_monitoring()  # launch with no place: nothing starts
    assert started == []
    store = loc_store.load_locations(tmp_path)
    store.add(WeatherLocation("Home", 32.2, -110.9))
    loc_store.save_locations(tmp_path, store)
    weather_first_task.start_for_first_place(weather)  # the window coming back to the front
    assert started == [True]
    weather_first_task.start_for_first_place(weather)
    assert started == [True]  # once


def test_3938_a_watch_the_user_turned_off_stays_off(weather, monkeypatch, tmp_path: Path) -> None:
    from quill.apps import weather_first_task

    started: list[bool] = []
    monkeypatch.setattr(
        weather, "start_weather_monitoring", lambda *, announce=True: started.append(announce)
    )
    weather._safe_mode = False
    cfg = monitor.MonitorConfig(enabled=False)
    monitor.save_config(tmp_path, cfg)
    store = loc_store.load_locations(tmp_path)
    store.add(WeatherLocation("Home", 32.2, -110.9))
    loc_store.save_locations(tmp_path, store)
    weather_first_task.start_for_first_place(weather)
    assert started == []


def test_3938_the_window_coming_back_looks_for_a_first_place(weather, wx_call_after) -> None:
    from quill.apps import weather_first_task

    calls = wx_call_after(lambda fn, *a: None)
    weather_first_task._on_activate(weather, wx.ActivateEvent(wx.wxEVT_ACTIVATE, True))
    assert weather_first_task.start_for_first_place in [fn for fn, _a, _k in calls.calls]
