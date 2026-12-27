"""Exact pending-request presentation identities, never a second approval queue.

A PendingItem is the existing broker/activity identity. The entry carries the
one native presentation callback for that item, not a grant, retry or message.
The app owner retains this while its current task controller exists.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from quill.core.ai.activity_stream import PendingItem


@dataclass(frozen=True, slots=True)
class ParkedPresentation:
    item: PendingItem | None
    ask: Callable[[], None]
    done: Callable[[], bool]


class ParkedPresentations:
    def __init__(self) -> None:
        self._entries: list[ParkedPresentation] = []

    def _prune(self) -> None:
        self._entries = [
            entry
            for entry in self._entries
            if not entry.done() and (entry.item is None or entry.item.waiting)
        ]

    def __bool__(self) -> bool:
        self._prune()
        return bool(self._entries)

    def park(self, entry: ParkedPresentation) -> None:
        self._prune()
        if entry.done() or (entry.item is not None and not entry.item.waiting):
            return
        if entry.item is not None and any(e.item is entry.item for e in self._entries):
            return
        self._entries.append(entry)

    def take(self, item: PendingItem | None = None) -> ParkedPresentation | None:
        """Select the exact waiting row, or the oldest if no row was specified."""
        self._prune()
        for index, entry in enumerate(self._entries):
            if item is None or item is entry.item:
                return self._entries.pop(index)
        return None

    def clear(self) -> None:
        # The actual bridge Stop owns answering every future with its safe default.
        self._entries.clear()
