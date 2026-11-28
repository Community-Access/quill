"""Browse by Place: the places, and the arithmetic of standing in one.

Radio Garden's pull for a screen-reader user is browsing by place -- a country,
then a city, then the stations there -- plus "near me" and "random from this
city". Radio Garden has no official API and refuses automated requests, so this
is built on Radio Browser, which QUILL already uses and which can be asked for
the stations within a radius of a point. This module is the part that needs no
network and no window: the bundled gazetteer (:mod:`places_data`), the distance
arithmetic, how far to look, and the random pick.

**"Near me" never reads a location.** The person chooses the place, from the
same country-then-city list as everything else. Nothing here asks the operating
system where the computer is, so there is nothing to consent to and nothing to
leak; a person who is somewhere they would rather not say is not made to say it.

Pure and wx-free; the one network call lives in
``radio_browser.stations_near``.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache

from quill.core.radio.models import RadioStation
from quill.core.radio.places_data import CITY_TABLE, COUNTRIES

#: How far from the middle of a city counts as "in" it, in kilometres. A city's
#: stations sit in its suburbs and transmitter sites as much as its centre, so
#: the first look is wide enough to catch those and no wider.
CITY_RADIUS_KM = 40

#: When the first look finds fewer stations than this, look again further out.
#: A small city's radio is often a regional station that serves the county.
MIN_STATIONS = 8

#: The radii to try, in order, until one yields :data:`MIN_STATIONS`.
RADIUS_LADDER_KM: tuple[int, ...] = (CITY_RADIUS_KM, 120)

_EARTH_RADIUS_KM = 6371.0088


@dataclass(frozen=True, slots=True)
class Country:
    """A country that has at least one city in the gazetteer."""

    code: str
    name: str
    #: The name Radio Browser lists the country under; what ``rbcountry`` needs.
    directory_name: str
    city_count: int


@dataclass(frozen=True, slots=True)
class Place:
    """One city: somewhere to stand."""

    country_code: str
    name: str
    region: str
    latitude: float
    longitude: float

    @property
    def place_id(self) -> str:
        """A stable id: country, then name, then region (tabs never occur)."""
        return f"{self.country_code}/{self.name}/{self.region}"

    @property
    def label(self) -> str:
        """What the list shows and says: "Seattle, Washington" or "Paris"."""
        return f"{self.name}, {self.region}" if self.region else self.name

    @property
    def country_name(self) -> str:
        return COUNTRIES[self.country_code][0]

    @property
    def spoken(self) -> str:
        """The label with its country, for a place heard out of context."""
        return f"{self.label}, {self.country_name}"


@lru_cache(maxsize=1)
def _all_places() -> tuple[Place, ...]:
    places: list[Place] = []
    for line in CITY_TABLE.splitlines():
        parts = line.split("|")
        if len(parts) != 5 or parts[0] not in COUNTRIES:
            continue
        code, name, region, lat, lon = parts
        places.append(Place(code, name, region, float(lat), float(lon)))
    return tuple(places)


def all_places() -> tuple[Place, ...]:
    """Every city in the gazetteer, in table order."""
    return _all_places()


def countries() -> list[Country]:
    """Countries with at least one city, alphabetical by the name shown."""
    counts: dict[str, int] = {}
    for place in _all_places():
        counts[place.country_code] = counts.get(place.country_code, 0) + 1
    result = [
        Country(code, COUNTRIES[code][0], COUNTRIES[code][1], count)
        for code, count in counts.items()
    ]
    return sorted(result, key=lambda c: c.name.casefold())


def country(code: str) -> Country | None:
    """The gazetteer entry for an ISO code (any case), or ``None``."""
    wanted = code.strip().upper()
    for entry in countries():
        if entry.code == wanted:
            return entry
    return None


def cities(code: str) -> list[Place]:
    """A country's cities, alphabetical by name then region."""
    wanted = code.strip().upper()
    found = [p for p in _all_places() if p.country_code == wanted]
    return sorted(found, key=lambda p: (p.name.casefold(), p.region.casefold()))


def find_place(place_id: str) -> Place | None:
    """The place a :attr:`Place.place_id` names, or ``None`` for anything else."""
    for place in _all_places():
        if place.place_id == place_id:
            return place
    return None


def match_places(query: str, limit: int = 50) -> list[Place]:
    """Cities whose name, region or country contains every word of *query*.

    Case- and accent-blind enough for a person typing "sao paulo" or "washington
    dc"; names that *start* with the query sort first.
    """
    words = [w for w in query.casefold().split() if w]
    if not words:
        return []
    hits: list[tuple[int, Place]] = []
    for place in _all_places():
        haystack = f"{place.name} {place.region} {place.country_name}".casefold()
        if all(word in haystack for word in words):
            starts = 0 if place.name.casefold().startswith(words[0]) else 1
            hits.append((starts, place))
    hits.sort(key=lambda pair: (pair[0], pair[1].name.casefold(), pair[1].region.casefold()))
    return [place for _starts, place in hits[: max(1, limit)]]


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two points, in kilometres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    d_lat = p2 - p1
    d_lon = math.radians(lon2 - lon1)
    a = math.sin(d_lat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(d_lon / 2) ** 2
    return 2 * _EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def nearest_places(latitude: float, longitude: float, count: int = 5) -> list[Place]:
    """The *count* gazetteer cities closest to a point, nearest first."""
    ranked = sorted(
        _all_places(),
        key=lambda p: distance_km(latitude, longitude, p.latitude, p.longitude),
    )
    return ranked[: max(0, count)]


def stations_around(
    place: Place,
    fetch: Callable[[float, float, int], Sequence[RadioStation]],
    *,
    ladder: Iterable[int] = RADIUS_LADDER_KM,
    minimum: int = MIN_STATIONS,
) -> tuple[list[RadioStation], int]:
    """Stations around *place*, widening the search until there are enough.

    *fetch* is ``(latitude, longitude, radius_km) -> stations``; passing it in
    keeps this free of the network and testable with a list. Returns the
    stations and the radius that produced them. A wider look is only kept when
    it found more: a second pass that turned up fewer (a flaky directory) never
    replaces a better first one.
    """
    best: list[RadioStation] = []
    best_radius = 0
    for radius in ladder:
        found = list(fetch(place.latitude, place.longitude, radius))
        if len(found) > len(best):
            best, best_radius = found, radius
        if len(best) >= minimum:
            break
    return best, best_radius


def pick_random(
    stations: Sequence[RadioStation],
    *,
    rng: random.Random | None = None,
    avoid_url: str = "",
) -> RadioStation | None:
    """One station at random, preferring not to repeat *avoid_url*.

    "Random from this city" is a tool for finding something new, so a pick that
    lands on what is already playing is a wasted press whenever there is
    anything else to choose from. With only that one station it is still
    returned: the honest answer to "surprise me" in a one-station town.
    """
    if not stations:
        return None
    generator = rng or random
    pool = [s for s in stations if s.stream_url != avoid_url] or list(stations)
    return pool[generator.randrange(len(pool))]


def radius_phrase(radius_km: int) -> str:
    """How far the search reached, as a person would say it."""
    return f"within {radius_km} kilometres"
