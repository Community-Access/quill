"""Browse by Place: country, then city, then the stations there.

Radio Garden's draw for a screen-reader user is walking the world by place.
This is that walk, built on Radio Browser (see :mod:`quill.core.radio.places`)
and living in the same Browse Stations tree as every other source, so it has
the tree's keys, its Favorites, its Find and its F1 help for free.

Node grammar (all opaque to the UI)::

    place                         the countries that have cities
    placecountry:<ISO>            "Everywhere in <country>", then its cities
    placecity:<place-id>          "Random station from <city>", then the stations
    placerandom:<place-id>        one station at random (a folder of one)

**Choosing a place is "near me".** The person picks the country and city; the
program never asks the computer where it is, so there is no location consent to
get wrong. Stations come from a radius around the city's centre, and only
stations that publish their coordinates can be found that way -- the radius
phrase on the Random row says how far the search reached.

**"Random from this city" is a folder of one**, not a dialog command: opening
it picks a station and shows it as the only row, so Enter plays it and the tree
needs no new kind of row. Opening it again picks again.
"""

from __future__ import annotations

import random
from collections.abc import Callable

from quill.core.radio import places, radio_browser
from quill.core.radio.browse_nodes import BrowseNode, folder, leaf, make_id
from quill.core.radio.models import RadioStation

#: Injectable so tests choose the "random" station.
_rng = random.Random()


def _stations_for(place: places.Place, *, safe_mode: bool) -> tuple[list[RadioStation], int]:
    radio_browser.refuse_in_safe_mode(safe_mode)

    def fetch(lat: float, lon: float, radius_km: int) -> list[RadioStation]:
        return radio_browser.stations_near(lat, lon, radius_km, safe_mode=safe_mode)

    return places.stations_around(place, fetch)


def browse_places(_args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """The root: countries, each saying how many cities it has."""
    radio_browser.refuse_in_safe_mode(safe_mode)
    return [
        folder(make_id("placecountry", entry.code), entry.name, child_count=entry.city_count)
        for entry in places.countries()
    ]


def browse_place_country(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """A country: every station in it, then its cities."""
    radio_browser.refuse_in_safe_mode(safe_mode)
    entry = places.country(args[0]) if args else None
    if entry is None:
        return []
    nodes = [
        folder(
            make_id("rbcountry", entry.directory_name),
            f"Everywhere in {entry.name}",
            note="every station, then by region",
        )
    ]
    nodes.extend(
        folder(make_id("placecity", city.place_id), city.label)
        for city in places.cities(entry.code)
    )
    return nodes


def browse_place_city(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """A city: a random pick first, then the stations around it."""
    place = places.find_place(args[0]) if args else None
    if place is None:
        return []
    stations, radius = _stations_for(place, safe_mode=safe_mode)
    if not stations:
        return []
    nodes = [
        folder(
            make_id("placerandom", place.place_id),
            f"Random station from {place.label}",
            note=f"one of {len(stations)}, {places.radius_phrase(radius)}",
        )
    ]
    nodes.extend(leaf(station) for station in stations)
    return nodes


def browse_place_random(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """One station chosen at random from around a city."""
    place = places.find_place(args[0]) if args else None
    if place is None:
        return []
    stations, radius = _stations_for(place, safe_mode=safe_mode)
    pick = places.pick_random(stations, rng=_rng)
    if pick is None:
        return []
    return [leaf(pick, note=f"random, {places.radius_phrase(radius)} of {place.label}")]


#: Registered into ``browse_sources._HANDLERS``.
HANDLERS: dict[str, Callable[..., list[BrowseNode]]] = {
    "place": browse_places,
    "placecountry": browse_place_country,
    "placecity": browse_place_city,
    "placerandom": browse_place_random,
}
