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
