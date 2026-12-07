"""Radio Reading Services: bundled snapshot plus a three-tier live resolver.

Reads ``quill/data/reading_services.json`` -- a curated, hand-vetted list of
radio reading services for people who are blind or have print disabilities --
so the app can surface them without a live directory lookup. Missing or
corrupt snapshots are never fatal: they log and return an empty list.

On top of that bundled tier, :func:`list_reading_services` mirrors
:mod:`quill.core.radio.wxindex`'s three-tier resolver: fresh cache (younger
than ``_DEFAULT_MAX_AGE_SECONDS``) -> live refresh via RadioBrowser (then
cached) -> stale cache -> the bundled snapshot. :func:`refresh_reading_services`
does the live pull: it re-queries RadioBrowser's directory (the free, keyless
station directory already used by :mod:`quill.core.radio.radio_browser`) for
each reading-service keyword, keeps only stations that look like a reading
service, de-dupes by stream URL, and writes the result to the app-data cache.

wx-free, strict-typed.
"""

from __future__ import annotations

import dataclasses
import http.client
import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.paths import app_data_dir
from quill.core.radio import radio_browser
from quill.core.radio.models import RadioStation
from quill.core.radio.radio_browser import RadioBrowserError, refuse_in_safe_mode
from quill.core.storage import write_text_atomic

_LOG = logging.getLogger(__name__)

_DEFAULT_MAX_AGE_SECONDS = 7 * 24 * 3600  # 7 days -- mirrors wxindex's cache window

#: Terms that mark a RadioBrowser station as a radio reading service (audio
#: description / talking newspaper service for blind and print-disabled
#: listeners), as opposed to a general-interest station that happens to share
#: a word. Matched against both the station name and its tags.
_READING_KEYWORDS = (
    "radio reading",
    "reading service",
    "audio information",
    "reading radio",
    "blind radio",
)

Searcher = Callable[..., list[RadioStation]]


@dataclass(slots=True, frozen=True)
class RrsRefreshResult:
    count: int
    generated_at: str


def _is_reading_service(station: RadioStation) -> bool:
    """True if *station* looks like a radio reading service and is playable.

    A keyword match in the name or tags is required, plus a non-empty
    ``stream_url`` -- a matching name with nothing to play is useless here.
    """
    if not station.stream_url:
        return False
    name = station.name.lower()
    tags = [tag.lower() for tag in station.tags]
    for keyword in _READING_KEYWORDS:
        if keyword in name:
            return True
        if any(keyword in tag for tag in tags):
            return True
    return False


def _cache_dir() -> Path:
    return app_data_dir() / "radio" / "reading-services-cache"


def _cache_path() -> Path:
    return _cache_dir() / "directory.json"


def _station_to_cache_dict(station: RadioStation) -> dict[str, object]:
    data = station.to_dict()
    data["source"] = station.source
    return data


def _station_from_cache_dict(data: dict[str, object]) -> RadioStation | None:
    station = RadioStation.from_dict(data)
    if station is None:
        return None
    return dataclasses.replace(station, source=str(data.get("source", "")))


def _stations_from_doc(doc: object) -> list[RadioStation]:
    if not isinstance(doc, dict):
        return []
    raw = doc.get("stations", [])
    if not isinstance(raw, list):
        return []
    stations: list[RadioStation] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        station = _station_from_cache_dict(item)
        if station is not None:
            stations.append(station)
    return stations


def _read_cache() -> tuple[list[RadioStation], float] | None:
    """Return ``(stations, age_seconds)`` for the cache file, or None if missing/corrupt."""
    path = _cache_path()
    try:
        text = path.read_text(encoding="utf-8")
        age_seconds = time.time() - path.stat().st_mtime
    except OSError:
        return None
    try:
        doc: object = json.loads(text)
    except ValueError:
        return None
    return _stations_from_doc(doc), age_seconds


def _write_cache(stations: list[RadioStation], generated_at: str) -> None:
    doc = {
        "generated_at": generated_at,
        "stations": [_station_to_cache_dict(s) for s in stations],
    }
    try:
        write_text_atomic(_cache_path(), json.dumps(doc))
    except OSError as exc:
        # A cache that cannot be written only costs the next refresh; the list
        # just fetched is still returned to the caller (review #3465).
        _LOG.warning("Could not write the reading-services cache: %s", exc)


def reading_services_path() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "reading_services.json"


def load_reading_services() -> list[RadioStation]:
    path = reading_services_path()
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        _LOG.warning("Radio Reading Services snapshot unavailable (%s): %s", path, error)
        return []
    if not isinstance(doc, dict):
        return []
    services = doc.get("services", [])
    if not isinstance(services, list):
        return []

    stations: list[RadioStation] = []
    for svc in services:
        if not isinstance(svc, dict):
            continue
        name = str(svc.get("name", "")).strip()
        stream_url = str(svc.get("stream_url", "")).strip()
        if not name or not stream_url:
            continue
        state = str(svc.get("state", "")).strip()
        tags = ("reading service", "blind") + ((state,) if state else ())
        stations.append(
            RadioStation(
                name=name,
                stream_url=stream_url,
                station_uuid=str(svc.get("station_uuid", "")),
                homepage=str(svc.get("homepage", "")),
                country="United States",
                tags=tags,
                source="Radio Reading Service",
            )
        )
    return stations


