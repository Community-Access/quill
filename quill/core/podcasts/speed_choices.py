"""The speeds a chooser offers, with Custom for one the keys can set (R21).

The Manager's speed dropdown once offered nine values and snapped anything else
to the nearest one. That was honest while the only way to set a speed was the dropdown.
It is not any more: Speed Up and Speed Down step 0.05, so a show set to 1.15x by
the keyboard displayed as 1.25x and -- worse -- was *saved* as 1.25x the moment
anything else on the page was changed. The control quietly overwrote a value the
listener had set with a key.

So a speed that is not on the list gets its own entry, labelled for what it
is, and selecting anything else is the only way to leave it. The list is built
per show rather than held as a constant, because whether Custom exists depends on
the show.

Labels are derived from numbers and never parsed back. Doing it the other way
round is how a show saved at 2.0 came to display as 1.0x: ``f"{2.0:g}x"`` is
``"2x"``, which was not in a list spelled ``"2.0x"``, so the lookup missed and
fell back to normal while the episode carried on at 2x.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

from quill.core.media.speed_scale import SPEED_MAX, list_speeds
from quill.core.podcasts.speed_scale import clamp_speed

__all__ = ["OFFERED", "choices_for", "index_for", "speed_at"]

#: The speeds offered outright at the family's default Fastest speed: the
#: twenty quarter steps from 0.25 to 5 (:func:`quill.core.media.speed_scale.list_speeds`).
#: A listener with a higher Fastest speed is offered whole numbers above 5 as well.
OFFERED: tuple[float, ...] = list_speeds()


def _label(value: float) -> str:
    return f"{value:g}x"


def _offered(fastest: float) -> tuple[float, ...]:
    return OFFERED if fastest == SPEED_MAX else list_speeds(fastest)


def choices_for(speed: float, fastest: float = SPEED_MAX) -> tuple[str, ...]:
    """The labels to show, with a Custom entry when *speed* is not offered.

    Custom goes **last**, so the familiar values keep the positions somebody
    has learned and a new entry never shifts them. *fastest* is the family's
    Fastest speed, which decides how far the list goes.
    """
    offered = _offered(fastest)
    resolved = clamp_speed(speed)
    labels = tuple(_label(value) for value in offered)
    if any(abs(value - resolved) < 1e-9 for value in offered):
        return labels
    return labels + (f"{_label(resolved)} (custom)",)


def index_for(speed: float, fastest: float = SPEED_MAX) -> int:
    """Which row of :func:`choices_for` is selected for *speed*.

    An exact match is exact; anything else is the Custom row, which is the last
    one. Never the nearest offered value -- that is the snap this module exists
    to stop.
    """
    offered = _offered(fastest)
    resolved = clamp_speed(speed)
    for index, value in enumerate(offered):
        if abs(value - resolved) < 1e-9:
            return index
    return len(offered)


def speed_at(index: int, speed: float, fastest: float = SPEED_MAX) -> float:
    """The speed a row means. The Custom row means the speed it was built from,
    so selecting it changes nothing -- it is a statement, not a command."""
    offered = _offered(fastest)
    if 0 <= index < len(offered):
        return offered[index]
    return clamp_speed(speed)
