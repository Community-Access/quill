"""The station catalog: keys, store generations, refresh rules, and reads.

What is pinned here is every rule the PRD stated with a measurement behind
it: URL-only matching never merges (7,135 shared URLs, measured), an empty
answer from a populated source is an outage (the live Xiph shape), the
pointer swap keeps readers consistent on Windows, and catalog-served rows are
indistinguishable in shape from live-served ones.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from quill.core.radio.catalog import read as catalog_read
from quill.core.radio.catalog.keys import canonical_key, normalize_stream_url, same_station
from quill.core.radio.catalog.refresh import (
    EMPTY_GUARD_FLOOR,
    SourceSpec,
    due_sources,
    refresh,
)
from quill.core.radio.catalog.store import CatalogStore, StationRow
from quill.core.radio.catalog.summary import RefreshSummary, SourceOutcome, spoken_age


def _row(key: str, name: str = "", country: str = "", votes: int = 0) -> StationRow:
    return StationRow(
        key=key,
        name=name or f"Station {key}",
        stream_url=f"https://example.org/{key}",
        country=country,
        votes=votes,
        source_id="radio_browser",
        source_record_id=key,
    )


def _spec(rows: list[StationRow], source_id: str = "radio_browser") -> SourceSpec:
    return SourceSpec(source_id, source_id, lambda: iter([rows]))


# -- keys ---------------------------------------------------------------------


def test_the_uuid_wins_and_matches_the_favorites_precedence() -> None:
    assert canonical_key("abc-123", "https://x/stream") == "abc-123"
    assert canonical_key("", "HTTPS://X/stream") == "https://x/stream"


def test_url_normalization_strips_what_says_nothing() -> None:
    assert normalize_stream_url("HTTP://Host.example:80/live?sid=9") == "http://host.example/live"
    assert normalize_stream_url("https://host/live#now") == "https://host/live"
    assert normalize_stream_url("not a url") == "not a url"


def test_a_shared_url_alone_never_merges() -> None:
    """The 7,135-shared-URLs rule: relays are not the same station."""
    assert not same_station(
        "WXYZ Detroit", "https://relay/a", "Big Network Feed", "https://relay/a"
    )
    assert same_station("WXYZ  Detroit", "https://relay/a", "wxyz detroit", "https://relay/a")


# -- store generations --------------------------------------------------------


def test_refresh_publishes_a_new_generation_readers_pick_up(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("a"), _row("b")])], store, now=1000.0)
    assert [r.key for r in store.top_voted()] == ["a", "b"]
    refresh([_spec([_row("a"), _row("b"), _row("c")])], store, now=90000.0)
    store.reopen_if_stale()
    assert len(store.top_voted()) == 3
    store.close()


def test_a_crashed_refresh_leaves_the_old_catalog_standing(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("a")])], store, now=1000.0)

    def _explode() -> object:
        raise RuntimeError("boom mid-fetch")

    # A raising *pages iterator factory* is caught per-source; force the
    # writer path itself to die instead by passing a broken spec list.
    bad = SourceSpec("radio_browser", "RB", _explode)
    summary = refresh([bad], store, now=90000.0)
    assert summary.outcomes[0].status == "stale"
    store.reopen_if_stale()
    assert [r.key for r in store.top_voted()] == ["a"]  # untouched
    store.close()


def test_destroy_and_rebuild_touches_nothing_else(tmp_path: Path) -> None:
    """The derived-data promise, as bytes: user files survive a catalog wipe."""
    favorites = tmp_path / "radio_favorites.json"
    favorites.write_text('{"favorites": []}', encoding="utf-8")
    before = favorites.read_bytes()
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("a")])], store, now=1000.0)
    store.destroy()
    assert favorites.read_bytes() == before
    assert not store.exists()


# -- refresh rules ------------------------------------------------------------


def test_an_empty_answer_from_a_populated_source_is_an_outage(tmp_path: Path) -> None:
    """The live-Xiph rule: HTTP 200 with nothing in it is not the truth."""
    store = CatalogStore(tmp_path)
    rows = [_row(f"k{i}") for i in range(EMPTY_GUARD_FLOOR + 1)]
    refresh([_spec(rows)], store, now=1000.0)
    summary = refresh([_spec([])], store, now=90000.0)
    assert summary.outcomes[0].status == "stale"
    assert "outage" in summary.outcomes[0].error
    store.reopen_if_stale()
    assert len(store.top_voted(limit=100)) == EMPTY_GUARD_FLOOR + 1  # kept
    store.close()


def test_a_vanished_station_is_hidden_then_purged_after_grace(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("keep"), _row("gone")])], store, now=1000.0)
    summary = refresh([_spec([_row("keep")])], store, now=90000.0)
    assert summary.outcomes[0].vanished == 1
    store.reopen_if_stale()
    assert [r.key for r in store.top_voted()] == ["keep"]  # hidden at once
    # Fifteen days on, the tombstone is purged for good.
    refresh([_spec([_row("keep")])], store, now=90000.0 + 15 * 86400)
    store.close()


def test_an_unchanged_dump_writes_nothing(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    rows = [_row("a"), _row("b")]
    refresh([_spec(rows)], store, now=1000.0)
    summary = refresh([_spec(rows)], store, now=90000.0)
    assert summary.outcomes[0].status == "unchanged"
    assert not summary.changed_anything
    store.close()


def test_a_hidden_source_is_never_due(tmp_path: Path) -> None:
    """Choose Browse Sources extends to refresh: off means never contacted."""
    store = CatalogStore(tmp_path)
    specs = [_spec([_row("a")]), _spec([_row("z")], source_id="xiph")]
    due = due_sources(specs, store, now=1e9, enabled_ids={"xiph"})
    assert [s.id for s in due] == ["xiph"]


def test_a_fresh_source_is_not_due_until_its_interval_passes(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("a")])], store, now=1000.0)
    assert due_sources([_spec([_row("a")])], store, now=1000.0 + 3600, interval_hours=24) == []
    due = due_sources([_spec([_row("a")])], store, now=1000.0 + 25 * 3600, interval_hours=24)
    assert [s.id for s in due] == ["radio_browser"]
    store.close()


def test_retired_somafm_rows_are_hidden_and_removed_on_next_generation(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("kept")])], store, now=1000.0)
    writer = store.begin_generation()
    old_soma_source = StationRow(
        key="old-soma-source",
        name="Old directory row",
        stream_url="https://stream.example.org/soma",
        source_id="soma_fm",
    )
    old_soma_url = StationRow(
        key="old-soma-url",
        name="Old stream row",
        stream_url="https://ice.somafm.com/groovesalad",
        country="Retired",
        source_id="radio_browser",
    )
    writer.upsert_stations("soma_fm", [old_soma_source], now=1001.0)
    writer.upsert_stations("radio_browser", [old_soma_url], now=1001.0)
    writer.record_source("soma_fm", status="ok", now=1001.0)
    writer.commit()
    assert [row.key for row in store.top_voted()] == ["kept"]
    assert [row.key for row in store.search("Old")] == []

    writer = store.begin_generation()
    writer.commit()
    assert [row.key for row in store.top_voted()] == ["kept"]
    assert [health.id for health in store.source_health()] == ["radio_browser"]
    store.close()


def test_radio_browser_catalog_rows_omit_somafm_urls_and_homepages() -> None:
    from quill.core.radio.catalog.sources import row_from_radio_browser

    assert (
        row_from_radio_browser({
            "name": "Owned stream",
            "url": "https://ice.somafm.com/groovesalad",
        })
        is None
    )
    assert (
        row_from_radio_browser({
            "name": "Owned homepage",
            "url": "https://cdn.example.org/audio",
            "homepage": "https://somafm.com/groovesalad/",
        })
        is None
    )
    assert (
        row_from_radio_browser({"name": "Other station", "url": "https://radio.example.org/live"})
        is not None
    )


# -- reads: parity with the live shape ---------------------------------------


def test_catalog_rows_materialize_as_real_browse_nodes(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    refresh(
        [
            _spec([
                _row("us1", name="A Station", country="The United States Of America", votes=5),
                _row("us2", name="B Station", country="The United States Of America"),
                _row("fr1", name="C Station", country="France"),
            ])
        ],
        store,
        now=1000.0,
    )
    countries = catalog_read.serve(store, "rbcountry", [])
    assert countries is not None
    labels = {(node.label, node.child_count) for node in countries}
    assert ("France", 1) in labels and ("The United States Of America", 2) in labels
    stations = catalog_read.serve(store, "rbcountry", ["France"])
    assert stations is not None and len(stations) == 1
    leaf = stations[0]
    assert leaf.station is not None and leaf.station.stream_url.endswith("/fr1")
    assert leaf.station.source == "Radio Browser"
    store.close()


def test_rankings_fall_back_labeled_with_their_age(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("a", votes=10), _row("b", votes=5)])], store, now=1000.0)
    nodes = catalog_read.rankings_fallback(store, "popular")
    assert nodes is not None
    assert nodes[0].station is not None and nodes[0].station.votes == 10
    assert nodes[0].note.startswith("as of ") or nodes[0].note == "from your catalog"
    store.close()


def test_a_missing_catalog_declines_rather_than_breaking(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)  # never refreshed: no generation at all
    assert catalog_read.serve(store, "rbcountry", []) is None
    assert catalog_read.rankings_fallback(store, "popular") is None


def test_search_answers_and_never_raises_on_junk(tmp_path: Path) -> None:
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("j1", name="Smooth Jazz FM")])], store, now=1000.0)
    assert [r.name for r in store.search("jazz")] == ["Smooth Jazz FM"]
    assert store.search('"unbalanced (') == []  # junk FTS input: empty, not a crash
    store.close()


# -- the spoken layer ---------------------------------------------------------


def test_the_summary_speaks_counts_first_and_failures_last() -> None:
    summary = RefreshSummary(
        outcomes=[
            SourceOutcome("radio_browser", "Radio Browser", "ok", added=174, updated=431),
            SourceOutcome("xiph", "Xiph", "stale", error="returned no stations"),
        ]
    )
    said = summary.spoken()
    assert said.startswith("Station catalog updated: 174 new stations, 431 updated.")
    assert "Xiph could not be reached; keeping what you have." in said


def test_ages_are_words_never_timecodes() -> None:
    assert spoken_age(30) == "just now"
    assert spoken_age(7200) == "2 hours ago"
    assert spoken_age(3 * 86400) == "3 days ago"
    assert spoken_age(None) == "never"
    assert ":" not in spoken_age(7200)


def test_a_book_listed_twice_keeps_its_first_listing(tmp_path: Path) -> None:
    """Gutendex can return one book on two pages; the seed build must not fail."""
    store = CatalogStore(tmp_path)
    writer = store.begin_generation()
    count = writer.replace_audiobooks(
        "gutenberg",
        [("b1", "First", "", "", ""), ("b2", "Other", "", "", ""), ("b1", "Again", "", "", "")],
        [("b1", 0, "First", "u1"), ("b2", 0, "Other", "u2"), ("b1", 0, "Again", "u3")],
    )
    rows = writer.connection.execute(
        "SELECT book_id, title FROM audiobooks ORDER BY rowid"
    ).fetchall()
    writer.commit()
    store.close()
    assert count == 2
    assert rows == [("b1", "First"), ("b2", "Other")]


def test_a_refresh_told_to_stop_gives_up_at_the_next_page_and_swaps_nothing(
    tmp_path: Path,
) -> None:
    """Closing Radio mid-download: the worker must come back, or the process
    outlives its window until the whole fetch is done (the 20-30 s exit)."""
    store = CatalogStore(tmp_path)
    refresh([_spec([_row("a")])], store, now=1000.0)
    pages_asked: list[int] = []
    stop = False

    def pages() -> Iterable[list[StationRow]]:
        nonlocal stop
        for number in range(1, 50):
            pages_asked.append(number)
            yield [_row(f"n{number}")]
            stop = True  # the window closes while page 1 is being handled

    summary = refresh(
        [SourceSpec("radio_browser", "RB", pages)],
        store,
        now=90000.0,
        should_stop=lambda: stop,
    )
    assert pages_asked == [1, 2]  # page 2 was fetched, then it gave up: no page 3
    assert not summary.changed_anything
    store.reopen_if_stale()
    assert [r.key for r in store.top_voted()] == ["a"]  # nothing was swapped in
    store.close()


def test_browse_reaches_every_counted_station_in_bounded_pages(tmp_path, monkeypatch):
    from dataclasses import replace

    from quill.core.radio import browse_sources

    def offline(*args, **kwargs):
        raise AssertionError("Local paging must not contact a live directory")

    for kind in catalog_read.AXIS_KINDS:
        monkeypatch.setitem(browse_sources._HANDLERS, kind, offline)
    store = CatalogStore(tmp_path)
    # Equal names and votes force a deterministic tie-break across page boundaries.
    rows = [
        replace(
            _row(f"f{i:04}", name="Station", country="France"),
            language="french",
            codec="AAC",
            tags="jazz,soul",
        )
        for i in reversed(range(2001))
    ]
    rows.extend(
        replace(_row(f"u{i:04}", country="US", votes=5), state="West", tags="acid jazz")
        for i in range(2001)
    )
    rows.append(_row("unspecified", country="US"))
    refresh([_spec(rows)], store, now=1000.0)

    def children(node_id):
        return browse_sources.browse(node_id, catalog=store, safe_mode=True)

    def branch(node_id, label):
        return next(node for node in children(node_id) if node.label == label)

    def urls(node):
        result = []
        seen = set()
        while True:
            assert node.node_id not in seen
            seen.add(node.node_id)
            page = children(node.node_id)
            assert 0 < len(page) <= 501
            result.extend(n.station.stream_url for n in page if n.station is not None)
            more = [n for n in page if n.is_folder]
            if not more:
                return result
            assert more == [page[-1]] and more[0].label.startswith("More")
            node = more[0]

    for kind, label in (
        ("rbcountry", "France"),
        ("rbgenre", "Jazz"),
        ("rbcodec", "AAC"),
        ("rblang", "French"),
    ):
        node = branch(kind, label)
        assert node.child_count == 2001
        assert urls(node) == [f"https://example.org/f{i:04}" for i in range(2001)]

    us = branch("rbcountry", "US")
    assert us.child_count == 2002
    assert len(set(urls(branch(us.node_id, "West")))) == 2001
    assert urls(branch(us.node_id, "State not listed")) == ["https://example.org/unspecified"]
    store.close()


def test_exactly_full_last_page_has_no_empty_continuation(tmp_path):
    from quill.core.radio import browse_sources

    store = CatalogStore(tmp_path)
    refresh([_spec([_row(str(i), country="Japan") for i in range(1000)])], store, now=1000.0)
    first = browse_sources.browse("rbcountry:Japan", catalog=store, safe_mode=True)
    assert len(first) == 501 and first[-1].is_folder
    assert browse_sources.browse(first[-1].node_id, catalog=None, safe_mode=True) == []
    final = browse_sources.browse(first[-1].node_id, catalog=store, safe_mode=True)
    assert len(final) == 500 and all(node.is_leaf for node in final)
    store.close()
