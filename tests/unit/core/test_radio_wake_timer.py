"""Tests for the wake-up timer's pure logic and persistence."""

from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path

from quill.core.radio import wake_timer
from quill.core.radio.models import RadioStation
from quill.core.radio.wake_timer import (
    WakeUpSetting,
    load_wake_setting,
    parse_time_of_day,
    save_wake_setting,
    should_fire,
)

_STATION = RadioStation(name="WQXR", stream_url="https://wqxr.example.com")


def _setting(**overrides: object) -> WakeUpSetting:
    values: dict = {
        "enabled": True,
        "time_of_day": "07:00",
        "recurrence": "daily",
        "station": _STATION,
    }
    values.update(overrides)
    return WakeUpSetting(**values)


def test_parse_time_of_day_accepts_24h_and_12h() -> None:
    assert parse_time_of_day("07:30") == "07:30"
    assert parse_time_of_day("7:30 AM") == "07:30"
    assert parse_time_of_day("10 pm") == "22:00"
    assert parse_time_of_day("half past") == ""


def test_should_fire_only_in_the_window_and_once_per_day() -> None:
    setting = _setting()
    assert should_fire(setting, datetime(2026, 7, 15, 7, 0)) is True
    assert should_fire(setting, datetime(2026, 7, 15, 7, 4)) is True
    # Way past the window (app opened at night) must NOT retro-fire.
    assert should_fire(setting, datetime(2026, 7, 15, 21, 30)) is False
    # Before the time: no.
    assert should_fire(setting, datetime(2026, 7, 15, 6, 59)) is False
    # Already fired today: no.
    fired = _setting(last_fired_date="2026-07-15")
    assert should_fire(fired, datetime(2026, 7, 15, 7, 1)) is False


def test_should_fire_requires_ready_setting() -> None:
    assert should_fire(_setting(enabled=False), datetime(2026, 7, 15, 7, 0)) is False
    assert should_fire(_setting(station=None), datetime(2026, 7, 15, 7, 0)) is False
    assert should_fire(_setting(time_of_day=""), datetime(2026, 7, 15, 7, 0)) is False


def test_round_trip_and_defaults(tmp_path: Path) -> None:
    assert load_wake_setting(tmp_path).enabled is False
    setting = _setting(recurrence="once")
    save_wake_setting(tmp_path, setting)
    loaded = load_wake_setting(tmp_path)
    assert loaded.enabled is True
    assert loaded.time_of_day == "07:00"
    assert loaded.recurrence == "once"
    assert loaded.station is not None and loaded.station.name == "WQXR"


def test_spoken_summary_reads_naturally() -> None:
    assert "every day at 07:00" in _setting().spoken_summary()
    assert WakeUpSetting().spoken_summary() == "No wake-up timer is set."


def _stop_and_join(watcher: wake_timer.WakeUpWatcher) -> None:
    # The app's shutdown only signals the daemon. A test must also wait for
    # its in-flight check, before pytest restores the module's patched clock
    # or callbacks and the next test starts another watcher.
    watcher.shutdown()
    watcher._thread.join(2)
    assert not watcher._thread.is_alive()


def _freeze_clock(monkeypatch) -> str:
    # The assertions span multiple ticks, including when CI runs at midnight.
    class Morning(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 12, 7, 0, tzinfo=tz)

    monkeypatch.setattr(wake_timer, "datetime", Morning)
    monkeypatch.setattr(wake_timer, "_CHECK_SECONDS", 0.01)
    return "07:00"


def test_teardown_joins_a_check_already_in_flight(tmp_path: Path, monkeypatch) -> None:
    # Force an in-flight old check; teardown must not return until the thread
    # is gone and can no longer reach the next test's patched clock/callback.
    monkeypatch.setattr(wake_timer, "_CHECK_SECONDS", 0.01)
    entered, release = threading.Event(), threading.Event()
    woken: list[RadioStation] = []

    def can_run() -> bool:
        entered.set()
        assert release.wait(2)
        return False

    watcher = wake_timer.WakeUpWatcher(tmp_path, on_wake=woken.append, can_run=can_run)

    def let_check_finish() -> None:
        assert watcher._stop.wait(2)
        release.set()

    releaser = threading.Thread(target=let_check_finish)
    releaser.start()
    try:
        assert entered.wait(2)
        _stop_and_join(watcher)
        assert not watcher._thread.is_alive()
        assert woken == []
    finally:
        release.set()
        _stop_and_join(watcher)
        releaser.join(2)
        assert not releaser.is_alive()


def test_watcher_does_not_fire_while_automatic_runtime_is_disabled(
    tmp_path: Path, monkeypatch
) -> None:
    save_wake_setting(
        tmp_path,
        _setting(time_of_day=_freeze_clock(monkeypatch), recurrence="once"),
    )
    checked, allowed, fired = threading.Event(), threading.Event(), threading.Event()
    woken: list[RadioStation] = []

    def can_run() -> bool:
        enabled = allowed.is_set()
        if not enabled:
            checked.set()
        return enabled

    def wake(station: RadioStation) -> None:
        woken.append(station)
        fired.set()

    watcher = wake_timer.WakeUpWatcher(tmp_path, on_wake=wake, can_run=can_run)
    try:
        assert checked.wait(5)
        assert woken == []
        assert load_wake_setting(tmp_path).enabled
        allowed.set()
        assert fired.wait(5)
        assert woken == [_STATION]
        assert not load_wake_setting(tmp_path).enabled
    finally:
        _stop_and_join(watcher)


