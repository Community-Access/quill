"""Voice-command parsing for the media player (PRD Section 9.7 / 18).

The pure, testable half of voice control: turn a recognized phrase into a
:class:`VoiceIntent` (an action plus an optional numeric argument). The live mic
capture and speech recognition are wired separately in the UI and feed their
recognized text here; this module has no audio and no engine, so the whole
command grammar is unit-tested.

Every intent maps to a player command that also has a key/menu -- voice is purely
additive.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from quill.core.media.timecode import parse_timecode

_DEFAULT_SKIP_SECONDS = 30

_ONES = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60}


@dataclass(frozen=True, slots=True)
class VoiceIntent:
    """A recognized command: an ``action`` and an optional integer ``value``.

    ``value`` is milliseconds for ``skip``/``seek``, whole minutes for ``sleep``
    and hundredths of normal speed for ``speed`` (250 is 2.5 times).
    """

    action: str
    value: int = 0


def _words_to_int(text: str) -> int | None:
    """Parse a small number from digits or words (0-99)."""
    text = text.strip().lower()
    if not text:
        return None
    if text.isdigit():
        return int(text)
    total = 0
    matched = False
    for token in text.replace("-", " ").split():
        if token in _TENS:
            total += _TENS[token]
            matched = True
        elif token in _ONES:
            total += _ONES[token]
            matched = True
        elif token.isdigit():
            total += int(token)
            matched = True
    return total if matched else None


_UNIT_SECONDS = {
    "hour": 3600,
    "hours": 3600,
    "minute": 60,
    "minutes": 60,
    "min": 60,
    "second": 1,
    "seconds": 1,
    "sec": 1,
}


def _parse_spoken_time(text: str) -> int | None:
    """Parse a spoken/typed time into milliseconds ('1:23:45', 'one hour twenty')."""
    text = text.strip().lower()
    try:
        return parse_timecode(text)
    except Exception:  # noqa: BLE001 - fall through to the spoken-units form
        pass
    total = 0
    current = 0
    found_unit = False
    for token in re.sub(r"[^a-z0-9\s-]", " ", text).replace("-", " ").split():
        if token in _UNIT_SECONDS:
            total += current * _UNIT_SECONDS[token]
            current = 0
            found_unit = True
        elif token in _TENS:
            current += _TENS[token]
        elif token in _ONES:
            current += _ONES[token]
        elif token.isdigit():
            current += int(token)
    if not found_unit:
        return None
    return total * 1000


_SPEED_PHRASE = re.compile(
    r"^(?:set (?:the )?speed(?: to)?|speed(?: to)?|play at|playback speed)\s+(.+?)"
    r"(?:\s*(?:x|times(?: speed)?|times normal|speed))?$"
)


def _spoken_speed(text: str) -> int | None:
    """ "speed 2.5", "set speed to three", "play at 4 and a half times" -> hundredths.

    On the family's speed scale (:mod:`quill.core.media.speed_scale`): 0.25 up to
    the scale's absolute limit. The player clamps to the listener's Fastest speed.
    ``None`` when the phrase is not a speed or holds no number.
    """
    from quill.core.media.speed_scale import SPEED_LIMIT, SPEED_MIN, clamp_speed

    match = _SPEED_PHRASE.match(text)
    if match is None:
        return None
    spoken = match.group(1).strip()
    half = spoken.endswith(" and a half")
    if half:
        spoken = spoken[: -len(" and a half")].strip()
    try:
        value = float(spoken)
    except ValueError:
        whole = _words_to_int(spoken)
        if whole is None:
            return None
        value = float(whole)
    if half:
        value += 0.5
    if value <= 0:
        return None
    return int(round(clamp_speed(min(max(value, SPEED_MIN), SPEED_LIMIT)) * 100))


def _spoken_seconds(text: str, default_unit: int) -> int | None:
    """Parse a spoken amount ("two minutes", "90 seconds", "5") into seconds.

    A number followed by a unit word keeps that unit; a bare number is worth
    ``default_unit`` seconds each (1 for skips, 60 for sleep). ``None`` when the
    phrase holds no number at all.
    """
    total = 0
    current = 0
    pending = False
    seen = False
    for token in re.sub(r"[^a-z0-9\s-]", " ", text.lower()).replace("-", " ").split():
        if token in _UNIT_SECONDS:
            if pending:
                total += current * _UNIT_SECONDS[token]
                current = 0
                pending = False
        elif token in _TENS:
            current += _TENS[token]
            pending = seen = True
        elif token in _ONES:
            current += _ONES[token]
            pending = seen = True
        elif token.isdigit():
            current += int(token)
            pending = seen = True
    if pending:
        total += current * default_unit
    return total if seen else None


def parse_voice_command(text: str) -> VoiceIntent | None:
    """Parse a recognized phrase into a :class:`VoiceIntent`, or ``None``."""
    if not isinstance(text, str):
        return None
    t = " ".join(text.strip().lower().split())
    if not t:
        return None

    # Fixed commands (order matters: check specific before generic).
    # Up Next first (player.md 10.4): "play this next" holds "next", and
    # "what's next" is a question about the queue, not a chapter.
    if t.replace("'", "") in {"whats next", "what is next", "whats queued", "what is queued"}:
        return VoiceIntent("whats_next")
    if t in {"play this next", "play it next", "play next", "play that next"}:
        return VoiceIntent("play_next")
    if t in {"queue this", "queue it", "queue that", "queue", "add to queue", "enqueue"}:
        return VoiceIntent("queue")
    if "next chapter" in t or t in {"next", "skip chapter"}:
        return VoiceIntent("next_chapter")
    if "previous chapter" in t or "back a chapter" in t or "last chapter" in t or t == "previous":
        return VoiceIntent("prev_chapter")
    if t in {"play pause", "toggle"}:
        return VoiceIntent("toggle")
    if t in {"play", "resume", "start", "unpause", "continue"}:
        return VoiceIntent("play")
    if t in {"pause", "hold"}:
        return VoiceIntent("pause")
    if t in {"stop", "halt"}:
        return VoiceIntent("stop")
    if "bookmark" in t:
        return VoiceIntent("bookmark")
    if "where am i" in t or "how much" in t or "how far" in t or "time left" in t:
        return VoiceIntent("where_am_i")
    if "mute" in t or "unmute" in t:
        return VoiceIntent("mute")
    speed = _spoken_speed(t)
    if speed is not None:
        return VoiceIntent("speed", speed)
    if "faster" in t or "speed up" in t:
        return VoiceIntent("faster")
    if "slower" in t or "slow down" in t:
        return VoiceIntent("slower")
    if "volume up" in t or "louder" in t:
        return VoiceIntent("volume_up")
    if "volume down" in t or "quieter" in t or "softer" in t:
        return VoiceIntent("volume_down")
    if "summarize" in t or "summary" in t:
        return VoiceIntent("summarize")
    if "recap" in t or "catch me up" in t:
        return VoiceIntent("recap")

    if "sleep" in t:
        if "off" in t or "cancel" in t or "never" in t:
            return VoiceIntent("sleep", 0)
        if "chapter" in t:
            return VoiceIntent("sleep_eoc")
        seconds = _spoken_seconds(t.replace("sleep", " "), 60)
        if seconds:
            return VoiceIntent("sleep", -(-seconds // 60))
        return None

    skip = re.search(
        r"\b(skip|jump|go|rewind|fast forward)\b.*?\b(back\w*|forward\w*|ahead)\b(.*)", t
    )
    # "go ahead" is ordinary speech, not a command: "ahead" only counts after
    # "skip" or "jump".
    if skip and skip.group(2) == "ahead" and skip.group(1) not in {"skip", "jump"}:
        skip = None
    if skip:
        seconds = _spoken_seconds(skip.group(3), 1) or _DEFAULT_SKIP_SECONDS
        delta = seconds * 1000 * (-1 if "back" in skip.group(2) else 1)
        return VoiceIntent("skip", delta)
    if "rewind" in t:
        seconds = _spoken_seconds(t.split("rewind", 1)[1], 1) or _DEFAULT_SKIP_SECONDS
        return VoiceIntent("skip", -seconds * 1000)
    if "fast forward" in t or "forward" in t:
        return VoiceIntent("skip", _DEFAULT_SKIP_SECONDS * 1000)

    goto = re.search(r"\b(go to|jump to|seek to|go|jump)\b\s+(.+)", t)
    if goto:
        ms = _parse_spoken_time(goto.group(2))
        if ms is not None:
            return VoiceIntent("seek", ms)

    return None


__all__ = ["VoiceIntent", "parse_voice_command"]
