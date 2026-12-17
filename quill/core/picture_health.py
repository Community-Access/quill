"""Live picture health (VIDEO-003, drop.md G6): say when a picture goes black or freezes.

A blind presenter cannot see that the screen capture went black, a protected
video turned to a black box, or the camera stalled on one frame; the verifier
finds a black stretch only after the take. So while recording, each picture
stream also sends a tiny grey copy of every frame (64 by 36, split off after
the picture is made, so the recording and its timing are untouched), and this
watches it:

* **Black**: the whole frame at or near black, for :data:`PATIENCE_S`.
* **Frozen**: frames byte-identical while the picture is *expected to move*
  for :data:`PATIENCE_S`. A camera always moves (its sensor is never silent, so
  two live frames are never identical); a screen moves only when something on
  it changes, so the screen is judged frozen only while the pointer is moving
  inside the recorded area and the picture is not following it. A still
  desktop or title card is never reported.

Each change is said **once**, and so is the recovery; a standing state is
never repeated. wx-free and clock-injected, so it is tested with fixture frames.
"""

from __future__ import annotations

import time
from collections.abc import Callable

#: The grey side copy's size, in pixels.
HEALTH_SIZE = (64, 36)
HEALTH_FRAME_BYTES = HEALTH_SIZE[0] * HEALTH_SIZE[1]
#: How long a fault lasts before it is said (VIDEO-003's patience period).
PATIENCE_S = 3.0
#: Judge at most this often; every frame still arrives, most are skipped.
SAMPLE_EVERY_S = 0.25
#: Black: limited-range video black is 16, so allow a little above it.
BLACK_MEAN = 24
BLACK_PEAK = 40


def is_black(frame: bytes) -> bool:
    """The whole frame at or near video black (a dark room still has highlights)."""
    if not frame:
        return False
    return max(frame) <= BLACK_PEAK and sum(frame) / len(frame) <= BLACK_MEAN


class PictureHealth:
    """One picture stream's black and frozen watch, said once each way.

    *on_change* receives ``(sentence, fault)``: ``fault`` is True when the
    picture went wrong and False when it recovered. *expect_motion* answers
    whether the picture should be changing right now; ``None`` means always
    (a camera).
    """

    def __init__(
        self,
        name: str,
        on_change: Callable[[str, bool], None],
        *,
        expect_motion: Callable[[], bool] | None = None,
        patience: float = PATIENCE_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.name = name
        self.on_change = on_change
        self.expect_motion = expect_motion
        self.patience = patience
        self.clock = clock
        #: The fault said and not yet recovered: "", "black" or "frozen".
        self.said = ""
        self._previous: bytes | None = None
        self._since: dict[str, float] = {}
        self._last_sample = float("-inf")

    def restart(self) -> None:
        """A new segment: forget the frames, keep what was said, so a picture
        that comes back after a pause is still announced as back."""
        self._previous = None
        self._since.clear()
        self._last_sample = float("-inf")

    def feed(self, frame: bytes) -> None:
        now = self.clock()
        if now - self._last_sample < SAMPLE_EVERY_S:
            return
        self._last_sample = now
        black = is_black(frame)
        identical = self._previous is not None and frame == self._previous
        self._previous = frame
        moving_expected = self.expect_motion() if self.expect_motion is not None else True
        # A black picture is also identical frame to frame: black wins.
        frozen = identical and moving_expected and not black
        state = "black" if black else "frozen" if frozen else ""
        for fault in ("black", "frozen"):
            if state == fault:
                self._since.setdefault(fault, now)
            elif fault != "frozen" or not identical:
                # A still frame with no motion expected neither confirms nor
                # clears a freeze; anything that changes clears it.
                self._since.pop(fault, None)
        if self.said and self.said not in self._since:
            self._say_recovered()
        # Said only while the fault is showing now, so a freeze that began with
        # the pointer moving is not reported once the pointer has stopped.
        since = self._since.get(state) if state else None
        if not self.said and since is not None and now - since >= self.patience:
            self._say_fault(state)

    def _say_fault(self, fault: str) -> None:
        self.said = fault
        what = "has gone black" if fault == "black" else "has frozen"
        self.on_change(f"The {self.name} picture {what}.", True)

    def _say_recovered(self) -> None:
        fault, self.said = self.said, ""
        what = "is showing again" if fault == "black" else "is moving again"
        self.on_change(f"The {self.name} picture {what}.", False)


# -- the FFmpeg side output -------------------------------------------------


def health_split(chain: str) -> list[str]:
    """*chain* for the recording, and a 64 by 36 grey copy of every frame for
    live picture health (VIDEO-003, drop.md G6), split off after the picture
    is made. Every frame goes both ways: thinning the copy with ``fps`` would
    hold back FFmpeg's ``time=``, which sizes each segment's sound."""
    width, height = HEALTH_SIZE
    return [
        "-filter_complex",
        f"[0:v]{chain},split=2[rec][health];"
        f"[health]scale={width}:{height}:flags=fast_bilinear,format=gray[hv]",
        "-map",
        "[rec]",
    ]


def health_output() -> list[str]:
    """The grey copy to standard output, one frame per recorded frame."""
    return ["-map", "[hv]", "-fps_mode", "passthrough", "-f", "rawvideo", "pipe:1"]
