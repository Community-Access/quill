"""Player's two skip settings and the elapsed / real-time reports."""

from __future__ import annotations

import math

from quill.core.media.player_info import spoken_duration
from quill.core.media.speed_scale import SPEED_LIMIT, SPEED_MIN

SKIP_SECONDS = (5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600)


def skip_seconds(value: object, *, book: bool) -> int:
    try:
        seconds = int(str(value))
    except ValueError:
        seconds = 0
    if seconds in SKIP_SECONDS:
        return seconds
    return 30 if book else 10


def step_skip(seconds: int, direction: int) -> int:
    index = SKIP_SECONDS.index(seconds) + direction
    return SKIP_SECONDS[max(0, min(index, len(SKIP_SECONDS) - 1))]


def time_at_speed(
    position_ms: int,
    length_ms: int,
    speed: float,
    *,
    sleep_seconds: int = 0,
    sleep_at_chapter: bool = False,
) -> str:
    """Cast's position, remaining time, speed and sleep, all spoken as durations."""
    if not math.isfinite(speed) or not SPEED_MIN <= speed <= SPEED_LIMIT:
        speed = 1.0
    position_ms = max(0, position_ms)
    if length_ms <= 0:
        text = f"{spoken_duration(position_ms)} in. The length is not known yet."
    else:
        position_ms = min(length_ms, position_ms)
        left = length_ms - position_ms
        real_ms = math.ceil(left / speed / 1000) * 1000
        text = f"{spoken_duration(position_ms)} of {spoken_duration(length_ms)}. "
        if speed != 1:
            text += f"{spoken_duration(left)} left, {spoken_duration(real_ms)} at {speed:g} times."
        else:
            text += f"{spoken_duration(real_ms)} left at normal speed."
    if sleep_at_chapter:
        text += " Sleep at the end of this chapter."
    elif sleep_seconds > 0:
        text += f" Sleep in {spoken_duration(sleep_seconds * 1000)}."
    return text
