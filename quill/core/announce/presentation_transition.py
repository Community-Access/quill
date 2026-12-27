"""Owner-local invalidation of stale review leases; no task or text storage."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class PresentationTransitions:
    """Synchronous owner-lane callbacks, advanced on either real policy transition."""

    def __init__(self) -> None:
        self.epoch = 0
        self._listeners: list[Callable[[], None]] = []

    def subscribe(self, changed: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(changed)

        def unsubscribe() -> None:
            if changed in self._listeners:
                self._listeners.remove(changed)

        return unsubscribe

    def advance(self) -> None:
        self.epoch += 1
        failed = False
        for changed in tuple(self._listeners):
            try:
                changed()
            except Exception:  # noqa: BLE001 - continue invalidating every registered view
                failed = True
        if failed:
            raise RuntimeError("A previous presentation view could not be invalidated.")


class ReplaySource(Protocol):
    @property
    def presentation_epoch(self) -> int: ...
    def subscribe_presentation_change(self, changed: Callable[[], None]) -> Callable[[], None]: ...


class ReplayLease:
    """One exact review opening; an entry or exit invalidates it permanently."""

    def __init__(self, source: ReplaySource, epoch: int, invalidate: Callable[[], None]) -> None:
        self._source = source
        self._epoch = epoch
        self._active = True
        self._invalidate = invalidate
        self._unsubscribe = source.subscribe_presentation_change(self._changed)
        if self._epoch != source.presentation_epoch:
            self._changed()

    @property
    def valid(self) -> bool:
        return self._active and self._epoch == self._source.presentation_epoch

    def _changed(self) -> None:
        if self._active:
            self.close()
            self._invalidate()

    def close(self) -> None:
        if self._active:
            self._active = False
            self._unsubscribe()