def refresh_reading_services(
    *, safe_mode: bool = False, searcher: Searcher | None = None
) -> RrsRefreshResult:
    """Live-query RadioBrowser for reading services and cache the result.

    Unlike :func:`list_reading_services`, a manual refresh is meant to report
    success or failure honestly, so Safe Mode raises rather than silently
    degrading to a cache or the bundled snapshot -- the same contract as
    :func:`quill.core.radio.wxindex.refresh_directory`.
    """
    refuse_in_safe_mode(safe_mode)
    search = searcher if searcher is not None else radio_browser.search_stations
    seen_urls: set[str] = set()
    stations: list[RadioStation] = []
    for keyword in _READING_KEYWORDS:
        for station in search(keyword, safe_mode=safe_mode):
            if not _is_reading_service(station):
                continue
            if station.stream_url in seen_urls:
                continue
            seen_urls.add(station.stream_url)
            stations.append(dataclasses.replace(station, source="Radio Reading Service"))
    generated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _write_cache(stations, generated_at)
    return RrsRefreshResult(count=len(stations), generated_at=generated_at)


def _merge_curated_and_discovered(
    curated: list[RadioStation], discovered: list[RadioStation]
) -> list[RadioStation]:
    """Curated bundled services first, then any RadioBrowser-discovered services
    not already present (de-duped by stream URL). The curated list is a
    hand-vetted superset -- most of its services (ACB Media, WRBH, Sun Sounds,
    ...) are not named "radio reading" and so never come back from the keyword
    search -- so it must always be the floor, never replaced by the narrower
    live result."""
    seen = {(s.stream_url or "").strip().lower() for s in curated if s.stream_url}
    merged = list(curated)
    for station in discovered:
        key = (station.stream_url or "").strip().lower()
        if key and key in seen:
            continue
        if key:
            seen.add(key)
        merged.append(station)
    return merged


def _discovered_reading_services(
    *, safe_mode: bool, searcher: Searcher | None
) -> list[RadioStation]:
    """The cache/live discovery tier only (no bundled floor): fresh cache ->
    live refresh (then cache) -> stale cache -> ``[]``. Never raises."""
    cached = _read_cache()
    if cached is not None and cached[1] <= _DEFAULT_MAX_AGE_SECONDS:
        return cached[0]
    try:
        refresh_reading_services(safe_mode=safe_mode, searcher=searcher)
    except RadioBrowserError:
        pass
    else:
        fresh = _read_cache()
        if fresh is not None:
            return fresh[0]
    if cached is not None:
        return cached[0]  # stale cache beats a live failure
    return []


def list_reading_services(
    *, safe_mode: bool = False, searcher: Searcher | None = None
) -> list[RadioStation]:
    """Resolve reading services: the bundled curated list is always shown, and
    any services RadioBrowser discovers (fresh cache -> live -> stale cache) are
    unioned on top, de-duped by stream URL. Never raises -- a network or Safe
    Mode failure just leaves the curated list. Unlike wxindex, the live tier
    *augments* rather than *replaces* the snapshot, because the curated list is
    a vetted superset the keyword search cannot reproduce.
    """
    curated = load_reading_services()
    discovered = _discovered_reading_services(safe_mode=safe_mode, searcher=searcher)
    return _merge_curated_and_discovered(curated, discovered)


def refresh_summary(*, safe_mode: bool = False) -> str:
    """Live-refresh the Radio Reading Services directory and summarize the
    result as a plain string (pure, no wx) -- so the text
    ``RadioAppFrame.update_reading_services_directory`` announces is
    unit-testable without wx. Mirrors ``main_frame_weather``'s
    ``update_noaa_radio_directory``: a Safe Mode refusal or RadioBrowser
    error comes back as a clear failure string instead of raising.
    """
    try:
        refresh_reading_services(safe_mode=safe_mode)
    except RadioBrowserError as exc:
        return f"Could not update Radio Reading Services. {exc}"
    except (OSError, ValueError, http.client.HTTPException):
        # #3148: a dropped body (IncompleteRead / RemoteDisconnected), a reply
        # that is not UTF-8, or a cache that cannot be written are none of them
        # RadioBrowserError; uncaught, the user heard "Updating..." and then
        # nothing at all.
        _LOG.warning("Radio Reading Services update failed", exc_info=True)
        return "Could not update Radio Reading Services."
    # Report the total the user will actually see -- the curated bundled list
    # plus anything the live refresh discovered -- not just the live count.
    total = len(list_reading_services(safe_mode=safe_mode))
    return f"Radio Reading Services updated: {total} services."
