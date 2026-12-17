"""The sleep timer's twin: start a station playing at a set time.

One configured wake-up (once or daily), persisted as atomic JSON, checked
by a lightweight background thread while the app runs. Deliberately honest
about its limits: QUILL (or standalone Quill Radio) must be running -- in
the tray is fine -- for the wake-up to fire; nothing is installed into the
OS task scheduler. wx-free, strict-typed.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from quill.core.radio.models import RadioStation

logger = logging.getLogger(__name__)

_FILE_NAME = "radio_wake_timer.json"
_CHECK_SECONDS = 20.0


@dataclass(slots=True)
class WakeUpSetting:
    """The single configured wake-up."""

    enabled: bool = False
    #: "HH:MM" 24-hour local time.
    time_of_day: str = ""
    #: "once" fires at the next occurrence then disables itself; "daily" repeats.
    recurrence: str = "once"
    station: RadioStation | None = None
    #: ISO date the wake-up last fired, so one occurrence never double-fires.
    last_fired_date: str = ""

    @property
    def is_ready(self) -> bool:
        return self.enabled and bool(self.time_of_day) and self.station is not None

    def spoken_summary(self) -> str:
        if not self.is_ready or self.station is None:
            return "No wake-up timer is set."
        cadence = "every day" if self.recurrence == "daily" else "once"
        return f"Wake up {cadence} at {self.time_of_day} with {self.station.display_name}."


def _store_path(data_dir: Path) -> Path:
    return data_dir / _FILE_NAME


def load_wake_setting(data_dir: Path) -> WakeUpSetting:
    try:
        raw = json.loads(_store_path(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return WakeUpSetting()
    if not isinstance(raw, dict):
        return WakeUpSetting()
    station_data = raw.get("station")
    station = RadioStation.from_dict(station_data) if isinstance(station_data, dict) else None
    recurrence = str(raw.get("recurrence", "once"))
    return WakeUpSetting(
        enabled=bool(raw.get("enabled", False)),
        time_of_day=parse_time_of_day(str(raw.get("time_of_day", ""))),
        recurrence=recurrence if recurrence in ("once", "daily") else "once",
        station=station,
        last_fired_date=str(raw.get("last_fired_date", "")),
    )


def save_wake_setting(
    data_dir: Path, setting: WakeUpSetting, *, expected: WakeUpSetting | None = None
) -> bool:
    """An explicit edit wins over a watcher that read the previous alarm."""
    from quill.core.file_lock import guarded_write
    from quill.core.storage import write_json_atomic

    path = _store_path(data_dir)
    with guarded_write(path, require_lock=True, timeout_s=0.25, stale_after_s=60):
        if expected is not None and load_wake_setting(data_dir) != expected:
            return False
        write_json_atomic(
            path,
            {
                "enabled": setting.enabled,
                "time_of_day": setting.time_of_day,
                "recurrence": setting.recurrence,
                "station": setting.station.to_dict() if setting.station is not None else None,
                "last_fired_date": setting.last_fired_date,
            },
        )
        return True


def parse_time_of_day(text: str) -> str:
    """Normalize a user-typed time to "HH:MM"; "" when it isn't one."""
    cleaned = text.strip()
    for fmt in ("%H:%M", "%I:%M %p", "%I %p"):
        try:
            return datetime.strptime(cleaned, fmt).strftime("%H:%M")
        except ValueError:
            continue
    return ""


def _due_date(setting: WakeUpSetting, now: datetime) -> str:
    """Return the local date of an unclaimed alarm in the five-minute grace window."""
    if not setting.is_ready:
        return ""
    target = parse_time_of_day(setting.time_of_day)
    if not target:
        return ""
    # Walk real minutes, including the current one, so a clock change cannot
    # invent a skipped time. A repeated hour still has just one claim per date.
    stamp = now.timestamp()
    for minutes_ago in range(6):
        local = datetime.fromtimestamp(stamp - 60 * minutes_ago, tz=now.tzinfo)
        if local.strftime("%H:%M") == target:
            day = local.date().isoformat()
            return day if day != setting.last_fired_date else ""
    return ""


def should_fire(setting: WakeUpSetting, now: datetime) -> bool:
    """Whether a wake-up is due and has not already fired for its scheduled date."""
    return bool(_due_date(setting, now))


class WakeUpWatcher:
    """Background thread that fires ``on_wake(station)`` at the set time.

    The callback runs on the watcher thread; hosts marshal to the UI thread
    themselves (the same contract as the recorder and scheduler)."""

    def __init__(
        self,
        data_dir: Path,
        *,
        on_wake: Callable[[RadioStation], None],
        can_run: Callable[[], bool] | None = None,
    ) -> None:
        self._data_dir = data_dir
        self._on_wake = on_wake
        self._can_run = can_run or (lambda: True)
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="quill-radio-wake-timer"
        )
        self._thread.start()

    def shutdown(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.wait(_CHECK_SECONDS):
            try:
                self._check_once()
            except Exception as error:  # noqa: BLE001 - one failed poll cannot end future alarms
                # Host exceptions can include station URLs or profile paths.
                logger.warning(
                    "Radio wake check failed (%s). Watching continues.", type(error).__name__
                )

    def _check_once(self) -> None:
        if not self._can_run():
            return
        setting = load_wake_setting(self._data_dir)
        due_date = _due_date(setting, datetime.now())
        if not due_date:
            return
        if not self._can_run() or self._stop.is_set():
            return
        fired = replace(
            setting,
            last_fired_date=due_date,
            enabled=setting.recurrence == "daily",
        )
        # A failed save leaves the alarm eligible for a later poll. Once claimed,
        # never replay it on a dispatch error: the host may already have queued it.
        if not save_wake_setting(self._data_dir, fired, expected=setting):
            return
        if setting.station is not None and self._can_run() and not self._stop.is_set():
            self._on_wake(setting.station)
