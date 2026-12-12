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


def _freeze_clock(monkeypatch) -> str:
    # The assertions span multiple ticks, including when CI runs at midnight.
    class Morning(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 12, 7, 0, tzinfo=tz)

    monkeypatch.setattr(wake_timer, "datetime", Morning)
    monkeypatch.setattr(wake_timer, "_CHECK_SECONDS", 0.01)
    return "07:00"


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
        watcher.shutdown()


def test_cancel_in_another_window_wins_before_playback(tmp_path: Path, monkeypatch) -> None:
    save_wake_setting(tmp_path, _setting(time_of_day=_freeze_clock(monkeypatch)))
    checked_again = threading.Event()
    cancelled = WakeUpSetting()
    woken: list[RadioStation] = []

    def cancel_when_due(setting: WakeUpSetting, now: datetime) -> bool:
        if setting.enabled and not woken:
            save_wake_setting(tmp_path, cancelled)
            return should_fire(setting, now)
        checked_again.set()
        return False

    monkeypatch.setattr(wake_timer, "should_fire", cancel_when_due)
    watcher = wake_timer.WakeUpWatcher(tmp_path, on_wake=woken.append)
    try:
        assert checked_again.wait(5)
        assert woken == []
        assert load_wake_setting(tmp_path) == cancelled
    finally:
        watcher.shutdown()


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
        watcher.shutdown()
