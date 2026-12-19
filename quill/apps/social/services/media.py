"""Media playback engine and player state machine (PRD 19.2, 19.3, 19.4).

Playback in QUILL Social is screen-reader-first: every control has a
deterministic, inspectable model that works with no audio backend at all. The
PRD recommends libmpv for real playback and FFmpeg/ffprobe for inspection (PRD
19.2), but those are heavy native dependencies. Following the "honest boundary"
pattern used by the network adapters, this module ships:

- :class:`MediaEngine` -- the abstract interface every backend implements
  (play, pause, stop, seek, speed, volume, position, duration).
- :class:`NullMediaEngine` -- a fully deterministic in-memory backend that
  models playback position by advancing a logical clock. It needs no libmpv and
  is the default so the whole player is unit-testable headlessly.
- :class:`MpvMediaEngine` -- a descriptor whose :meth:`available` reports
  whether ``python-mpv`` is importable. It documents exactly where the live
  backend attaches without requiring the dependency to import or test this
  module.
- :class:`PlayerState` -- the higher-level state machine over an engine:
  idle/playing/paused/stopped, per-uri position memory, a sleep timer, an A-B
  loop, repeat, and a playback queue (PRD 19.3).
- :func:`player_status_text` -- a speech-friendly status line (PRD 19.4).

This module is wx-free, has no wall-clock reads (every time-advancing call takes
an explicit millisecond delta), and uses no randomness, so playback behavior is
reproducible in tests.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.apps.social.services.playback_engines import _REPEAT_MODES as _REPEAT_MODES
from quill.apps.social.services.playback_engines import REPEAT_ALL as REPEAT_ALL
from quill.apps.social.services.playback_engines import REPEAT_OFF as REPEAT_OFF
from quill.apps.social.services.playback_engines import REPEAT_ONE as REPEAT_ONE

# Player lifecycle states (PRD 19.3).
from quill.apps.social.services.playback_engines import STATE_IDLE as STATE_IDLE
from quill.apps.social.services.playback_engines import STATE_PAUSED as STATE_PAUSED
from quill.apps.social.services.playback_engines import STATE_PLAYING as STATE_PLAYING
from quill.apps.social.services.playback_engines import STATE_STOPPED as STATE_STOPPED
from quill.apps.social.services.playback_engines import Chapter as Chapter
from quill.apps.social.services.playback_engines import MediaEngine as MediaEngine
from quill.apps.social.services.playback_engines import MpvMediaEngine as MpvMediaEngine
from quill.apps.social.services.playback_engines import NullMediaEngine as NullMediaEngine
from quill.apps.social.services.playback_engines import Track as Track
from quill.apps.social.services.playback_engines import _clamp as _clamp


@dataclass
class ABLoop:
    """An A-B repeat region inside the current track (PRD 19.3 A-B loop)."""

    a_ms: int | None = None
    b_ms: int | None = None

    @property
    def active(self) -> bool:
        return self.a_ms is not None and self.b_ms is not None and self.b_ms > self.a_ms

    def to_dict(self) -> dict:
        return {"a_ms": self.a_ms, "b_ms": self.b_ms}


class PlayerState:
    """High-level player over a :class:`MediaEngine` (PRD 19.3).

    Adds everything the bare engine does not: a playback queue, per-uri position
    memory (resume where you left off), a sleep timer, an A-B loop, repeat
    modes, and chapter navigation. All of it is deterministic -- time only moves
    when :meth:`tick` is called with an explicit delta -- so the whole player is
    unit-testable without any audio backend.
    """

    def __init__(self, engine: MediaEngine | None = None) -> None:
        self.engine: MediaEngine = engine or NullMediaEngine()
        self.state: str = STATE_IDLE
        self.queue: list[Track] = []
        self.index: int = -1
        self.positions: dict[str, int] = {}  # uri -> remembered position
        self.chapters: list[Chapter] = []
        self.ab_loop = ABLoop()
        self.repeat: str = REPEAT_OFF
        self.sleep_remaining_ms: int | None = None
        self.skip_ms: int = 15_000  # configurable skip (PRD 19.3)

    # -- queue ---------------------------------------------------------------

    def set_queue(self, tracks: list[Track], *, start: int = 0) -> None:
        """Replace the queue and load ``start`` without auto-playing."""
        self.queue = list(tracks)
        if not self.queue:
            self.index = -1
            self.state = STATE_IDLE
            return
        self.index = _clamp(start, 0, len(self.queue) - 1)
        self._load_current()

    def enqueue(self, track: Track) -> None:
        """Append a track; load it if the queue was empty."""
        was_empty = not self.queue
        self.queue.append(track)
        if was_empty:
            self.index = 0
            self._load_current()

    @property
    def current(self) -> Track | None:
        if 0 <= self.index < len(self.queue):
            return self.queue[self.index]
        return None

    def _load_current(self) -> None:
        track = self.current
        if track is None:
            self.state = STATE_IDLE
            return
        self.engine.load(track.uri, track.duration_ms)
        self.ab_loop = ABLoop()
        remembered = self.positions.get(track.uri)
        if remembered:
            self.engine.seek_ms(remembered)
        self.state = STATE_STOPPED

    def next_track(self) -> bool:
        """Advance to the next queued track. Returns whether one was loaded."""
        self._remember()
        if self.index + 1 < len(self.queue):
            self.index += 1
        elif self.repeat == REPEAT_ALL and self.queue:
            self.index = 0
        else:
            return False
        self._load_current()
        if self.state != STATE_IDLE:
            self.play()
        return True

    def previous_track(self) -> bool:
        """Go to the previous track (or restart if past the beginning)."""
        self._remember()
        if self.index > 0:
            self.index -= 1
        else:
            self.engine.seek_ms(0)
            return False
        self._load_current()
        if self.state != STATE_IDLE:
            self.play()
        return True

    # -- transport -----------------------------------------------------------

    def play(self) -> None:
        if self.current is None:
            return
        self.engine.play()
        self.state = STATE_PLAYING

    def pause(self) -> None:
        if self.state == STATE_PLAYING:
            self.engine.pause()
            self.state = STATE_PAUSED
            self._remember()

    def toggle(self) -> None:
        if self.state == STATE_PLAYING:
            self.pause()
        else:
            self.play()

    def stop(self) -> None:
        self._remember()
        self.engine.stop()
        self.state = STATE_STOPPED

    def seek_ms(self, ms: int) -> None:
        self.engine.seek_ms(ms)
        self._remember()

    def skip_forward(self) -> None:
        self.engine.seek_ms(self.engine.position_ms() + self.skip_ms)
        self._remember()

    def skip_back(self) -> None:
        self.engine.seek_ms(self.engine.position_ms() - self.skip_ms)
        self._remember()

    def set_speed(self, speed: float) -> None:
        self.engine.set_speed(speed)

    def set_volume(self, volume: int) -> None:
        self.engine.set_volume(volume)

    # -- position memory -----------------------------------------------------

    def _remember(self) -> None:
        track = self.current
        if track is not None and track.uri:
            self.positions[track.uri] = self.engine.position_ms()

    def remembered_position(self, uri: str) -> int:
        return self.positions.get(uri, 0)

    # -- A-B loop + repeat ---------------------------------------------------

    def set_ab_loop(self, a_ms: int | None, b_ms: int | None) -> None:
        self.ab_loop = ABLoop(a_ms=a_ms, b_ms=b_ms)

    def clear_ab_loop(self) -> None:
        self.ab_loop = ABLoop()

    def set_repeat(self, mode: str) -> None:
        if mode not in _REPEAT_MODES:
            raise ValueError(f"unknown repeat mode: {mode}")
        self.repeat = mode

    # -- sleep timer ---------------------------------------------------------

    def set_sleep_timer(self, ms: int | None) -> None:
        self.sleep_remaining_ms = ms if ms is None or ms > 0 else None

    def cancel_sleep_timer(self) -> None:
        self.sleep_remaining_ms = None

    # -- chapters ------------------------------------------------------------

    def set_chapters(self, chapters: list[Chapter]) -> None:
        self.chapters = sorted(chapters, key=lambda c: c.start_ms)

    def current_chapter(self) -> Chapter | None:
        pos = self.engine.position_ms()
        found: Chapter | None = None
        for ch in self.chapters:
            if ch.start_ms <= pos:
                found = ch
            else:
                break
        return found

    def next_chapter(self) -> bool:
        pos = self.engine.position_ms()
        for ch in self.chapters:
            if ch.start_ms > pos:
                self.seek_ms(ch.start_ms)
                return True
        return False

    def previous_chapter(self) -> bool:
        pos = self.engine.position_ms()
        target: Chapter | None = None
        # a small guard so "previous" from just inside a chapter goes to the one before
        for ch in self.chapters:
            if ch.start_ms < pos - 1000:
                target = ch
            else:
                break
        if target is not None:
            self.seek_ms(target.start_ms)
            return True
        if self.chapters:
            self.seek_ms(self.chapters[0].start_ms)
            return True
        return False

    # -- the clock -----------------------------------------------------------

    def tick(self, delta_ms: int) -> None:
        """Advance logical time by ``delta_ms`` and apply loop/timer/queue rules.

        This is the single place time moves. It works only against
        :class:`NullMediaEngine` (which exposes :meth:`advance`); a live backend
        advances itself, so callers wire ``tick`` only in headless/test mode.
        """
        if delta_ms <= 0:
            return
        # Sleep timer counts down regardless of loop handling.
        if self.sleep_remaining_ms is not None:
            self.sleep_remaining_ms -= delta_ms
            if self.sleep_remaining_ms <= 0:
                self.sleep_remaining_ms = None
                self.pause()
                return
        if self.state != STATE_PLAYING:
            return
        advance = getattr(self.engine, "advance", None)
        if advance is None:
            return
        advance(delta_ms)
        self._remember()
        # A-B loop wins: wrap back to A when we reach B.
        if self.ab_loop.active and self.engine.position_ms() >= self.ab_loop.b_ms:
            self.engine.seek_ms(self.ab_loop.a_ms)
            self._remember()
            return
        # End of track handling.
        if self.engine.duration_ms() and self.engine.position_ms() >= self.engine.duration_ms():
            self._on_track_end()

    def _on_track_end(self) -> None:
        if self.repeat == REPEAT_ONE:
            self.engine.seek_ms(0)
            self.play()
            return
        if not self.next_track():
            self.state = STATE_STOPPED


def _fmt_ms(ms: int) -> str:
    """Format milliseconds as ``m:ss`` or ``h:mm:ss`` for speech (PRD 19.4)."""
    total = max(0, int(ms)) // 1000
    hours, rem = divmod(total, 3600)
    minutes, seconds = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def player_status_text(state: PlayerState) -> str:
    """A screen-reader-friendly one-line player status (PRD 19.4).

    Reports state, media type and title, position and duration, and the current
    chapter -- the fields a listener needs spoken, in a stable order, with no
    visual-only decoration.
    """
    track = state.current
    if track is None or state.state == STATE_IDLE:
        return "Player idle. Nothing loaded."

    verb = {
        STATE_PLAYING: "Playing",
        STATE_PAUSED: "Paused",
        STATE_STOPPED: "Stopped",
    }.get(state.state, "Idle")

    parts: list[str] = [verb]
    title = track.title or track.uri or "untitled"
    parts.append(f"{track.kind} {title}".strip())

    pos = state.engine.position_ms()
    dur = state.engine.duration_ms()
    if dur:
        parts.append(f"{_fmt_ms(pos)} of {_fmt_ms(dur)}")
    else:
        parts.append(f"at {_fmt_ms(pos)}")

    chapter = state.current_chapter()
    if chapter is not None:
        parts.append(f"chapter {chapter.title}".strip())

    if state.repeat != REPEAT_OFF:
        parts.append(f"repeat {state.repeat}")
    if state.ab_loop.active:
        parts.append(f"A-B loop {_fmt_ms(state.ab_loop.a_ms)}-{_fmt_ms(state.ab_loop.b_ms)}")
    if state.sleep_remaining_ms is not None:
        parts.append(f"sleep in {_fmt_ms(state.sleep_remaining_ms)}")

    return ". ".join(parts) + "."
