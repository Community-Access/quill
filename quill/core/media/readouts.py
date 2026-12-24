"""What the family's players say when asked, as words: one source, no wx.

QUILL Player, Quill Radio's recordings player and QUILL Cast answer the same
readout keys (``quill.ui.radio.winamp_keys``): Alt+Shift+1 for the time
elapsed, Alt+Shift+2 for the time remaining, Alt+Shift+3 (or Shift+T) for the
length and Alt+Shift+5 for the play order -- and QUILL Player the JAWS Winamp
scripts' Alt+Shift+T, R and S as well. Each surface knows its own numbers; this
module turns them into the sentence, so the three say the same thing in the
same words. Times are durations ("12 minutes 5 seconds"), never clock faces,
as everywhere else in the family.

It also holds the small rules behind the other new keys, kept pure so they are
tested without a window: a relative jump typed as ``+5:00`` or ``back 2:30``,
the end-of-track review start, the balance in words, the volume presets and
"track 3 of 12".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from quill.core.media.timecode import format_spoken, parse_timecode

#: Alt+Shift+7, 8 and 9 (and in the Player Ctrl+Alt+comma, period, slash).
VOLUME_PRESETS: tuple[int, int, int] = (33, 66, 100)

#: How much of the end Shift+R plays, in seconds; Preferences chooses.
REVIEW_SECONDS: tuple[int, ...] = (5, 10, 15, 20, 30, 60)
REVIEW_DEFAULT = 10

#: Balance runs from 100 percent left (-100) to 100 percent right (100).
BALANCE_STEP = 10


def elapsed_text(position_ms: int) -> str:
    """Alt+Shift+1: "Elapsed 12 minutes 5 seconds"."""
    return f"Elapsed {format_spoken(position_ms)}"


def remaining_text(position_ms: int, length_ms: int) -> str:
    """Alt+Shift+2: "40 minutes 2 seconds left", or why it cannot say."""
    if length_ms <= 0:
        return "The length is not known, so neither is the time left."
    return f"{format_spoken(max(0, length_ms - position_ms))} left"


def length_text(length_ms: int) -> str:
    """Alt+Shift+3 or Shift+T: "Total length 58 minutes"."""
    if length_ms <= 0:
        return "The length is not known."
    return f"Total length {format_spoken(length_ms)}"


def track_of(index: int, count: int) -> str:
    """ "Track 3 of 12" for a 0-based *index*, or "" when there is one track."""
    if count <= 1 or not 0 <= index < count:
        return ""
    return f"Track {index + 1} of {count}"


def with_track_of(title: str, index: int, count: int) -> str:
    """The title, then where it sits: "Bravo, track 2 of 3"."""
    where = track_of(index, count)
    return f"{title}, {where[0].lower()}{where[1:]}" if where else title


@dataclass(frozen=True, slots=True)
class PlayOrder:
    """Everything Alt+Shift+5 reports. ``None`` leaves a part out: a surface
    with no queue has no repeat to report, and says nothing about it."""

    shuffle: bool | None = None
    repeat: str | None = None  # "off", "all" or "one"
    stop_after_current: bool | None = None
    stop_marker: str = ""  # "after track 7, Charlie", or "" for none
    sleep_left_ms: int | None = None  # None: off
    sleep_at_end_of: str = ""  # "this chapter" or "this track"
    volume: int | None = None
    #: Whether this surface knows its sleep timer. Cast's and Radio's timers
    #: live elsewhere, so "sleep timer off" there could be untrue: say nothing.
    has_sleep: bool = False


_REPEAT_WORDS = {"off": "repeat off", "all": "repeat all", "one": "repeat this track"}


def play_order_text(order: PlayOrder) -> str:
    """Alt+Shift+5, nothing changed: "Shuffle off, repeat all, ... volume 60."."""
    parts: list[str] = []
    if order.shuffle is not None:
        parts.append("shuffle on" if order.shuffle else "shuffle off")
    if order.repeat is not None:
        parts.append(_REPEAT_WORDS.get(order.repeat, "repeat off"))
    if order.stop_after_current is not None:
        parts.append(
            "stop after this track on" if order.stop_after_current else "stop after this track off"
        )
    if order.stop_marker:
        parts.append(f"stop marker {order.stop_marker}")
    if order.sleep_at_end_of:
        parts.append(f"sleep at the end of {order.sleep_at_end_of}")
    elif order.sleep_left_ms is not None:
        parts.append(f"sleep in {format_spoken(order.sleep_left_ms)}")
    elif order.has_sleep:
        parts.append("sleep timer off")
    if order.volume is not None:
        parts.append(f"volume {order.volume}")
    text = ", ".join(parts)
    return f"{text[0].upper()}{text[1:]}." if text else ""


_BACK_WORDS = re.compile(r"^(back|backward|backwards|rewind|minus|-)\s*", re.IGNORECASE)
_FORWARD_WORDS = re.compile(r"^(forward|forwards|ahead|plus|\+)\s*", re.IGNORECASE)


def parse_relative_jump(text: str) -> int | None:
    """A relative jump as signed milliseconds, or None when it is not one.

    Accepts what a listener types: ``+5:00``, ``-30``, ``back 2:30``,
    ``forward 1:00:00``, ``minus 90``, ``+1m30s``. A bare time with no sign is
    forward. Zero is not a jump, so it is None too.
    """
    raw = str(text or "").strip()
    sign = 1
    back = _BACK_WORDS.match(raw)
    if back:
        sign, raw = -1, raw[back.end() :]
    else:
        forward = _FORWARD_WORDS.match(raw)
        if forward:
            raw = raw[forward.end() :]
    try:
        amount = parse_timecode(raw.strip())
    except Exception:  # noqa: BLE001 - InvalidTimecodeError and friends: not a jump
        return None
    return sign * amount if amount > 0 else None


def jump_words(delta_ms: int) -> str:
    """ "back 2 minutes 30 seconds" or "forward 5 minutes"."""
    way = "back" if delta_ms < 0 else "forward"
    return f"{way} {format_spoken(abs(delta_ms))}"


def review_start(length_ms: int, seconds: int, *, end_ms: int | None = None) -> int:
    """Where Shift+R starts: *seconds* before the end of the track, or of the
    chapter that ends at *end_ms*. Never before the start."""
    end = length_ms if end_ms is None else min(end_ms, length_ms or end_ms)
    return max(0, end - max(1, int(seconds)) * 1000)


def balance_text(balance: int) -> str:
    """The Balance slider in words: "centre", "20 percent left", "full right"."""
    value = max(-100, min(100, int(balance)))
    if value == 0:
        return "centre"
    side = "left" if value < 0 else "right"
    if abs(value) == 100:
        return f"full {side}"
    return f"{abs(value)} percent {side}"


def balance_gains(balance: int) -> tuple[float, float]:
    """(left, right) gain for *balance*: the far side is turned down, never up."""
    value = max(-100, min(100, int(balance))) / 100
    return (1.0 - value if value > 0 else 1.0, 1.0 + value if value < 0 else 1.0)


__all__ = [
    "BALANCE_STEP",
    "REVIEW_DEFAULT",
    "REVIEW_SECONDS",
    "VOLUME_PRESETS",
    "PlayOrder",
    "balance_gains",
    "balance_text",
    "elapsed_text",
    "jump_words",
    "length_text",
    "parse_relative_jump",
    "play_order_text",
    "remaining_text",
    "review_start",
    "track_of",
    "with_track_of",
]
