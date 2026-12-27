"""Who supplied what a Weather report shows, named once and spoken one way.

A Weather report mixes providers: a National Weather Service station and
forecast, Open-Meteo's model (cloud cover, sunrise, ultraviolet index, the
glance ahead, the daily outlook), the NOAA Storm Prediction Center's outlook and
the National Hurricane Center's storms. Weather 3.2.1 ended its current
conditions with "Source: National Weather Service" while lines above it came
from Open-Meteo and the Storm Prediction Center. The source line is now built
from the providers whose lines are actually on the screen, never typed in.

wx-free, strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable

NWS = "National Weather Service"
OPEN_METEO = "Open-Meteo"
SPC = "NOAA Storm Prediction Center"
NHC = "National Hurricane Center"
COCORAHS = "CoCoRaHS, the Community Collaborative Rain, Hail and Snow Network"


def unique(names: Iterable[str]) -> list[str]:
    """The names in first-seen order, each once, blanks dropped."""
    seen: list[str] = []
    for name in names:
        if name and name not in seen:
            seen.append(name)
    return seen


def spoken_list(names: Iterable[str]) -> str:
    """'A', 'A and B', 'A, B and C' -- the way the rest of Weather lists things."""
    items = unique(names)
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def source_label(names: Iterable[str]) -> str:
    """'Source: A' or 'Sources: A and B'; '' when nothing was used."""
    items = unique(names)
    if not items:
        return ""
    return f"{'Sources' if len(items) > 1 else 'Source'}: {spoken_list(items)}"
