"""The search grammar's filters that used to be words (2026-12-14).

``added:``, ``modified:`` and ``opened:`` were searched as the words "today"
or "never"; ``heading:`` and ``show:`` searched every column; ``has:transcript``
was parsed and ignored; and ``type:episode`` -- the example in the search box's
own help -- matched nothing, because the stored type is ``podcastEpisode``.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from quill.apps.beacon import search, search_dates
from quill.apps.beacon.db import BeaconStore
from quill.apps.beacon.model import Beacon, Location, Resource

#: A Wednesday, so this week and last week are unambiguous.
NOW = datetime(2026, 12, 16, 15, 30)


def _ms(dt: datetime) -> int:
    return int(dt.timestamp() * 1000)


# -- the date words -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "first", "after"),
    [
        ("today", "2026-12-16", "2026-12-17"),
        ("yesterday", "2026-12-15", "2026-12-16"),
        ("thisweek", "2026-12-14", "2026-12-21"),
        ("this-week", "2026-12-14", "2026-12-21"),
        ("lastweek", "2026-12-07", "2026-12-14"),
        ("thismonth", "2026-12-01", "2027-01-01"),
        ("lastmonth", "2026-11-01", "2026-12-01"),
        ("last7days", "2026-12-10", "2026-12-17"),
        ("last1day", "2026-12-16", "2026-12-17"),
        ("2026-03-14", "2026-03-14", "2026-03-15"),
        ("2026-02", "2026-02-01", "2026-03-01"),
        ("2025", "2025-01-01", "2026-01-01"),
    ],
)
def test_each_date_word_names_its_span(value, first, after):
    days = search_dates.span(value, NOW)
    assert days is not None
    assert (days[0].isoformat(), days[1].isoformat()) == (first, after)


@pytest.mark.parametrize("value", ["soon", "2026-02-30", "2026-13", "last0days", ""])
def test_a_value_that_is_no_date_names_no_span(value):
    assert search_dates.parse("added", value, NOW) is None


def test_before_and_after_are_open_ended():
    before = search_dates.parse("added", "before:2026", NOW)
    assert before.start is None and before.end == _ms(datetime(2026, 1, 1))
    after = search_dates.parse("opened", "after:lastweek", NOW)
    assert after.start == _ms(datetime(2026, 12, 14)) and after.end is None
    assert search_dates.parse("opened", "never", NOW).never


def test_an_unknown_date_value_is_searched_as_a_word():
    pq = search.parse("added:someday")
    assert pq.dates == [] and "someday" in pq.raw_fts


# -- against a library ----------------------------------------------------------------


@pytest.fixture
def store(tmp_path):
    return BeaconStore(str(tmp_path / "filters.db"))


def _add(store, title, *, rtype="web", added=None, opened=None, locations=(), metadata=None):
    res = Resource(title=title, type=rtype, primary_uri=f"https://x/{title}")
    if metadata:
        res.metadata = dict(metadata)
    b = Beacon(resource_id=res.resource_id, title=title, locations=list(locations))
    if added is not None:
        b.date_added = _ms(added)
    if opened is not None:
        b.last_opened = _ms(opened)
    store.put_beacon(b, resource=res)
    return b, res


def _titles(store, query):
    return sorted(b.title for b in search.search(store, query))


def test_added_and_opened_filter_by_date(store):
    now = datetime.now()
    _add(store, "Fresh", added=now, opened=now)
    _add(store, "Old", added=now - timedelta(days=400))
    _add(store, "Older", added=datetime(2020, 5, 1), opened=now - timedelta(days=60))
    assert _titles(store, "added:today") == ["Fresh"]
    assert _titles(store, "added:2020") == ["Older"]
    assert _titles(store, "added:before:2021") == ["Older"]
    assert _titles(store, "opened:never") == ["Old"]
    assert _titles(store, "opened:last30days") == ["Fresh"]
    assert _titles(store, "modified:today") == ["Fresh", "Old", "Older"]  # just saved


def test_heading_searches_only_the_heading(store):
    _add(store, "Policy page", locations=[Location(heading_path=["Refund rules"])])
    _add(store, "Refund blog")  # "refund" in the title, not a heading
    assert _titles(store, "heading:refund") == ["Policy page"]
    assert _titles(store, 'heading:"refund rules"') == ["Policy page"]
    assert _titles(store, "refund") == ["Policy page", "Refund blog"]


def test_show_finds_the_show_and_its_episodes(store):
    _b, show = _add(store, "Living Blindfully", rtype="podcastShow")
    _add(
        store,
        "Episode 300",
        rtype="podcastEpisode",
        metadata={"show_resource_id": show.resource_id},
    )
    _add(store, "Other episode", rtype="podcastEpisode")
    assert _titles(store, 'show:"living blind"') == ["Episode 300", "Living Blindfully"]
    assert _titles(store, "show:blindfully type:episode") == ["Episode 300"]


def test_has_transcript_needs_a_transcript(store):
    _add(
        store, "Quoted", rtype="transcriptQuote", locations=[Location(text_quote={"text": "hello"})]
    )
    _add(store, "Linked", rtype="podcastEpisode", metadata={"transcript_url": "https://x/t.vtt"})
    _add(store, "Bare", rtype="podcastEpisode")
    assert _titles(store, "has:transcript") == ["Linked", "Quoted"]


@pytest.mark.parametrize("word", ["episode", "Episode", "podcastEpisode", "podcastepisode"])
def test_type_accepts_the_short_name_and_any_case(store, word):
    _add(store, "Ep", rtype="podcastEpisode")
    _add(store, "Page")
    assert _titles(store, f"type:{word}") == ["Ep"]


def test_archived_is_the_opposite_of_not_archived(store):
    kept, _ = _add(store, "Kept")
    gone, _ = _add(store, "Filed")
    gone.archived = True
    store.put_beacon(gone)
    assert _titles(store, "archived") == ["Filed"]
    assert _titles(store, "not:archived") == ["Kept"]


def test_the_search_box_teaches_names_the_grammar_knows():
    """The help's examples must be filters, not words that happen to match nothing."""
    from pathlib import Path

    app = (Path(search.__file__).parent / "app.py").read_text(encoding="utf-8")
    for example in ("type:episode", "added:thisweek", "opened:never"):
        assert example in app
    assert search.resolve_type("episode") == "podcastEpisode"
    assert search_dates.parse("added", "thisweek") is not None
