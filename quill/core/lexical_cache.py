"""Bounded per-window lookup results, shared by the UI and online workers."""

from __future__ import annotations

from collections import OrderedDict
from threading import Lock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.lexical import LexicalResult

_Key = tuple[str, bool]
_MAX_ENTRIES = 256


class LookupCache:
    """Never hold the lock during a lookup or cache a reply that predates Clear."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._results: OrderedDict[_Key, LexicalResult] = OrderedDict()
        self._generation = 0

    def get(self, key: _Key) -> tuple[LexicalResult | None, int]:
        with self._lock:
            result = self._results.get(key)
            if result is not None:
                self._results.move_to_end(key)
            return result, self._generation

    def clear(self) -> None:
        with self._lock:
            self._generation += 1
            self._results.clear()

    def store(self, key: _Key, result: LexicalResult, generation: int) -> None:
        with self._lock:
            if generation == self._generation:
                self._results[key] = result
                self._results.move_to_end(key)
                if len(self._results) > _MAX_ENTRIES:
                    self._results.popitem(last=False)
