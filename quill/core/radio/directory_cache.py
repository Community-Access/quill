"""A small on-disk cache for directory listings that change slowly.

Browsing a directory is not searching it. A search is a fresh question every
time; a *browse level* -- the Xiph genre index, an Apple genre tree, a country
list -- is the same answer for hours or days, and refetching it on every open
costs a listener seconds of silence for nothing.

This is the fourth tier the radio stack was missing. The three-tier resolver in
:mod:`quill.core.radio.wxindex` and :mod:`quill.core.radio.reading_services`
(fresh cache -> live refresh -> stale cache -> bundled snapshot) already exists
twice, written out longhand both times; this is that shape as one reusable
function, minus the bundled tier, which is per-source.

Design notes that matter:

* **A stale answer beats no answer.** When the live fetch fails, a cache entry
  past its age is returned rather than an empty list -- with its age available
  so the caller can say so out loud rather than passing it off as current.
* **Failure is never fatal.** An unwritable cache directory, a corrupt file, a
  half-written entry: every one of them degrades to "no cache", never to an
  exception reaching the browse tree.
* **Incomplete entries are marked.** A caller that deliberately read a prefix of
  a huge index (see ``xiph.fetch_genres``) can cache it, but must not have it
  handed back to a caller that asked for the whole thing.

wx-free, strict-typed, no wx and no network of its own.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.paths import machine_local_dir
from quill.core.storage import read_json, write_json_atomic

_LOG = logging.getLogger(__name__)

_CACHE_DIRNAME = "radio-directory-cache"

#: Default freshness window. A browse level is not a search result: a day-old
#: genre list is fine, and Refresh is always one keystroke away on every node.
DEFAULT_MAX_AGE_SECONDS = 24 * 3600

#: How long a source that just failed -- or just answered with nothing -- is
#: left alone before an automatic lookup asks it again (#4694 row 26). Without
#: it every expand of a branch whose source is down re-ran the whole timeout.
#: Refresh on a node (``refresh=True``) always asks again.
MISS_BACKOFF_SECONDS = 60.0
_MAX_MISSES = 256

#: cache file -> (monotonic time of the miss, the failure or ``None`` for an
#: empty answer, and what the fetch returned). Keyed by file rather than key
#: so a changed data folder (and each test's own) starts clean. In memory
#: only: a miss is a reason to wait a minute, never a reason to remember
#: across a restart.
_MISSES: dict[str, tuple[float, BaseException | None, Any]] = {}
_monotonic = time.monotonic  # a test seam


@dataclass(frozen=True, slots=True)
class CacheEntry:
    """A cached payload and what is known about it."""

    payload: Any
    fetched_at: float
    complete: bool = True

    def age_seconds(self, *, now: float | None = None) -> float:
        return max(0.0, (time.time() if now is None else now) - self.fetched_at)

    def is_fresh(self, max_age_seconds: float, *, now: float | None = None) -> bool:
        return self.age_seconds(now=now) < max_age_seconds


def _cache_dir() -> Path:
    # machine_local_dir, not app_data_dir: a synced custom data folder must
    # not carry per-machine directory caches back and forth (pure churn).
    return machine_local_dir() / _CACHE_DIRNAME


def _safe_name(key: str) -> str:
    """A filesystem-safe file name for *key* (pure, stable across sessions).

    Hashed rather than sanitised so a key containing a slash, a colon or a
    non-ASCII genre name cannot escape the cache directory or collide after
    character stripping.
    """
    import hashlib

    return f"{hashlib.sha256(key.encode('utf-8')).hexdigest()[:32]}.json"


def load(key: str) -> CacheEntry | None:
    """The cache entry for *key*, or ``None`` if absent or unreadable."""
    try:
        raw = read_json(_cache_dir() / _safe_name(key), None)
    except OSError:
        return None
    if not isinstance(raw, dict) or "payload" not in raw:
        return None
    fetched_at = raw.get("fetched_at")
    if not isinstance(fetched_at, int | float):
        return None
    return CacheEntry(
        payload=raw["payload"],
        fetched_at=float(fetched_at),
        complete=bool(raw.get("complete", True)),
    )


def save(key: str, payload: Any, *, complete: bool = True) -> None:
    """Persist *payload* under *key*. Best effort: a full disk or a read-only
    profile must never break the browse that just succeeded."""
    try:
        directory = _cache_dir()
        directory.mkdir(parents=True, exist_ok=True)
        write_json_atomic(
            directory / _safe_name(key),
            {"key": key, "payload": payload, "fetched_at": time.time(), "complete": complete},
        )
    except (OSError, TypeError, ValueError) as error:  # pragma: no cover - environmental
        _LOG.debug("directory cache write failed for %s: %s", key, error)


def _miss_slot(key: str) -> str:
    return str(_cache_dir() / _safe_name(key))


def _recent_miss(key: str) -> tuple[float, BaseException | None, Any] | None:
    miss = _MISSES.get(_miss_slot(key))
    if miss is None:
        return None
    if _monotonic() - miss[0] >= MISS_BACKOFF_SECONDS:
        _MISSES.pop(_miss_slot(key), None)
        return None
    return miss


def _note_miss(key: str, failure: BaseException | None, payload: Any) -> None:
    slot = _miss_slot(key)
    _MISSES.pop(slot, None)
    _MISSES[slot] = (_monotonic(), failure, payload)
    while len(_MISSES) > _MAX_MISSES:
        _MISSES.pop(next(iter(_MISSES)))


def forget(key: str) -> None:
    """Drop *key* from the cache -- what Refresh on a browse node calls."""
    _MISSES.pop(_miss_slot(key), None)
    try:
        (_cache_dir() / _safe_name(key)).unlink(missing_ok=True)
    except OSError:  # pragma: no cover - environmental
        return


def clear() -> None:
    """Drop every cached listing (diagnostics, and a settings-level reset)."""
    _MISSES.clear()
    try:
        for path in _cache_dir().glob("*.json"):
            path.unlink(missing_ok=True)
    except OSError:  # pragma: no cover - environmental
        return


def resolve(
    key: str,
    fetch: Callable[[], Any],
    *,
    max_age_seconds: float = DEFAULT_MAX_AGE_SECONDS,
    refresh: bool = False,
    require_complete: bool = False,
    complete: bool | Callable[[], bool] = True,
    empty: Any = None,
) -> tuple[Any, float | None]:
    """Fresh cache -> live fetch -> stale cache, in that order.

    Returns ``(payload, cache_age_seconds)``. The age is ``None`` when the
    payload came from a live fetch and a float when it came from the cache, so
    a caller can say "as of yesterday" instead of implying it is current.

    The payload is deliberately untyped. A cache entry has been through JSON, so
    a generic parameter would be promising a round trip the format cannot make
    -- a tuple comes back a list, a dataclass comes back a dict. Callers coerce
    on the way out (see ``apple_podcasts._genres_from_json``), which is honest
    about where the boundary is.

    *refresh* skips the fresh-cache tier (Refresh on a node). *require_complete*
    rejects a cache entry that was stored as a deliberate prefix. A live fetch
    that raises or returns nothing falls through to a stale entry; if there is
    no entry either, *empty* is returned -- never an exception, because a browse
    tree branch that throws takes the window with it.

    *complete* may be a callable, and usually must be: whether a fetch returned
    the whole listing is generally only known *after* it runs, and passing the
    flag by value binds it a moment too early -- which is exactly how a prefix
    of the Xiph genre index first got cached as if it were the whole directory.

    A fetch that failed or came back empty is not repeated for
    :data:`MISS_BACKOFF_SECONDS` unless *refresh* is set: the stale entry (or
    *empty*) answers meanwhile, and a remembered failure is still reported, so
    an outage keeps reading as broken rather than empty. An empty answer is
    never written over a good entry.
    """
    entry = None if refresh else load(key)
    if entry is not None and (entry.complete or not require_complete):
        if entry.is_fresh(max_age_seconds):
            return entry.payload, entry.age_seconds()
    failure: BaseException | None = None
    payload: Any = None
    miss = None if refresh else _recent_miss(key)
    if miss is not None:
        failure, payload = miss[1], miss[2]
    else:
        try:
            payload = fetch()
        except Exception as error:  # noqa: BLE001 - every source has its own error type
            _LOG.debug("directory refresh failed for %s: %s", key, error)
            failure = error
            payload = None
        if payload:
            _MISSES.pop(_miss_slot(key), None)
            is_complete = complete() if callable(complete) else complete
            save(key, payload, complete=is_complete)
            return payload, None
        _note_miss(key, failure, payload)
    stale = entry if entry is not None else load(key)
    if stale is not None and (stale.complete or not require_complete):
        return stale.payload, stale.age_seconds()
    if failure is not None:
        # Not raising is deliberate -- a browse branch that throws takes the
        # window with it -- but swallowing the fact silently is what made a
        # source *outage* read as "this folder is empty" (the Archive's search
        # backend, down 2026-08-16, answered every collection that way). Record
        # it so ``browse`` can still tell empty from broken.
        from quill.core.radio.browse_failure import remember_failure

        remember_failure(failure)
    return (empty if empty is not None else payload), None


def spoken_age(age_seconds: float | None) -> str:
    """How old a cached listing is, in words, or ``""`` when it is live (pure).

    Words rather than a timestamp, matching ``spoken_duration`` in
    ``bounded_playback_ui.py``: a listener hearing "2026-08-12 19:04" has to do
    arithmetic, and a listener hearing "from yesterday" does not.
    """
    if age_seconds is None:
        return ""
    if age_seconds < 90:
        return "just now"
    minutes = age_seconds / 60
    if minutes < 60:
        return f"{int(minutes)} minutes ago"
    hours = minutes / 60
    if hours < 24:
        count = int(hours)
        return "an hour ago" if count == 1 else f"{count} hours ago"
    days = int(hours / 24)
    return "yesterday" if days == 1 else f"{days} days ago"
