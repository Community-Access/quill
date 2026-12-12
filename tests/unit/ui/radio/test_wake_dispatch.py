"""Radio wakes after a transient host failure without dispatching an occurrence twice."""

from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.radio import wake_timer
from quill.core.radio.models import RadioStation
from quill.ui.main_frame_radio import RadioMixin


@pytest.mark.parametrize("failure", ["runtime", "dispatch"])
def test_watcher_survives_a_failed_host_callback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str, caplog: pytest.LogCaptureFixture
) -> None:
    station = RadioStation(name="Morning", stream_url="https://radio.invalid/")
    setting = wake_timer.WakeUpSetting(
        enabled=True, time_of_day="07:00", recurrence="daily", station=station
    )
    wake_timer.save_wake_setting(tmp_path, setting)
    days = iter([11, 11, 12])  # a second poll inside the first occurrence, then the next day

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, next(days, 12), 7, tzinfo=tz)

    monkeypatch.setattr(wake_timer, "datetime", Clock)
    monkeypatch.setattr(wake_timer, "_CHECK_SECONDS", 0.01)
    seen: list[str] = []
    done = threading.Event()
    failed = False

    def fail_once(where: str) -> None:
        nonlocal failed
        if failure == where and not failed:
            failed = True
            raise RuntimeError("synthetic private host detail")

    def can_run() -> bool:
        fail_once("runtime")
        return True

    def dispatch(_callback: object, _station: RadioStation) -> None:
        # A callback can already have queued playback by the time it raises.
        seen.append(wake_timer.load_wake_setting(tmp_path).last_fired_date)
        fail_once("dispatch")
        if seen[-1] == "2026-12-12":
            done.set()

    host = SimpleNamespace(_wx=SimpleNamespace(CallAfter=dispatch), _apply_radio_wake_up=object())
    watcher = wake_timer.WakeUpWatcher(
        tmp_path, can_run=can_run, on_wake=lambda item: RadioMixin._on_radio_wake_up(host, item)
    )
    try:
        assert done.wait(2)
        assert seen == ["2026-12-11", "2026-12-12"]
        assert "RuntimeError" in caplog.text
        assert "synthetic private host detail" not in caplog.text
    finally:
        watcher.shutdown()
        watcher._thread.join(2)
