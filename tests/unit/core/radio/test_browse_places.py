"""Browse by Place in the Browse Stations tree: the nodes, and what they say."""

from __future__ import annotations

import random

import pytest

from quill.core.radio import browse_places, browse_sources, places, radio_browser
from quill.core.radio.browse_nodes import make_id, split_id
from quill.core.radio.models import RadioStation


def _stations(count: int) -> list[RadioStation]:
    return [RadioStation(name=f"S{i}", stream_url=f"https://x.test/{i}") for i in range(count)]


@pytest.fixture
def near(monkeypatch):
    """Replace the one network call; record what was asked."""
    calls: list[tuple[float, float, int]] = []
    answers: dict[int, list[RadioStation]] = {40: _stations(10), 120: _stations(20)}

    def fake(lat, lon, radius, limit=200, *, safe_mode=False):
        calls.append((lat, lon, radius))
        return answers.get(radius, [])

    monkeypatch.setattr(radio_browser, "stations_near", fake)
    return calls, answers


def test_by_place_is_a_root_source_and_every_kind_is_expandable() -> None:
    assert ("place", "By Place") in browse_sources.ROOT_SOURCES
    for kind in ("place", "placecountry:US", "placecity:US/Seattle/Washington", "placerandom:x"):
        assert browse_sources.is_expandable(kind)


def test_the_root_lists_countries_with_city_counts() -> None:
    nodes = browse_sources.browse("place")
    assert [n.label for n in nodes] == [c.name for c in places.countries()]
    assert all(n.is_folder and n.child_count for n in nodes)
    assert "United States, " in nodes[[n.label for n in nodes].index("United States")].spoken_label


def test_a_country_offers_everywhere_first_then_its_cities() -> None:
    nodes = browse_sources.browse(make_id("placecountry", "US"))
    first = nodes[0]
    assert first.label == "Everywhere in United States"
    assert split_id(first.node_id) == ("rbcountry", ["The United States Of America"])
    assert [n.label for n in nodes[1:]] == [c.label for c in places.cities("US")]
    assert all(split_id(n.node_id)[0] == "placecity" for n in nodes[1:])


def test_an_unknown_country_or_city_is_an_empty_branch_not_an_error() -> None:
    assert browse_sources.browse("placecountry:ZZ") == []
    assert browse_sources.browse("placecity:nope") == []
    assert browse_sources.browse("placerandom:nope") == []


def test_a_city_is_random_first_then_stations_and_says_how_far_it_looked(near) -> None:
    calls, _ = near
    seattle = places.match_places("seattle")[0]
    nodes = browse_sources.browse(make_id("placecity", seattle.place_id))
    assert nodes[0].label == "Random station from Seattle, Washington"
    assert nodes[0].note == "one of 10, within 40 kilometres"
    assert split_id(nodes[0].node_id) == ("placerandom", [seattle.place_id])
    assert [n.label for n in nodes[1:]] == [f"S{i}" for i in range(10)]
    assert calls == [(seattle.latitude, seattle.longitude, 40)]


def test_a_thin_city_widens_and_says_so(near) -> None:
    _, answers = near
    answers[40] = _stations(2)
    boise = places.match_places("boise")[0]
    nodes = browse_sources.browse(make_id("placecity", boise.place_id))
    assert nodes[0].note == "one of 20, within 120 kilometres"


def test_a_city_with_no_stations_is_empty(near) -> None:
    _, answers = near
    answers.clear()
    assert browse_sources.browse(make_id("placecity", places.all_places()[0].place_id)) == []


def test_random_is_a_single_playable_row_and_follows_the_rng(near, monkeypatch) -> None:
    monkeypatch.setattr(browse_places, "_rng", random.Random(3))
    seattle = places.match_places("seattle")[0]
    node_id = make_id("placerandom", seattle.place_id)
    picks = {browse_sources.browse(node_id)[0].label for _ in range(40)}
    assert len(picks) > 3
    rows = browse_sources.browse(node_id)
    assert len(rows) == 1 and rows[0].is_leaf and rows[0].station is not None
    assert "Seattle, Washington" in rows[0].note


def test_safe_mode_shows_nothing_and_asks_nothing(near) -> None:
    calls, _ = near
    assert browse_sources.browse("place", safe_mode=True) == []
    assert browse_sources.browse("placecountry:US", safe_mode=True) == []
    city = places.all_places()[0].place_id
    assert browse_sources.browse(make_id("placecity", city), safe_mode=True) == []
    assert calls == []
