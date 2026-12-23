"""Holding an arrow down to seek, without the Player falling behind the key.

Keyboard auto-repeat sends a Right Arrow about thirty times a second. QUILL
Player used to answer each one in full -- read the playhead from the engine,
send a seek, wait for it, and say where it landed -- so holding the key filled
the event queue with seeks and sentences, and at the end of a track the window
"simply hung until all the keys were processed" (owner report, 2026-12-23).

This answers a burst of nudges as one movement:

* **The target moves, the engine catches up.** Each nudge moves a pending
  target from the last target, not from the engine's playhead, which lags a
  seek still in flight. The first nudge seeks at once; while the key is held,
  at most one seek per :data:`APPLY_EVERY_MS` reaches the engine, always to the
  newest target, and the ones in between are dropped rather than queued.
* **One sentence, when it settles.** The landing is said once, when no nudge
  has arrived for :data:`SETTLE_MS` -- the key released, or the repeats stopped
  -- through the host's ``announce`` (the announcement service, so it is
  brailled too: GATE-BRAILLE).
* **The end is a wall.** A nudge that would pass the end stops at the end, and
  every later nudge in the same burst is dropped, so a held key can never run
  on into the next track.

wx is only reached through *schedule* (``wx.CallLater`` by default), so the
rule is testable with a fake clock. A schedule that returns None has no clock:
every nudge then seeks and is said at once, as before.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["APPLY_EVERY_MS", "SETTLE_MS", "SeekCoalescer"]

#: The most often a held key's seek reaches the engine.
APPLY_EVERY_MS = 120
#: How long after the last nudge the landing is said.
SETTLE_MS = 350


def _call_later(delay_ms: int, callback: Callable[[], None]) -> Any:
    """``wx.CallLater``, or None when no event loop is running to fire it (a
    host with no wx.App, or one not yet in its main loop). None means "no
    clock", and the burst settles at once."""
    import wx

    app = wx.GetApp()
    if app is None or not app.IsMainLoopRunning():
        return None
    return wx.CallLater(delay_ms, callback)


class SeekCoalescer:
    """Turns a burst of relative seeks into a few absolute ones and one sentence."""

    def __init__(
        self,
        *,
        position_ms: Callable[[], int],
        length_ms: Callable[[], int],
        seek: Callable[[int], None],
        announce: Callable[[int], None],
        schedule: Callable[[int, Callable[[], None]], Any] | None = None,
    ) -> None:
        self._position_ms = position_ms
        self._length_ms = length_ms
        self._seek = seek
        self._announce = announce
        self._schedule_fn = schedule
        self._target: int | None = None  # the burst's pending target
        self._applied: int | None = None  # what the engine was last told
        self._at_wall = False
        self._apply_handle: Any = None
        self._settle_handle: Any = None

    def _schedule(self, delay_ms: int, callback: Callable[[], None]) -> Any:
        # Looked up at the call, so a test's clock replaces wx's.
        return (self._schedule_fn or _call_later)(delay_ms, callback)

    @property
    def busy(self) -> bool:
        """True while a burst is under way (a seek or its sentence is pending)."""
        return self._target is not None

    @property
    def target_ms(self) -> int | None:
        return self._target

    def nudge(self, delta_ms: int) -> None:
        """Move by *delta_ms* from wherever the burst has got to."""
        base = self._target if self._target is not None else int(self._position_ms())
        length = int(self._length_ms())
        target = max(0, base + int(delta_ms))
        if length > 0 and target >= length:
            if self._at_wall and delta_ms > 0:
                self._restart_settle()  # still held against the end: drop it
                return
            target = length
            self._at_wall = True
        elif delta_ms < 0:
            self._at_wall = False
        self._target = target
        if self._apply_handle is None:
            self._apply()  # the first press moves at once
        self._restart_settle()

    def _apply(self) -> None:
        self._apply_handle = None
        target = self._target
        if target is None or target == self._applied:
            return
        self._applied = target
        self._seek(target)
        # While the key is held, the next seek waits; repeats in between only
        # move the target, so nothing piles up behind the engine.
        self._apply_handle = self._schedule(APPLY_EVERY_MS, self._apply)

    def _restart_settle(self) -> None:
        handle = self._settle_handle
        if handle is not None:
            try:
                handle.Stop()
            except Exception:  # noqa: BLE001 - a timer already gone needs no stopping
                pass
        self._settle_handle = self._schedule(SETTLE_MS, self.settle)
        if self._settle_handle is None:
            self.settle()  # no clock to wait on

    def cancel(self) -> None:
        """Drop the burst unsaid and stop both clocks (the window is going away)."""
        for handle in (self._apply_handle, self._settle_handle):
            if handle is not None:
                try:
                    handle.Stop()
                except Exception:  # noqa: BLE001 - a timer already gone needs no stopping
                    pass
        self._apply_handle = self._settle_handle = None
        self._target = self._applied = None
        self._at_wall = False

    def settle(self) -> None:
        """The burst is over: make sure the engine is at the target, then say it."""
        self._settle_handle = None
        handle = self._apply_handle
        if handle is not None:
            try:
                handle.Stop()
            except Exception:  # noqa: BLE001 - a timer already gone needs no stopping
                pass
            self._apply_handle = None
        target = self._target
        if target is None:
            return
        if target != self._applied:
            self._applied = target
            self._seek(target)
        self._target = None
        self._applied = None
        self._at_wall = False
        self._announce(target)
