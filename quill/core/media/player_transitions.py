"""Clock and boundary calculations for standalone Player transitions."""

from __future__ import annotations

from dataclasses import dataclass

FADE_SECONDS = 2.0
GAIN_MODES = ("no", "track", "album")


@dataclass(frozen=True, slots=True)
class Fade:
    reason: str
    start: float
    finish: float

    def level(self, volume: int, now: float) -> int:
        """Sample elapsed time, so a busy event loop cannot stretch the fade."""
        span = self.finish - self.start
        fraction = min(1, max(0, (self.finish - now) / span)) if span > 0 else 0
        return round(min(100, max(0, volume)) * fraction)


def seconds_left(end_ms: int, position_ms: int, speed: float) -> float:
    return max(0, end_ms - position_ms) / (1000 * max(0.25, speed))


def crossfade_seconds(raw: object) -> int:
    try:
        value = int(str(raw))
    except ValueError:
        return 0
    return value if 1 <= value <= 10 else 0


def overlap_levels(progress: float) -> tuple[float, float]:
    """Equal-power envelopes, with exact zero at each silent end."""
    from math import cos, pi, sin

    if progress <= 0:
        return 1.0, 0.0
    if progress >= 1:
        return 0.0, 1.0
    angle = progress * pi / 2
    return cos(angle), sin(angle)
