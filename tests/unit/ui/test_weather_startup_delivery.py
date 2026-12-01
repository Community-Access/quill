"""The start of the watch, end to end through the Weather mixin (2026-12-01).

Reported: Quill Weather started at 06:24 while a Wind Advisory had been in
effect since 02:16 and said only "1 active alert right now", over the window
opening. Now an alert no earlier session told opens the Weather Alert window
with the sound and is then recorded as told; one already told is named in the
start summary, which waits for the main window's focus and for any alert window
to close; and Weather > Test Alert opens the same window.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.sound_events import SoundEvent
from quill.core.weather import alert_rules as ar
from quill.core.weather import alert_rules_store, monitor
from quill.core.weather.models import WeatherAlert
from quill.ui import main_frame_weather_watch as watch
from quill.ui.main_frame_weather import WeatherMixin


class _Wx:
    """Just enough wx: CallLater is recorded, and run on demand."""

    Frame = object

    def __init__(self) -> None:
        self.later: list[tuple[int, Any, tuple[Any, ...]]] = []

    def CallLater(self, ms: int, fn: Any, *args: Any) -> None:  # noqa: N802 - wx's name
        self.later.append((ms, fn, args))

    def run_later(self) -> None:
        pending, self.later = self.later, []
        for _ms, fn, args in pending:
            fn(*args)


class _Window:
    """Stands in for WeatherAlertWindow, recording what it was given."""

    def __init__(self) -> None:
        self.alive = True
        self.batches: list[tuple[list[str], str, bool]] = []

    def is_active(self) -> bool:
        return True


class _Host(WeatherMixin):
    def __init__(self, data_dir: Path) -> None:
        self._data_dir = data_dir
        self._wx = _Wx()
        self.location = SimpleNamespace(id="loc1", label="Tucson")
        self.state = monitor.MonitorState()
        self._weather_monitor_states = {"loc1": self.state}
        self._weather_monitor_config = monitor.MonitorConfig()
        self._weather_monitor_paused = False
        self._weather_monitor_round_pending = 1
        self._weather_monitor_round_active = False
        self._weather_monitor_baseline_counts: dict[str, int] = {}
        self._weather_monitor_unchecked: dict[str, str] = {}
        self._weather_monitor_hidden = 0
        self._weather_monitor_locations: list[Any] = []
        self._weather_monitor_timer = None
        self._safe_mode = False
        self.spoken: list[tuple[str, bool]] = []
        self.sounds: list[str] = []
        self.toasts: list[str] = []
        self.windows: list[tuple[list[str], str, bool]] = []

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        self.spoken.append((message, force))

    def _play_weather_alert_sound(self, severity: str = "", sounds: Any = None) -> None:
        self.sounds.append(severity)

    def _show_weather_toast(self, title: str, body: str) -> None:
        self.toasts.append(title)

    def _weather_data_dir(self) -> Any:  # type: ignore[override]
        return self._data_dir

    def _weather_open_alert_window(
        self, alerts: list[Any], place: str, *, test: bool = False, interrupt: bool = False
    ) -> bool:
        self.windows.append(([a.event for a in alerts], place, test))
        window = getattr(self, "_weather_alert_window", None) or _Window()
        self._weather_alert_window = window
        return True

    def poll(self, alerts: list[WeatherAlert]) -> None:
        self._weather_monitor_round_pending = 1
        self._weather_monitor_poll_done(self.location, alerts)


WIND = WeatherAlert(
    id="wind",
    event="Wind Advisory",
    severity="Moderate",
    urgency="Expected",
    ends="2026-12-02T11:00:00-07:00",
)


@pytest.fixture
def host(tmp_path: Path) -> _Host:
    return _Host(tmp_path)


def test_an_alert_never_told_is_windowed_with_its_sound_and_then_recorded(host: _Host) -> None:
    host.poll([WIND])
    assert host.windows == [(["Wind Advisory"], "Tucson", False)]
    assert host.sounds == ["Moderate"]
    assert host.toasts == []  # the window carries it; the toast is only the fallback
    assert not any("Wind Advisory" in m for m, _f in host.spoken)  # GATE-13
    assert monitor.load_notified_ids(host._data_dir) == {"wind"}


def test_an_alert_told_in_an_earlier_session_is_named_not_windowed(host: _Host) -> None:
    monitor.save_notified_ids(host._data_dir, {"wind"})
    host.poll([WIND])
    assert host.windows == [] and host.sounds == []
    assert host.spoken == []  # the summary waits for the main window's focus
    host._wx.run_later()
    (said, _force) = host.spoken[-1]
    assert said.startswith("Weather monitoring on for Tucson. Active: Wind Advisory until 11 AM ")
    assert "1 active alert" not in said


def test_the_record_is_read_before_the_baseline_overwrites_it(host: _Host) -> None:
    monitor.save_notified_ids(host._data_dir, {"old"})
    host.poll([WIND])
    assert host.windows  # "wind" was not in the earlier record
    host.windows.clear()
    host.state.primed = False  # a second place's baseline in the same watch
    host.poll([WIND])
    assert host.windows == []  # told now, so not windowed twice


def test_a_hidden_alert_is_neither_windowed_nor_counted(host: _Host) -> None:
    alert_rules_store.save_choices(
        host._data_dir, ar.AlertChoices(general=ar.RuleSet(ar.Selection("essentials")))
    )
    quiet = WeatherAlert(id="heat", event="Heat Advisory", severity="Moderate")
    host.poll([quiet])
    assert host.windows == [] and host.sounds == []
    host._wx.run_later()
    said = host.spoken[-1][0]
    assert "No active alerts right now" in said
    assert "1 alert hidden by your settings" in said


def test_several_never_told_alerts_go_to_one_window_most_severe_first(host: _Host) -> None:
    tornado = WeatherAlert(
        id="tor", event="Tornado Warning", severity="Extreme", urgency="Immediate"
    )
    host.poll([WIND, tornado])
    assert host.windows == [(["Tornado Warning", "Wind Advisory"], "Tucson", False)]


def test_the_summary_waits_for_the_alert_window_to_close(host: _Host) -> None:
    host.poll([WIND])
    host._wx.run_later()  # the summary's delay ends while the alert window is open
    assert not any(m.startswith("Weather monitoring on") for m, _f in host.spoken)
    host._weather_alert_window.alive = False
    host._weather_alert_window_closed()
    host._wx.run_later()
    said = host.spoken[-1][0]
    assert said.startswith("Weather monitoring on for Tucson. Active: Wind Advisory until")


def test_the_summary_is_deferred_by_a_timer_so_the_tray_start_says_it_too(host: _Host) -> None:
    monitor.save_notified_ids(host._data_dir, {"wind"})
    host.poll([WIND])
    assert [ms for ms, _fn, _a in host._wx.later] == [watch.SUMMARY_DELAY_MS]


def test_a_later_new_alert_opens_the_window_and_plays_the_earcon(host: _Host, monkeypatch) -> None:
    from quill.ui import companion_cues

    cues: list[str] = []
    monkeypatch.setattr(companion_cues, "post_cue", cues.append)
    host.poll([])
    host.poll([WIND])
    assert host.windows == [(["Wind Advisory"], "Tucson", False)]
    assert cues == [SoundEvent.WEATHER_ALERT]


def test_no_window_falls_back_to_the_toast_and_the_spoken_line(host: _Host, monkeypatch) -> None:
    monkeypatch.setattr(host, "_weather_open_alert_window", lambda *a, **k: False)
    host.poll([WIND])
    assert host.toasts == ["Weather alert: Wind Advisory"]
    assert any("Wind Advisory" in m for m, _f in host.spoken)


def test_an_all_clear_is_still_spoken(host: _Host) -> None:
    host.poll([])
    host.poll([WIND])
    host.spoken.clear()
    host.poll([])
    assert any("cleared" in m for m, _f in host.spoken)


def test_test_alert_opens_the_window(host: _Host) -> None:
    host.weather_test_alert("Extreme")
    assert host.windows == [(["Test Alert"], "", True)]
    assert host.sounds == ["Extreme"]
    assert host.spoken == [] and host.toasts == []


def test_a_window_left_behind_another_program_is_announced_once(host: _Host) -> None:
    window = _Window()
    window.is_active = lambda: False  # type: ignore[method-assign]
    host._weather_alert_window = window
    host._weather_alert_focus_check(WIND, "Tucson", False, True)
    assert host.spoken == [
        (
            "Weather alert for Tucson: Wind Advisory. Its window is open behind this one; "
            "press Alt+Tab to find Weather Alert.",
            True,  # forced only when the alert itself interrupts
        )
    ]
    assert host.toasts == ["Weather alert: Wind Advisory"]  # in Windows' history too


def test_a_window_in_front_says_nothing_more(host: _Host) -> None:
    host._weather_alert_window = _Window()
    host._weather_alert_focus_check(WIND, "Tucson")
    assert host.spoken == [] and host.toasts == []


def test_a_summary_held_for_over_a_minute_is_dropped(host: _Host, monkeypatch) -> None:
    host.poll([WIND])
    host._weather_pending_summary_at -= watch.SUMMARY_STALE_SECONDS + 1
    host._weather_alert_window.alive = False
    host._weather_alert_window_closed()
    host._wx.run_later()
    assert not any(m.startswith("Weather monitoring on") for m, _f in host.spoken)


def test_the_real_window_opens_from_the_mixin(tmp_path: Path, wx_session_app, monkeypatch) -> None:
    import wx

    from quill.platform.windows import foreground

    monkeypatch.setattr(foreground, "force_foreground_window", lambda _h: None)

    class _RealHost(_Host):
        _weather_open_alert_window = WeatherMixin._weather_open_alert_window

    real = _RealHost(tmp_path)
    real._wx = wx
    real.frame = None
    try:
        assert real._weather_open_alert_window([WIND], "Tucson") is True
        first = real._weather_alert_window
        assert real._weather_open_alert_window([WIND], "Tucson") is True
        assert real._weather_alert_window is first  # one window, never a stack
        assert first.frame.GetTitle() == "Weather Alert: Wind Advisory"
    finally:
        first.frame.Destroy()
