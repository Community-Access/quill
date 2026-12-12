"""Stored Radio schedule entries and their validation on load."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

Recurrence = Literal["once", "daily", "weekly"]


@dataclass(slots=True)
class RecordingScheduleEntry:
    """One scheduled recording.

    ``run_at`` is an ISO ``YYYY-MM-DDTHH:MM`` moment for ``"once"``; for
    ``"daily"``/``"weekly"`` only its ``HH:MM`` time-of-day is read. ``weekday``
    (0=Monday..6=Sunday) only matters for ``"weekly"``. ``timezone`` is an IANA
    zone name (e.g. ``"America/New_York"``); empty means the machine's local
    time, and the entry's wall-clock time is interpreted in that zone so a
    Pacific user can record an Eastern show at the right local moment.
    ``last_fired_date`` (an ISO date in the entry's zone) guards against firing
    more than once for the same day -- for ``"once"`` it also means "already
    used," and R2 additionally sets ``enabled=False`` on a successful once-fire.
    ``folder`` is where this schedule's recordings are saved; empty means the
    recordings folder from Recording Settings (quill-radio #21).
    """

    id: str
    station_name: str
    stream_url: str
    recurrence: Recurrence
    run_at: str
    weekday: int = -1
    duration_minutes: int = 60
    timezone: str = ""
    enabled: bool = True
    last_fired_date: str = ""
    folder: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "station_name": self.station_name,
            "stream_url": self.stream_url,
            "recurrence": self.recurrence,
            "run_at": self.run_at,
            "weekday": self.weekday,
            "duration_minutes": self.duration_minutes,
            "timezone": self.timezone,
            "enabled": self.enabled,
            "last_fired_date": self.last_fired_date,
            "folder": self.folder,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> RecordingScheduleEntry | None:
        entry_id = str(data.get("id", "")).strip()
        station_name = str(data.get("station_name", "")).strip()
        stream_url = str(data.get("stream_url", "")).strip()
        run_at = str(data.get("run_at", "")).strip()
        recurrence = str(data.get("recurrence", "once"))
        if not entry_id or not station_name or not stream_url or not run_at:
            return None
        if recurrence not in ("once", "daily", "weekly"):
            recurrence = "once"
        # Keep a damaged row visible for correction, but never guess when
        # or how long to record. Missing durations keep the legacy default.
        enabled = bool(data.get("enabled", True))
        day = data.get("weekday", -1)
        length = data.get("duration_minutes", 60)
        weekday = (
            int(day)
            if isinstance(day, (int, float)) and not isinstance(day, bool) and day in range(7)
            else -1
        )
        if recurrence == "weekly" and weekday < 0:
            enabled = False
        if (
            isinstance(length, (int, float))
            and not isinstance(length, bool)
            and 1 <= length <= (datetime.max - datetime.min).days * 1440
        ):
            duration = int(length)
        else:
            duration = 60
            enabled = False
        return cls(
            id=entry_id,
            station_name=station_name,
            stream_url=stream_url,
            recurrence=recurrence,  # type: ignore[arg-type]
            run_at=run_at,
            weekday=weekday,
            duration_minutes=duration,
            timezone=str(data.get("timezone", "")).strip(),
            enabled=enabled,
            last_fired_date=str(data.get("last_fired_date", "")),
            folder=str(data.get("folder", "") or "").strip(),
        )
