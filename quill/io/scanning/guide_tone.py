"""The camera's guiding tone: where the page or face is, as one smooth sound.

Jeff's design (C:\\QS\\sound.md and its listening demo, 2026-12-08): one
unbroken tone that

- comes **from the side it is on**, sliding to the centre as you move it to the
  middle, and always agreeing with the spoken guidance. For a face that is
  your side: the camera faces you, so the picture's left is your right, as
  "Move the camera to your right" already says. For a page it is the
  picture's own left and right, as "Move the page left" already says (the
  view of a document camera or a phone held over the page);
- is **higher** when it is too high and lower when too low, settling on a middle
  note (about 600 Hz, within one octave) when level;
- is **quiet when too far** away, a comfortable middle loudness when right, and
  **loud when too close**, never above the sound volume chosen for QUILL;
- falls silent when nothing is in view.

:func:`target_for` turns what the camera sees into a :class:`Target`;
:class:`GuideSynth` makes the sound, gliding to each new target so nothing
steps or clicks. Both are pure (numpy, no window, no audio device) so the tests
can hold every case; ``quill.apps.scan_camera_tone`` plays it.
"""

from __future__ import annotations

import math
import threading
from dataclasses import dataclass
from typing import Any

import numpy as np

RATE = 44100
#: The middle note, and how far the pitch may move: half an octave each way.
MIDDLE_HZ = 600.0
#: The loudest the tone gets ("too close"), before the user's sound volume.
PEAK = 0.6
#: Seconds the tone takes to glide most of the way to a new target.
GLIDE = 0.12
#: Where a face should sit (as in camera_frames: a little above the middle).
FACE_Y = 0.45
#: A face's width, as a share of the picture: right between these.
FACE_NEAR, FACE_FAR = 0.45, 0.25
#: The share of the picture a page's corners should cover: right between these.
PAGE_FAR, PAGE_NEAR = 0.60, 0.85


@dataclass(frozen=True)
class Target:
    """What the tone should say. Each value runs from -1 to 1.

    pan: -1 is fully to your left, 1 fully to your right.
    height: -1 too low, 0 level, 1 too high.
    distance: -1 too far away, 0 right, 1 too close.
    """

    pan: float = 0.0
    height: float = 0.0
    distance: float = 0.0


def _clamp(value: float) -> float:
    return max(-1.0, min(1.0, value))


def _area(corners: Any) -> float:
    """The share of the picture inside four corners (the shoelace formula)."""
    points = list(corners)
    total = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1], strict=True):
        total += x1 * y2 - x2 * y1
    return abs(total) / 2


def _between(value: float, low: float, high: float, span: float) -> float:
    """0 inside low..high, sliding to -1 below and 1 above over *span*."""
    if value < low:
        return _clamp(-(low - value) / span)
    if value > high:
        return _clamp((value - high) / span)
    return 0.0


def target_for(view: Any) -> Target | None:
    """The tone for *view* (a camera_frames PageView or FaceView); None for silence."""
    if hasattr(view, "size"):  # a FaceView
        if view.count != 1:
            return None
        distance = _between(view.size, FACE_FAR, FACE_NEAR, 0.2)
        if view.cut and distance >= 0:
            distance = max(distance, 0.6)  # cut off by the edges: too close
        return Target(
            pan=_clamp(-(view.x - 0.5) * 2.5),
            height=_clamp((FACE_Y - view.y) * 3),
            distance=distance,
        )
    if not view.found:
        return None
    if len(view.corners) != 4:
        # Cut off by the picture's edge, so no corners: too close, and pulled
        # towards the edges it runs off.
        if not view.cut:
            return None
        sides = set(view.cut)
        return Target(
            pan=_clamp(("right" in sides) - ("left" in sides) * 1.0) * 0.8,
            height=_clamp(("top" in sides) - ("bottom" in sides) * 1.0) * 0.8,
            distance=1.0 if len(sides) >= 2 else 0.5,
        )
    xs = [c[0] for c in view.corners]
    ys = [c[1] for c in view.corners]
    cover = _area(view.corners)
    distance = _between(cover, PAGE_FAR, PAGE_NEAR, 0.3)
    if len(view.cut) >= 2:
        distance = 1.0  # cut off on two or more sides: too close
    return Target(
        pan=_clamp((sum(xs) / 4 - 0.5) * 2.5),
        height=_clamp((0.5 - sum(ys) / 4) * 3),
        distance=distance,
    )


class GuideSynth:
    """One continuous tone that glides to whatever :meth:`aim` last asked for.

    :meth:`render` is called from the audio thread for each block; :meth:`aim`
    and :meth:`duck` from the camera's. The phase runs on across blocks, and the
    pitch, pan and loudness ease towards the target sample by sample, so a
    change of target never clicks.
    """

    def __init__(self, volume: float = 1.0, rate: int = RATE) -> None:
        self.rate = rate
        self.volume = max(0.0, min(1.0, volume))
        self._lock = threading.Lock()
        self._target: Target | None = None
        self._duck_until = 0.0
        self._clock = 0.0
        self._phase = 0.0
        # Start silent, centred and level.
        self._pan = 0.0
        self._freq = MIDDLE_HZ
        self._gain = 0.0

    def aim(self, target: Target | None) -> None:
        """Glide to *target*; None fades to silence."""
        with self._lock:
            self._target = target

    def duck(self, seconds: float) -> None:
        """Play at a third of the loudness for *seconds*, under spoken guidance."""
        with self._lock:
            self._duck_until = max(self._duck_until, self._clock + seconds)

    def render(self, frames: int) -> np.ndarray:
        """The next *frames* samples, as a (frames, 2) float32 stereo block."""
        with self._lock:
            target, ducked = self._target, self._clock < self._duck_until
            self._clock += frames / self.rate
        if target is None:
            pan, freq, gain = self._pan, self._freq, 0.0
        else:
            pan = target.pan
            freq = MIDDLE_HZ * 2 ** (target.height / 2)
            gain = (0.7 + 0.3 * target.distance) * PEAK * self.volume
            if ducked:
                gain /= 3
        # A one-pole glide, sample by sample.
        step = 1 - math.exp(-1 / (GLIDE * self.rate))
        ease = 1 - (1 - step) ** np.arange(1, frames + 1)
        pans = self._pan + (pan - self._pan) * ease
        freqs = self._freq + (freq - self._freq) * ease
        gains = self._gain + (gain - self._gain) * ease
        self._pan, self._freq, self._gain = float(pans[-1]), float(freqs[-1]), float(gains[-1])
        phases = self._phase + np.cumsum(2 * math.pi * freqs / self.rate)
        self._phase = float(phases[-1] % (2 * math.pi))
        tone = (np.sin(phases) + 0.15 * np.sin(2 * phases)) / 1.15 * gains
        angles = (pans + 1) * math.pi / 4  # equal-power pan
        block = np.stack([tone * np.cos(angles), tone * np.sin(angles)], axis=1)
        return block.astype(np.float32)
