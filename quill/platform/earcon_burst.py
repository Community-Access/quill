"""Burst bound for background earcons (finding #2603).

The per-event cooldown in :class:`~quill.platform.sound_player.SoundPlayer`
only stops *the same* event repeating within 80 ms. A Cast refresh after
sleep can fire a run of new-episode, download and progress cues inside a
second, and each one passed that check and played over speech -- which is how
people end up turning every sound off, and screen-reader users rely on the
earcons.

So the events in :data:`BACKGROUND_EVENTS` share a small budget: at most
:data:`BACKGROUND_BURST_MAX` within any :data:`BACKGROUND_BURST_WINDOW_S`
seconds, and the rest of the burst is dropped rather than queued (a late
earcon describes something that is no longer happening).

**Every other event is uncapped and never counts against the budget.** The
cap is opt-in by event, not opt-out: a cue the listener caused with a key --
Ctrl+C's copy, a heading jump, undo, a search result -- must never be the one
a background burst swallows, and a missing keyboard cue is a regression for a
screen-reader user, not a cosmetic one. The catalogue has no "background"
field, so the list below is written out by hand and holds only events that
nothing posts from a keypress. Adding one is a deliberate change, and
``tests/unit/platform/test_sound_player.py`` freezes the list.

**Known limit, Windows winsound fallback.** The cap thins what reaches the
backend; it does not change any backend's own queue. BASS (the shipped
backend) mixes, so nothing it is given is lost. The winsound fallback
(``_WinsoundBackend``) plays one clip at a time from a 2-slot queue and drops
on full, so on that backend alone an important cue (an error, a keyboard cue)
posted while two clips are already waiting can still be lost. Fewer background
clips make that rarer; they cannot make it impossible. Changing that queue's
policy is separate work.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

#: How many background earcons may start within one window.
BACKGROUND_BURST_MAX: int = 3

#: The sliding window, in seconds, that :data:`BACKGROUND_BURST_MAX` applies to.
BACKGROUND_BURST_WINDOW_S: float = 1.0

#: The only events the cap applies to: each one is posted by background work,
#: a timer or a still-working tick, never by a keypress.
BACKGROUND_EVENTS: frozenset[str] = frozenset({
    # The background feed check found new episodes (podcast_refresh.py,
    # youtube_channel_alerts_ui.py): arrives unprompted, and many feeds at
    # once after sleep is the burst the finding describes.
    "cast_new_episodes",
    # A queued download finishing (main_frame_podcast_transfers.py):
    # auto-downloads after a refresh finish in clusters.
    "cast_download_complete",
    # The progress ladder and its indeterminate tick: a running job
    # reporting on itself (scribe/feedback.py, monitor_policy.py).
    *(f"progress_{n}" for n in range(5, 101, 5)),
    "progress_tick",
    # Still-working ticks on a timer while something else runs.
    "radio_search_working",
    "windows_dictation_working",
    "conversation_thinking_tick",
    # The silent soundcard keep-alive, played on a timer (sound_manager.py).
    "keepalive",
})


def is_background(event_id: str) -> bool:
    """True only for the events the burst cap applies to."""
    return event_id in BACKGROUND_EVENTS


class BurstGate:
    """Sliding-window cap on background earcons. Not thread-safe: the player locks."""

    def __init__(
        self,
        clock: Callable[[], float],
        *,
        limit: int = BACKGROUND_BURST_MAX,
        window: float = BACKGROUND_BURST_WINDOW_S,
    ) -> None:
        self._clock = clock
        self._limit = limit
        self._window = window
        self._recent: deque[float] = deque()

    def admit(self, event_id: str) -> bool:
        """Return True if *event_id* may play now, and count it if background."""
        if not is_background(event_id):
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
