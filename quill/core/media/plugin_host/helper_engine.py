"""The helper as an engine: what Player's panel calls, as protocol messages.

Split from :mod:`.router` (GATE-11). :class:`HelperEngine` has the methods of
Player's libmpv engine and turns each into a line on the helper's pipe; it
plays nothing itself and imports nothing from the helper process.

Three things it keeps true:

* **The position is media time at any speed.** The helper reports where in the
  file the sound being heard is; between two reports the position moves on by
  the clock times the speed, so the readout and the time left never lag.
* **A seek shows where it is going** until the helper has been heard there.
* **Between two files the position is the old file's end.** The helper goes on
  to the next file by itself (gapless, or a crossfade); until Player has taken
  the new file up (:meth:`HelperEngine.adopt`), the position stays at the end
  of the one Player still shows, so the place Player saves for it is right.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from quill.core.media.plugin_host.errors import PluginHostError
from quill.core.media.plugin_host.filters import helper_filters
from quill.core.media.plugin_host.session import PluginHostSession


@dataclass(frozen=True)
class NextTrack:
    """The file that follows the playing one when it ends by itself."""

    path: str
    start_ms: int = 0
    #: The crossfade to mix into it, in ms (0: join with no gap and no overlap).
    fade_ms: int = 0


def mpv_gain(percent: int) -> float:
    """libmpv's volume is cubic (``(v/100)**3``); the helper's gain matches it."""
    level = max(0, min(100, int(percent))) / 100.0
    return float(level**3)


class HelperEngine:
    """The helper as an engine: what Player's panel calls, as protocol messages."""

    def __init__(self, session: PluginHostSession, *, clock: Callable[[], float] = time.monotonic):
        self.session = session
        self._clock = clock
        self._paused = True
        self._length_ms = 0
        self._target_ms = 0
        self._target_id = 0  # the open or seek whose landing the position waits for
        self._rate = 1.0
        self._held = False  # between two files: the position is the old one's end
        self._adopting = False  # adopted, and no report from inside the new file yet
        self.open_id = 0

    def open(self, path: str, *, start_ms: int, paused: bool) -> int:
        self._paused = paused
        self._held = self._adopting = False
        self._target_ms = max(0, start_ms)
        self._length_ms = 0
        # The id first: "opened" can come back before the send has returned.
        ident = self.session.next_id()
        self._target_id = self.open_id = ident
        self.session.send(
            "open", ident=ident, path=path, start=self._target_ms / 1000.0, paused=paused
        )
        return ident

    def opened(self, duration_s: float) -> int:
        self._length_ms = max(0, int(duration_s * 1000))
        return self._length_ms

    def play(self) -> None:
        self._paused = False
        self.session.send("play")

    def pause(self) -> None:
        self._paused = True
        self.session.send("pause")

    def stop(self) -> None:
        self.pause()
        self.seek(0, resume=False)

    def finished(self) -> None:
        """The file played out. The helper is paused there, so a change of speed
        or effects after the end decodes nothing and cannot report the end twice."""
        self._paused = True
        try:
            self.session.send("pause")
        except PluginHostError:
            pass  # a helper already gone is reported by its loss

    def seek(self, ms: int, *, resume: bool | None = None) -> None:
        self._target_ms = max(0, int(ms))
        # The file it is for: the helper may already be decoding the next one.
        self._target_id = self.session.send(
            "seek", pos=self._target_ms / 1000.0, track=self.open_id
        )
        if resume is True and self._paused:
            self.play()
        elif resume is False and not self._paused:
            self.pause()

    def position_ms(self) -> int:
        session = self.session
        if self._held:
            return self._length_ms
        if session.position_since < self._target_id:
            return self._target_ms  # the seek has not been heard yet
        if session.position_track not in (0, self.open_id):
            if self._adopting:
                return self._target_ms  # just taken up: the last report was the old file's
            return self._length_ms  # the helper is already in the file that follows
        self._adopting = False
        heard = session.position
        if not self._paused and session.position_at:
            heard += min(0.5, max(0.0, self._clock() - session.position_at)) * self._rate
        return int(heard * 1000)

    def length_ms(self) -> int:
        return self._length_ms

    def is_playing(self) -> bool:
        return not self._paused

    def set_volume(self, percent: int) -> None:
        self.session.send("volume", gain=mpv_gain(percent))

    def set_filters(self, chain: str) -> None:
        self.session.send("filters", filters=helper_filters(chain))

    def set_rate(self, rate: float) -> None:
        """Play at *rate*: the helper stretches the time and keeps the pitch."""
        self._rate = float(rate)
        self.session.send("speed", rate=self._rate)

    # -- the file that follows ---------------------------------------------------
    def cue(self, track: NextTrack | None) -> int:
        """Tell the helper what follows (None: nothing); returns the cue's id."""
        if track is None:
            self.session.send("cue", path="")
            return 0
        return self.session.send(
            "cue",
            path=track.path,
            start=max(0, track.start_ms) / 1000.0,
            fade=max(0, track.fade_ms) / 1000.0,
        )

    def hold_end(self) -> None:
        """The helper went on to the next file: stay at this one's end until it is adopted."""
        self._held = True

    def adopt(self, ident: int, length_ms: int, start_ms: int = 0) -> None:
        """Player took up the file the helper went on to (cue *ident*): it is the open one now.

        Until the helper's next report, which comes from inside the new file,
        the position is where that file began -- never the old file's last
        place measured against the new file's length.
        """
        self._held = False
        self._adopting = True
        self.open_id = ident
        self._length_ms = max(0, int(length_ms))
        self._target_ms = max(0, int(start_ms))

    def close(self) -> None:
        self.session.close()


__all__ = ["HelperEngine", "NextTrack", "mpv_gain"]
