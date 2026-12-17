"""The family's one playback speed scale: its bounds, its steps, its list, one clamp.

QUILL Cast, Quill Radio, Quill Media Player, QUILL Studio's player and the
player inside QUILL all play at speeds from this module and nowhere else. Each
app used to keep its own range -- 0.5 to 5 in one, 0.25 to 4 in another, 0.5 to
3 in a third -- so the same listener met three different "fastest" speeds in
one family, and one app announced speeds its engine was quietly capping.

The scale:

* **0.25 to 5 times** by default, with the pitch kept. The top is the family's
  Fastest speed setting (:mod:`quill.core.media.speed_prefs`), anything up to
  :data:`SPEED_LIMIT`, which is libmpv's own ceiling.
* **The lists move in quarter steps** -- 0.25, 0.5, ... 5, twenty speeds -- and
  then in whole numbers up to the Fastest speed (:func:`list_speeds`).
* **The keys move by the family's step mode**: quarter steps, fine steps of
  0.05, a step of the listener's own, or a percentage of the current speed
  (:func:`step_speed`).
* **Every speed is kept to two decimals** (:func:`clamp_speed`), so a speed
  reached by keys reads back exactly and matches the same number in a list.

The bounds and the clamp were first written for Cast, where splitting a step
from the range it had to stay inside let one half go missing (an ImportError on
a keypress); they live together here for the same reason, and
``quill.core.podcasts.speed_scale`` re-exports them so no Cast caller changed.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

import math
import re

from quill.core.calc.evaluator import CalculatorError, evaluate

__all__ = [
    "FINE_STEP",
    "LIST_STEP",
    "MPV_DEFAULT_TEMPO_CEILING",
    "NORMAL",
    "PRECISION",
    "QUICK_SPEEDS",
    "SPEED_LIMIT",
    "SPEED_MAX",
    "SPEED_MIN",
    "WINDOWS_ENGINE_MAX_SPEED",
    "clamp_fastest",
    "clamp_speed",
    "formula_error_text",
    "list_speeds",
    "parse_speed",
    "speed_label",
    "speed_phrase",
    "step_speed",
    "tempo_filter",
    "with_tempo_filter",
]

#: The slowest speed anything in the family plays.
SPEED_MIN = 0.25

#: The fastest speed by default -- the family's Fastest speed setting starts
#: here, and the quarter-step list ends here.
SPEED_MAX = 5.0

#: The fastest speed the Fastest speed setting can choose. libmpv refuses a
#: ``speed`` above 100 (checked against the bundled libmpv 0.41: 150 was
#: refused and the file played at the speed it already had).
SPEED_LIMIT = 100.0

#: Normal speed.
NORMAL = 1.0

#: The step of the speed lists and choices, and the default key step.
LIST_STEP = 0.25

#: The fine key step, "Fine speed steps (0.05)": fine enough to find the speed
#: that suits one narrator, small enough that holding the key gets there.
FINE_STEP = 0.05

#: Every speed is held to this precision: two decimals, which is what is shown,
#: spoken and saved.
PRECISION = 0.01

#: The speeds a menu offers outright. A chooser offers :func:`list_speeds`.
QUICK_SPEEDS: tuple[float, ...] = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0, 5.0)

#: The speed above which libmpv's automatically inserted pitch-keeping filter
#: (``scaletempo2``) goes silent unless it is told otherwise. Measured on the
#: bundled libmpv 0.41: audio at 8x with the pitch kept, silence at 8.25x.
MPV_DEFAULT_TEMPO_CEILING = 8.0


#: The fastest the Windows playback engines (Windows Media Player's ``wx.media``
#: backend and Windows Media Foundation) are trusted to play, keeping the pitch.
#: A player on one of them -- because libmpv is not installed -- stops here and
#: says why, rather than announcing a speed it is not playing.
WINDOWS_ENGINE_MAX_SPEED = 4.0


def _finite(value: object, fallback: float) -> float:
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return fallback
    return number if math.isfinite(number) else fallback


def clamp_fastest(value: object) -> float:
    """*value* as a Fastest speed setting: from 1 to :data:`SPEED_LIMIT`, two decimals.

    Anything unreadable is the default, :data:`SPEED_MAX`.
    """
    number = _finite(value, SPEED_MAX)
    return round(max(NORMAL, min(SPEED_LIMIT, number)), 2)


def clamp_speed(value: object, step: float = PRECISION, *, fastest: float = SPEED_LIMIT) -> float:
    """*value* as a speed this scale actually has: bounded, and on *step*.

    Bounded to :data:`SPEED_MIN` and *fastest* (never above
    :data:`SPEED_LIMIT`), and rounded to *step*, so every speed is one the keys
    can return to. Without the rounding, floating-point addition drifts -- ten
    presses of 0.05 from 1.0 arrive at 1.5000000000000002, which reads back as
    "1.5x" and then fails to match the 1.5 in a list.

    Rounded twice on purpose: 0.05 has no exact binary form, so the multiply
    carries its own error and 2.85 comes back as 2.8500000000000005.

    The default *fastest* is the absolute limit, so a speed **loaded** from a
    saved file is kept as it was; a speed **applied** to a player is clamped to
    the listener's Fastest speed by passing it here.

    Anything unreadable (``None``, text, NaN) is normal speed.
    """
    number = _finite(value, NORMAL)
    unit = step if step > 0 else PRECISION
    stepped = round(number / unit) * unit
    top = min(SPEED_LIMIT, max(SPEED_MIN, float(fastest)))
    return float(round(max(SPEED_MIN, min(top, stepped)), 2))


def list_speeds(fastest: float = SPEED_MAX) -> tuple[float, ...]:
    """The speeds a chooser offers, slowest first.

    Quarter steps from 0.25 to 5 (or to *fastest*, when that is lower) -- the
    twenty speeds of the default scale -- then whole numbers up to *fastest*,
    and *fastest* itself when it is not a whole number, so the top is always on
    the list. Built from integers, so no value carries rounding error.
    """
    top = clamp_fastest(fastest)
    quarters = [n / 4 for n in range(1, 21) if n / 4 <= top + 1e-9]
    wholes = [float(n) for n in range(6, int(math.floor(top + 1e-9)) + 1)]
    speeds = quarters + wholes
    if speeds[-1] < top - 1e-9:
        speeds.append(top)
    return tuple(speeds)


def speed_label(value: float) -> str:
    """A speed as a listener sees it: ``1.5x``, ``1x``, ``0.95x``.

    ``:g`` rather than a fixed number of decimals, so 1.0 is "1x" and not
    "1.00x" -- announcements read the value aloud and a trailing zero is a
    syllable that carries nothing.
    """
    return f"{clamp_speed(value):g}x"


def speed_phrase(value: float) -> str:
    """What is said when a speed is set: ``Speed 1.75``."""
    return f"Speed {clamp_speed(value):g}"


def step_speed(
    current: float,
    direction: int,
    *,
    step: float = LIST_STEP,
    percent: float = 0.0,
    fastest: float = SPEED_MAX,
) -> float:
    """The speed one press of Speed Up (*direction* > 0) or Speed Down moves to.

    With a *step*, the next multiple of it in that direction, so a speed off
    the grid lands back on it: at 1.35 with quarter steps, up is 1.5 and down
    is 1.25. With a *percent* (which wins over *step*), up multiplies by
    ``1 + percent/100`` -- 1 becomes 1.1 and 8 becomes 8.8 at ten percent -- and
    down divides by the same, so up then down returns to where it started.

    Always moves at least one hundredth when not at an end, and stays inside
    :data:`SPEED_MIN` and *fastest*.
    """
    here = clamp_speed(current, fastest=SPEED_LIMIT)
    top = clamp_fastest(fastest)
    if percent > 0:
        factor = 1.0 + percent / 100.0
        target = here * factor if direction > 0 else here / factor
    else:
        unit = max(PRECISION, step)
        index = here / unit
        if direction > 0:
            target = (math.floor(index + 1e-6) + 1) * unit
        else:
            target = (math.ceil(index - 1e-6) - 1) * unit
    result = clamp_speed(target, fastest=top)
    can_move = here < top if direction > 0 else here > SPEED_MIN
    if result == here and can_move:
        result = clamp_speed(here + (PRECISION if direction > 0 else -PRECISION), fastest=top)
    return result


# -- Set Speed: a number or a formula ------------------------------------------------

_RELATIVE_PERCENT = re.compile(r"^([+-])\s*(.+?)\s*(?:%|percent)$")
_TIMES_SUFFIX = re.compile(r"^(.*?\d)\s*(?:x|times)$")
_WORDS = {
    "double": "x2",
    "twice": "x2",
    "half": "/2",
    "halve": "/2",
    "normal": "1",
    "reset": "1",
}


def _number(text: str) -> float:
    try:
        value = float(evaluate(text))
    except OverflowError as error:
        raise CalculatorError("That result is too large to calculate.") from error
    if not math.isfinite(value):
        raise CalculatorError("That result is not a finite number.")
    return value


def parse_speed(text: str, current: float) -> float:
    """The speed *text* asks for, relative to *current* where it says so. Unclamped.

    ============  ==========================================================
    ``10``        10 times (``10x`` too)
    ``x2``        twice the current speed (``*2`` and ``double`` too)
    ``/2``        half the current speed (``half`` too)
    ``+0.5``      faster by 0.5; ``-0.25`` slower by 0.25
    ``+20%``      faster by 20 percent of the current speed; ``-10%`` slower
    ``150%``      1.5 times normal
    anything      any arithmetic the Calculator accepts: ``1.5 * 1.2``
    ============  ==========================================================

    Evaluated only through the Calculator's safe evaluator
    (:func:`quill.core.calc.evaluator.evaluate`) -- never ``eval``. Raises
    :class:`~quill.core.calc.evaluator.CalculatorError` with a plain reason for
    anything it cannot read, and for a speed that is not more than zero. The
    caller clamps with :func:`clamp_speed` and the listener's Fastest speed.
    """
    raw = " ".join(str(text or "").strip().lower().split())
    if not raw:
        raise CalculatorError("Type a speed, such as 1.5, or a change, such as +0.25.")
    raw = _WORDS.get(raw, raw)
    here = float(current)
    head, rest = raw[0], raw[1:].strip()
    if head in "x*×" and rest:
        result = here * _number(rest)
    elif head in "/÷" and rest:
        result = here / _nonzero(_number(rest))
    elif head in "+-" and rest:
        relative = _RELATIVE_PERCENT.match(raw)
        sign = 1.0 if head == "+" else -1.0
        if relative is not None:
            result = here * (1.0 + sign * _number(relative.group(2)) / 100.0)
        else:
            result = here + sign * _number(rest)
    else:
        times = _TIMES_SUFFIX.match(raw)
        result = _number(times.group(1) if times is not None else raw)
    if not math.isfinite(result) or result <= 0:
        raise CalculatorError("A speed has to be more than zero.")
    return result


def _nonzero(value: float) -> float:
    if value == 0:
        raise CalculatorError("You cannot divide by zero.")
    return value


def formula_error_text(error: BaseException) -> str:
    """The plain-language reason in a Calculator error, without its support code."""
    if isinstance(error, CalculatorError) and error.args:
        return str(error.args[0])
    return str(error)


# -- the pitch-keeping filter --------------------------------------------------------


def tempo_filter(fastest: float) -> str:
    """The libmpv audio filter that keeps the pitch up to *fastest*, or "".

    Empty while *fastest* is at or under :data:`MPV_DEFAULT_TEMPO_CEILING`:
    libmpv inserts the same filter itself whenever the speed is not 1, and its
    own ceiling already covers the default scale, so the default listener's
    audio path is exactly what it was. Above that, the filter is named
    explicitly with ``max-speed`` set to *fastest*, which libmpv then uses
    instead of inserting its own -- so a high speed is never silent.
    """
    top = clamp_fastest(fastest)
    if top <= MPV_DEFAULT_TEMPO_CEILING:
        return ""
    return f"scaletempo2=max-speed={top:g}"


def with_tempo_filter(chain: str, fastest: float) -> str:
    """*chain* (an mpv ``af`` value, possibly empty) with :func:`tempo_filter` last."""
    tempo = tempo_filter(fastest)
    base = str(chain or "").strip()
    if not tempo:
        return base
    return f"{base},{tempo}" if base else tempo
