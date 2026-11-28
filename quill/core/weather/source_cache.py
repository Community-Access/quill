"""A small, polite cache for the keyless Weather sources.

Every outside service Quill Weather uses asks its callers to cache: MET Norway
says never to repeat an identical request before it expires and never to fetch
an alert's CAP file twice, the National Weather Service gives its point metadata
a day, and the free Open-Meteo tier is shared by everyone behind one address.
Rather than each source inventing its own memory, they share this one:

* Entries live in memory, and in ``weather_source_cache.json`` in the data folder
  when there is one, so a short-lived background check (a new process every few
  minutes) does not ask again for what the last one already knew.
* A read says how old an entry may be. An entry past that age is *stale*: it is
  not served as current, but ``get_stale`` still returns it, so a source can
  say "as of 3:12 PM" when the service cannot be reached instead of saying
  nothing.
* The file is bounded and written atomically; a damaged file reads as empty.

wx-free, strict-typed. The clock is injectable.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_STORE_NAME = "weather_source_cache.json"
MAX_ENTRIES = 400
_MAX_BYTES = 900_000


class SourceCache:
    def __init__(self, path: Path | None = None, clock: Callable[[], float] = time.time) -> None:
        self._path = path
        self._clock = clock
        self._lock = threading.Lock()
        self._entries: dict[str, dict[str, Any]] = {}
        self._loaded = path is None

    # -- persistence ------------------------------------------------------

    def _load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        import json

        try:
            raw = json.loads(self._path.read_text(encoding="utf-8")) if self._path else {}
        except (OSError, ValueError):
            return
        entries = raw.get("entries") if isinstance(raw, dict) else None
        if isinstance(entries, dict):
            for key, item in entries.items():
                if isinstance(item, dict) and isinstance(item.get("at"), int | float):
                    self._entries[str(key)] = {"at": float(item["at"]), "data": item.get("data")}

    def _save(self) -> None:
        if self._path is None:
            return
        from quill.core.storage import write_json_atomic

        ordered = sorted(self._entries.items(), key=lambda kv: kv[1]["at"], reverse=True)
        kept = dict(ordered[:MAX_ENTRIES])
        self._entries = kept
        try:
            write_json_atomic(self._path, {"version": 1, "entries": kept})
        except (OSError, ValueError, TypeError) as exc:
            logger.warning("could not save the weather source cache: %s", exc)

    # -- use --------------------------------------------------------------

    def get(self, key: str, max_age: float) -> Any | None:
        """The entry if it is younger than ``max_age`` seconds, else None."""
        with self._lock:
            self._load()
            item = self._entries.get(key)
            if item is None or self._clock() - item["at"] >= max_age:
                return None
            return item["data"]

    def get_stale(self, key: str) -> tuple[Any, float] | None:
        """(data, when it was stored) whatever its age, or None."""
        with self._lock:
            self._load()
            item = self._entries.get(key)
            return None if item is None else (item["data"], item["at"])

    def put(self, key: str, data: Any) -> None:
        with self._lock:
            self._load()
            self._entries[key] = {"at": self._clock(), "data": data}
            self._save()

    def has(self, key: str) -> bool:
        with self._lock:
            self._load()
            return key in self._entries

    def forget_except(self, prefix: str, keep: set[str]) -> None:
        """Drop entries starting with ``prefix`` that are not in ``keep`` (the
        alerts the feed no longer lists), so the file stays small."""
        with self._lock:
            self._load()
            gone = [k for k in self._entries if k.startswith(prefix) and k not in keep]
            for key in gone:
                del self._entries[key]
            if gone:
                self._save()


_SHARED: dict[str, SourceCache] = {}
_SHARED_LOCK = threading.Lock()


def shared(data_dir: Path | None) -> SourceCache:
    """The one cache per data folder for this process; memory only without one."""
    key = str(data_dir) if data_dir is not None else ""
    with _SHARED_LOCK:
        cache = _SHARED.get(key)
        if cache is None:
            cache = SourceCache(data_dir / _STORE_NAME if data_dir is not None else None)
            _SHARED[key] = cache
        return cache