def test_cancel_in_another_window_wins_before_playback(tmp_path: Path, monkeypatch) -> None:
    save_wake_setting(tmp_path, _setting(time_of_day=_freeze_clock(monkeypatch)))
    checked_again = threading.Event()
    cancellation_written = threading.Event()
    cancelled = WakeUpSetting()
    woken: list[RadioStation] = []
    due_date = wake_timer._due_date

    def cancel_when_due(setting: WakeUpSetting, now: datetime) -> str:
        day = due_date(setting, now)
        if day:
            assert save_wake_setting(tmp_path, cancelled)
            cancellation_written.set()
        elif cancellation_written.is_set() and setting == cancelled:
            checked_again.set()
        return day

    monkeypatch.setattr(wake_timer, "_due_date", cancel_when_due)
    watcher = wake_timer.WakeUpWatcher(tmp_path, on_wake=woken.append)
    try:
        assert checked_again.wait(5)
        assert woken == []
        assert load_wake_setting(tmp_path) == cancelled
    finally:
        _stop_and_join(watcher)


def test_failed_save_does_not_kill_watcher_or_start_uncommitted_alarm(
    tmp_path: Path, monkeypatch
) -> None:
    from quill.core import storage

    save_wake_setting(tmp_path, _setting(time_of_day=_freeze_clock(monkeypatch)))
    persisted: list[bool] = []
    fired = threading.Event()
    write = storage.write_json_atomic
    attempts = 0

    def busy_once(*args, **kwargs) -> None:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise PermissionError("profile busy")
        write(*args, **kwargs)

    def wake(_station: RadioStation) -> None:
        persisted.append(bool(load_wake_setting(tmp_path).last_fired_date))
        fired.set()

    monkeypatch.setattr(storage, "write_json_atomic", busy_once)
    watcher = wake_timer.WakeUpWatcher(tmp_path, on_wake=wake)
    try:
        assert fired.wait(5)
        assert attempts == 2
        assert persisted == [True]
    finally:
        _stop_and_join(watcher)


def test_loaded_time_is_normalized_and_invalid_times_do_not_fire(tmp_path: Path) -> None:
    morning = datetime(2026, 7, 15, 7)
    save_wake_setting(tmp_path, _setting(time_of_day="7:00"))
    assert load_wake_setting(tmp_path).time_of_day == "07:00"
    assert should_fire(_setting(time_of_day="7:00"), morning)
    save_wake_setting(tmp_path, _setting(time_of_day="06:60"))
    assert not load_wake_setting(tmp_path).is_ready
    assert not should_fire(_setting(time_of_day="06:60"), morning)


def test_midnight_grace_window_belongs_to_the_previous_date() -> None:
    setting = _setting(time_of_day="23:58")
    assert should_fire(setting, datetime(2027, 1, 1, 0, 3))
    assert not should_fire(setting, datetime(2027, 1, 1, 0, 4))
    setting.last_fired_date = "2026-12-31"
    assert not should_fire(setting, datetime(2027, 1, 1, 0, 1))


def test_watcher_claims_sunday_after_midnight_and_still_fires_monday_night(
    tmp_path: Path, monkeypatch
) -> None:
    monday = datetime(2026, 12, 14)
    now = monday.replace(minute=1)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    monkeypatch.setattr(wake_timer, "datetime", Clock)
    monkeypatch.setattr(wake_timer, "_CHECK_SECONDS", 600)
    save_wake_setting(tmp_path, _setting(time_of_day="23:58"))
    dates = []
    watcher = wake_timer.WakeUpWatcher(
        tmp_path, on_wake=lambda station: dates.append(load_wake_setting(tmp_path).last_fired_date)
    )
    try:
        watcher._check_once()
        watcher._check_once()
        assert dates == ["2026-12-13"]
        now = monday.replace(hour=23, minute=58)
        watcher._check_once()
        watcher._check_once()
        assert dates == ["2026-12-13", "2026-12-14"]
    finally:
        _stop_and_join(watcher)


def test_daylight_saving_gap_and_repeated_hour_follow_real_minutes() -> None:
    from zoneinfo import ZoneInfo

    eastern = ZoneInfo("America/New_York")
    spring = datetime(2026, 3, 8, 3, 1, tzinfo=eastern)
    assert should_fire(_setting(time_of_day="01:58"), spring)
    assert not should_fire(_setting(time_of_day="02:58"), spring)  # skipped hour
    fall = datetime(2026, 11, 1, 1, 1, fold=1, tzinfo=eastern)
    assert should_fire(_setting(time_of_day="01:58"), fall)
    assert not should_fire(_setting(time_of_day="00:58"), fall)
    repeated = _setting(time_of_day="01:01", last_fired_date="2026-11-01")
    assert not should_fire(repeated, fall)
