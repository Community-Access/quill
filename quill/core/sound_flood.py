"""The earcon flood policy: which cue plays when many arrive at once (#2587).

A busy AI turn can produce forty events in a few seconds. Forty cues is noise,
and noise carries nothing: the one cue that mattered (it needs you) is lost
among thirty that did not. :class:`CueGate` decides, for each cue offered,
whether it plays now, waits, or is dropped. Four rules, in this order:

1. **One per batch.** Cues offered inside :meth:`CueGate.batch` are one moment
   to the listener, so only the highest-priority one is kept.
2. **The same-event gap.** An event that played less than
   :attr:`same_event_gap` seconds ago is dropped: the listener has just heard it.
3. **The gap between cues.** At most one cue each :attr:`min_gap` seconds, and
   none while another is still playing. A cue that arrives too soon **waits**.
4. **Bounded waiting.** At most :attr:`max_waiting` cues wait. When one more
   arrives, the lowest-priority one is dropped (the newest of those), so a cue
   that needs the person is never pushed out by routine ones.

Waiting cues leave in priority order, oldest first among equals
(:meth:`CueGate.due`).

The gate decides and does nothing else: it plays no sound and owns no timer.
The clock is passed in, so every rule is tested without waiting. It changes no
volume and overrides no setting; a cue the person switched off is still
switched off when the gate lets it through.

The task-window numbers (skip while another plays, one cue each 0.2 seconds,
no repeat of an event within a second) are the defaults.

wx-free and strict-typed.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager

__all__ = ["CueGate"]


class CueGate:
    """Decides which of the cues offered are heard."""

    def __init__(
        self,
        priority: Mapping[str, int] | None = None,
        clock: Callable[[], float] = time.monotonic,
        *,
        min_gap: float = 0.2,
        same_event_gap: float = 1.0,
        max_waiting: int = 2,
    ) -> None:
        self._priority = dict(priority or {})
        self._clock = clock
        self.min_gap = min_gap
        self.same_event_gap = same_event_gap
        self.max_waiting = max(0, max_waiting)
        self._last_any: float | None = None
        self._last: dict[str, float] = {}
        self._waiting: list[str] = []
        self._batch: list[str] | None = None

    # -- the rules ---------------------------------------------------------------- #

    def priority_of(self, event: str) -> int:
        """Higher plays first. An event nobody ranked is routine (0)."""
        return self._priority.get(event, 0)

    def _too_soon_for(self, event: str, now: float) -> bool:
        last = self._last.get(event)
        return last is not None and now - last < self.same_event_gap

    def _gap_open(self, now: float) -> bool:
        return self._last_any is None or now - self._last_any >= self.min_gap

    def _played(self, event: str, now: float) -> str:
        self._last_any = now
        self._last[event] = now
        return event

    def offer(self, event: str, *, playing: bool = False) -> str | None:
        """The cue to play now, or ``None``: it waits, or it was dropped.

        *playing* is whether another cue is still sounding, when the caller
        can tell.
        """
        if not event:
            return None
        if self._batch is not None:
            self._batch.append(event)
            return None
        now = self._clock()
        if self._too_soon_for(event, now) or event in self._waiting:
            return None
        if not playing and self._gap_open(now) and not self._waiting:
            return self._played(event, now)
        self._waiting.append(event)
        if len(self._waiting) > self.max_waiting:
            lowest = min(self.priority_of(name) for name in self._waiting)
            for index in range(len(self._waiting) - 1, -1, -1):  # the newest of the lowest
                if self.priority_of(self._waiting[index]) == lowest:
                    del self._waiting[index]
                    break
        return None

    def due(self, *, playing: bool = False) -> str | None:
        """A waiting cue whose turn has come, or ``None``."""
        now = self._clock()
        if playing or not self._waiting or not self._gap_open(now):
            return None
        best = max(self._waiting, key=self.priority_of)  # max keeps the first of equals
        self._waiting.remove(best)
        if self._too_soon_for(best, now):
            return self.due(playing=playing)
        return self._played(best, now)

    def wait_seconds(self) -> float | None:
        """How long until :meth:`due` may have something, or ``None`` when nothing waits."""
        if not self._waiting:
            return None
        if self._last_any is None:
            return 0.0
        return max(0.0, self.min_gap - (self._clock() - self._last_any))

    @property
    def waiting(self) -> tuple[str, ...]:
        return tuple(self._waiting)

    @contextmanager
    def batch(self) -> Iterator[list[str]]:
        """Cues offered inside are one moment: the highest-priority one is offered after.

        Yields a list that holds the cue to play (at most one) once the block
        has ended.
        """
        chosen: list[str] = []
        outer, self._batch = self._batch, []
        try:
            yield chosen
        finally:
            offered, self._batch = self._batch, outer
            if offered:
                best = max(offered, key=self.priority_of)
                played = self.offer(best)
                if played:
                    chosen.append(played)

    def reset(self) -> None:
        """Forget what waits (a task was stopped). What just played is still remembered."""
        self._waiting.clear()
