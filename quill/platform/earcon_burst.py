"""Burst bound for routine earcons (finding #2603).

The per-event cooldown in :class:`~quill.platform.sound_player.SoundPlayer`
only stops *the same* event repeating within 80 ms. A Cast refresh after
sleep, or a Scribe run, can fire thirty *different* events inside a second,
and each one passed that check and played over speech -- which is how people
end up turning every sound off, and screen-reader users rely on the earcons.

So routine sounds share a small budget: at most :data:`ROUTINE_BURST_MAX`
within any :data:`ROUTINE_BURST_WINDOW_S` seconds, and the rest of the burst
is dropped rather than queued (a late earcon describes something that is no
longer happening). Two kinds of sound are outside the budget and never count
against it:

* **Important** sounds -- errors, failures, warnings and alerts -- because a
  burst is exactly when a failure is easiest to miss. The sound catalogue has
  no priority field, so this is the narrowest classification the event names
  already support: see :func:`is_important`.
* **User-initiated** sounds, which the caller marks with
  ``SoundPlayer.play(event_id, user_initiated=True)``; ``preview_wav`` and
  ``play_and_wait`` never pass through the gate at all.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

#: How many routine earcons may start within one window.
ROUTINE_BURST_MAX: int = 3

#: The sliding window, in seconds, that :data:`ROUTINE_BURST_MAX` applies to.
ROUTINE_BURST_WINDOW_S: float = 1.0

_IMPORTANT_IDS = frozenset({"error", "warning"})
_IMPORTANT_SUFFIXES = ("_error", "_failed", "_alert")


def is_important(event_id: str) -> bool:
    """True for errors, failures, warnings and alerts, which bypass the bound."""
    return event_id in _IMPORTANT_IDS or event_id.endswith(_IMPORTANT_SUFFIXES)


class BurstGate:
    """Sliding-window cap on routine earcons. Not thread-safe: the player locks."""

    def __init__(
        self,
        clock: Callable[[], float],
        *,
        limit: int = ROUTINE_BURST_MAX,
        window: float = ROUTINE_BURST_WINDOW_S,
    ) -> None:
        self._clock = clock
        self._limit = limit
        self._window = window
        self._recent: deque[float] = deque()

    def admit(self, event_id: str, *, user_initiated: bool = False) -> bool:
        """Return True if *event_id* may play now, and count it if routine."""
        if user_initiated or is_important(event_id):
            return True
        now = self._clock()
        while self._recent and now - self._recent[0] >= self._window:
            self._recent.popleft()
        if len(self._recent) >= self._limit:
            return False
        self._recent.append(now)
        return True

    def reset(self) -> None:
        self._recent.clear()
