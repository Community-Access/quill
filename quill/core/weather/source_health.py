"""Alert-source health, per source and per place (Quill Weather 3.0.0).

``feed_health`` answers "could Quill Weather check this place for alerts at
all?". When several services can speak for a place (the National Weather
Service, Environment Canada, MET Norway) this module remembers how each of them
did, so Alert Feed Status can say exactly which one is having trouble, and a
place no service covers is said to be uncovered rather than clear.

It reuses the alert feed's tracker for the bookkeeping (a failure never clears
the last known alerts, and is never an empty answer) and its thresholds and
failure classifier; only the words differ, because these services are not the
National Weather Service. Keyed ``source|lat,lon`` so it needs no place id: the
fetch happens far from the saved-places list.

wx-free and strict-typed. Persists to ``weather_source_health.json``.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any

from quill.core.weather import coverage
from quill.core.weather.feed_health import (
    FailureKind,
    FeedHealthTracker,
    FeedState,
    format_clock,
)
from quill.core.weather.models import WeatherAlert

logger = logging.getLogger(__name__)

_STORE_NAME = "weather_source_health.json"

_STATE_WORDS = {
    FeedState.NEVER: "Not checked yet",
    FeedState.HEALTHY: "Working",
    FeedState.DEGRADED: "Having trouble",
    FeedState.UNREACHABLE: "Cannot be reached",
    FeedState.CHECKS_OFF: "Network checks are off",
}

_KIND_REASON = {
    FailureKind.CONNECT: "could not connect, or the connection timed out",
    FailureKind.SERVICE: "it answered with an error, so it may be busy",
    FailureKind.UNREADABLE: "it sent a reply Quill Weather could not read",
    FailureKind.SAFE_MODE: "network checks are off in Safe Mode",
}


def _key(source: str, lat: float, lon: float) -> str:
    return f"{source}|{lat:.3f},{lon:.3f}"


class SourceHealth:
    def __init__(self, *, safe_mode: bool = False) -> None:
        self.tracker = FeedHealthTracker(safe_mode=safe_mode)
        #: Fetches record from worker threads while the UI thread saves.
        self._lock = threading.Lock()

    def record_success(
        self, source: str, lat: float, lon: float, alerts: list[WeatherAlert], now: float
    ) -> None:
        name = coverage.SOURCES[source].name
        with self._lock:
            self.tracker.record_success(_key(source, lat, lon), name, alerts, now)

    def record_failure(
        self, source: str, lat: float, lon: float, error: BaseException, now: float
    ) -> None:
        name = coverage.SOURCES[source].name
        with self._lock:
            self.tracker.record_failure(_key(source, lat, lon), name, error, now)

    def state_of(self, source: str, lat: float, lon: float, now: float) -> FeedState:
        return self.tracker.state_of(_key(source, lat, lon), now)

    def status_lines(self, places: list[tuple[str, float, float]], now: float) -> list[str]:
        """The "Alert services" section of Alert Feed Status. ``places`` are
        (label, latitude, longitude). A place with a single, working service
        adds nothing the place's own report does not already say, so it is only
        listed when a service is named that is not the National Weather Service,
        or when something is wrong. A place nothing covers is said to be so."""
        out: list[str] = []
        for label, lat, lon in places:
            sources = coverage.alert_sources_for(lat, lon)
            if not sources:
                out.append(f"  {label}: {coverage.no_alert_coverage_sentence()}")
                continue
            for source in sources:
                health = self.tracker.places.get(_key(source, lat, lon))
                if health is None:
                    continue
                state = self.state_of(source, lat, lon, now)
                if source == coverage.NWS and state is FeedState.HEALTHY:
                    continue
                line = f"  {label}, {coverage.SOURCES[source].name}: {_STATE_WORDS[state]}"
                if health.last_success is not None:
                    line += f". Last checked {format_clock(health.last_success, now)}"
                if health.consecutive_failures and health.last_failure_kind is not None:
                    line += f". Last failure: {_KIND_REASON[health.last_failure_kind]}"
                if source == coverage.METEOALARM:
                    line += (
                        ". MeteoAlarm is checked every 5 minutes while Quill Weather is "
                        "running; nothing is checked while it is not"
                    )
                out.append(line + ".")
        return ["Alert services by place", *out] if out else []

    def to_json(self) -> dict[str, Any]:
        with self._lock:
            return self.tracker.to_json()

    @classmethod
    def from_json(cls, raw: Any, *, safe_mode: bool = False) -> SourceHealth:
        health = cls(safe_mode=safe_mode)
        health.tracker = FeedHealthTracker.from_json(raw, safe_mode=safe_mode)
        return health


def load(data_dir: Path, *, safe_mode: bool = False) -> SourceHealth:
    """Missing or damaged reads as "not checked yet"; never raises."""
    import json

    path = data_dir / _STORE_NAME
    if not path.exists():
        return SourceHealth(safe_mode=safe_mode)
    try:
        return SourceHealth.from_json(
            json.loads(path.read_text(encoding="utf-8")), safe_mode=safe_mode
        )
    except (OSError, ValueError, TypeError) as exc:
        logger.warning("weather source health is unreadable (%s); starting fresh", exc)
        return SourceHealth(safe_mode=safe_mode)


def save(data_dir: Path, health: SourceHealth) -> None:
    """Atomic and best effort: bookkeeping never breaks a poll."""
    from quill.core.storage import write_json_atomic

    try:
        write_json_atomic(data_dir / _STORE_NAME, health.to_json())
    except OSError as exc:
        logger.warning("could not save weather source health: %s", exc)


_SHARED: dict[str, SourceHealth] = {}
_SHARED_LOCK = threading.Lock()


def shared(data_dir: Path, *, safe_mode: bool = False) -> SourceHealth:
    key = str(data_dir)
    with _SHARED_LOCK:
        health = _SHARED.get(key)
        if health is None:
            health = load(data_dir, safe_mode=safe_mode)
            _SHARED[key] = health
        return health
