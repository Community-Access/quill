"""Browse by Place, the pure half: gazetteer shape, distance, widening, random."""

from __future__ import annotations

import random

import pytest

from quill.core.radio import places, radio_browser
from quill.core.radio.models import RadioStation
from quill.core.radio.places_data import CITY_TABLE, COUNTRIES


def _station(name: str, url: str = "") -> RadioStation:
    return RadioStation(name=name, stream_url=url or f"https://example.test/{name}")


def test_every_table_line_is_well_formed_and_in_range() -> None:
    for line in CITY_TABLE.splitlines():
        parts = line.split("|")
        assert len(parts) == 5, line
        code, name, _region, lat, lon = parts
        assert code in COUNTRIES, line
        assert name.strip() == name and name, line
        assert -90 <= float(lat) <= 90 and -180 <= float(lon) <= 180, line


def test_every_listed_country_has_cities_and_no_city_is_orphaned() -> None:
    used = {line.split("|")[0] for line in CITY_TABLE.splitlines()}
    assert used == set(COUNTRIES)
    assert len(places.all_places()) == len(CITY_TABLE.splitlines())


def test_place_ids_are_unique_and_tab_free() -> None:
    ids = [p.place_id for p in places.all_places()]
    assert len(ids) == len(set(ids))
    assert not any("\t" in i or ":" in i for i in ids)


def test_two_cities_with_one_name_stay_distinguishable() -> None:
    labels = {p.label for p in places.all_places() if p.name == "Portland"}
    assert labels == {"Portland, Oregon", "Portland, Maine"}


def test_countries_are_alphabetical_with_counts_and_directory_names() -> None:
    entries = places.countries()
    names = [c.name.casefold() for c in entries]
    assert names == sorted(names)
    us = places.country("us")
    assert us is not None
    assert us.directory_name == "The United States Of America"
    assert us.city_count == len(places.cities("US"))
    assert places.country("ZZ") is None


def test_cities_sort_by_name_then_region() -> None:
    labels = [p.label for p in places.cities("US")]
    portland = [label for label in labels if label.startswith("Portland")]
    assert portland == ["Portland, Maine", "Portland, Oregon"]
    assert places.cities("zz") == []


def test_find_place_round_trips_every_id() -> None:
    for place in places.all_places():
        assert places.find_place(place.place_id) == place
    assert places.find_place("nope") is None


def test_spoken_includes_the_country() -> None:
    seattle = places.match_places("seattle")[0]
    assert seattle.spoken == "Seattle, Washington, United States"


def test_match_places_needs_every_word_and_prefers_prefix() -> None:
    assert places.match_places("") == []
    assert [p.name for p in places.match_places("sea")][0] == "Seattle"
    washington = places.match_places("washington dc")
    assert washington == [] or washington[0].name == "Washington"
    hits = places.match_places("portland maine")
    assert [p.label for p in hits] == ["Portland, Maine"]
    assert places.match_places("seattle", limit=0)  # limit is floored at one


def test_distance_known_pairs() -> None:
    assert places.distance_km(10, 20, 10, 20) == pytest.approx(0)
    # London to Paris is about 344 km.
    assert places.distance_km(51.51, -0.13, 48.86, 2.35) == pytest.approx(344, abs=5)
    # Symmetric, and safe across the antimeridian.
    assert places.distance_km(0, 179.5, 0, -179.5) == pytest.approx(111.2, abs=1)


def test_nearest_places_orders_by_distance() -> None:
    near = places.nearest_places(47.7, -122.3, count=3)
    assert near[0].name == "Seattle"
    assert len(near) == 3
    assert places.nearest_places(0, 0, count=0) == []


def test_stations_around_stops_at_the_first_radius_with_enough() -> None:
    calls: list[int] = []

    def fetch(_lat: float, _lon: float, radius: int):
        calls.append(radius)
        return [_station(f"s{i}") for i in range(10)]

    found, radius = places.stations_around(places.match_places("seattle")[0], fetch)
    assert len(found) == 10 and radius == places.CITY_RADIUS_KM
    assert calls == [places.CITY_RADIUS_KM]


def test_stations_around_widens_when_the_city_is_thin() -> None:
    def fetch(_lat: float, _lon: float, radius: int):
        return [_station("a")] * (2 if radius == 40 else 12)

    found, radius = places.stations_around(places.match_places("boise")[0], fetch)
    assert len(found) == 12 and radius == 120


def test_stations_around_keeps_the_better_result_if_a_wider_look_is_worse() -> None:
    def fetch(_lat: float, _lon: float, radius: int):
        return [_station("a")] * (3 if radius == 40 else 1)

    found, radius = places.stations_around(places.match_places("boise")[0], fetch)
    assert len(found) == 3 and radius == 40


def test_stations_around_with_nothing_anywhere() -> None:
    found, radius = places.stations_around(places.all_places()[0], lambda *_: [])
    assert found == [] and radius == 0


def test_pick_random_avoids_what_is_playing_when_it_can() -> None:
    stations = [_station("a", "u1"), _station("b", "u2")]
    rng = random.Random(7)
    assert {
        places.pick_random(stations, rng=rng, avoid_url="u1").stream_url for _ in range(20)
    } == {"u2"}


def test_pick_random_returns_the_only_station_even_if_playing() -> None:
    only = [_station("a", "u1")]
    assert places.pick_random(only, avoid_url="u1") is only[0]
    assert places.pick_random([]) is None


def test_pick_random_reaches_every_station() -> None:
    stations = [_station(str(i)) for i in range(4)]
    rng = random.Random(1)
    seen = {places.pick_random(stations, rng=rng).name for _ in range(80)}
    assert seen == {"0", "1", "2", "3"}


def test_radius_phrase_reads_as_speech() -> None:
    assert places.radius_phrase(40) == "within 40 kilometres"


def test_stations_near_asks_the_directory_in_metres(monkeypatch) -> None:
    paths: list[str] = []

    def fake(path: str):
        paths.append(path)
        return [{"name": "KEXP", "url_resolved": "https://a.example/s", "stationuuid": "u"}]

    monkeypatch.setattr(radio_browser, "_http_json", fake)
    found = radio_browser.stations_near(47.6062, -122.3321, 40)
    assert [s.name for s in found] == ["KEXP"]
    assert "geo_lat=47.6062" in paths[0] and "geo_long=-122.3321" in paths[0]
    assert "geo_distance=40000" in paths[0]
    assert "hidebroken=true" in paths[0] and "order=clickcount" in paths[0]


def test_stations_near_refuses_nonsense_without_asking(monkeypatch) -> None:
    monkeypatch.setattr(radio_browser, "_http_json", lambda _p: pytest.fail("no call expected"))
    assert radio_browser.stations_near(91, 0, 10) == []
    assert radio_browser.stations_near(0, 181, 10) == []


def test_stations_near_honours_safe_mode() -> None:
    with pytest.raises(radio_browser.RadioBrowserError):
        radio_browser.stations_near(1, 1, 10, safe_mode=True)
