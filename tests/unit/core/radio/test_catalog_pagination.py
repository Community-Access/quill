"""Preserve full station lists across short, repeating and interrupted pages."""

import pytest

from quill.core.radio import radio_browser
from quill.core.radio.catalog import sources
from quill.core.radio.catalog.refresh import refresh
from quill.core.radio.catalog.store import CatalogStore


def _station(number, name=None):
    return {
        "stationuuid": str(number),
        "url": f"https://example.org/{number}",
        "name": name or f"Station {number}",
    }


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    monkeypatch.setattr(sources, "PAGE_GAP_SECONDS", 0)
    store = CatalogStore(tmp_path)
    try:
        yield store
    finally:
        store.close()


def _update(store, monkeypatch, fetch):
    spec = next(s for s in sources.station_specs() if s.id == "radio_browser")
    monkeypatch.setattr(radio_browser, "fetch_station_page", fetch)
    outcome = refresh([spec], store).outcomes[0]
    store.reopen_if_stale()
    return outcome


def test_short_pages_are_not_the_end_of_a_station_dump(catalog, monkeypatch):
    stations = [_station(i) for i in range(2103)]
    _update(catalog, monkeypatch, lambda offset, limit: stations[offset : offset + limit])
    offsets = []

    def capped(offset, limit):
        offsets.append(offset)
        return stations[offset : offset + min(limit, 1000)]

    result = _update(catalog, monkeypatch, capped)
    assert offsets == [0, 1000, 2000, 2103]
    assert result.status == "unchanged"
    assert not result.vanished
    assert len(catalog.top_voted(limit=3000)) == 2103


@pytest.mark.parametrize("failure", ["repetition", "interruption", "budget"])
def test_incomplete_source_cannot_replace_prior_rows_or_leave_partial_edits(
    catalog, monkeypatch, failure
):
    records = [_station(i) for i in range(31)]
    _update(catalog, monkeypatch, lambda offset, limit: records[offset : offset + limit])
    monkeypatch.setattr(sources, "PAGE_SIZE", 2)
    monkeypatch.setattr(sources, "MAX_DUMP_PAGES", 3)
    calls = []

    def incomplete(offset, limit):
        calls.append(offset)
        if len(calls) > 5:
            raise AssertionError("the reader did not stop")
        if offset and failure == "interruption":
            raise TimeoutError("interrupted")
        first = offset if failure == "budget" else 0
        return [_station(first, "Partial rename"), _station(first + 100)]

    outcome = _update(catalog, monkeypatch, incomplete)
    assert len(calls) <= 4
    assert outcome.status == "stale"
    assert {row.name for row in catalog.top_voted(limit=100)} == {r["name"] for r in records}
    assert catalog.source_health()[0].station_count == len(records)

    monkeypatch.setattr(sources, "MAX_DUMP_PAGES", 100)
    recovered = records[1:]
    result = _update(catalog, monkeypatch, lambda offset, limit: recovered[offset : offset + 2])
    assert result.vanished == 1
    assert len(catalog.top_voted(limit=100)) == len(recovered)


def test_a_failed_page_rolls_back_only_its_source(catalog, monkeypatch):
    original = [_station(1)]
    _update(catalog, monkeypatch, lambda offset, limit: original[offset : offset + limit])
    unrelated = sources.row_from_radio_browser(_station(9, "Second directory"))
    assert unrelated is not None
    other = sources.SourceSpec("fixture", "Fixture", lambda: iter([[unrelated]]))
    primary = next(s for s in sources.station_specs() if s.id == "radio_browser")

    def interrupted(offset, limit):
        if offset:
            raise TimeoutError("offline")
        return [_station(1, "Temporary name")]

    monkeypatch.setattr(radio_browser, "fetch_station_page", interrupted)
    result = refresh([other, primary], catalog)
    catalog.reopen_if_stale()
    assert [o.status for o in result.outcomes] == ["ok", "stale"]
    assert {row.name for row in catalog.top_voted()} == {"Station 1", "Second directory"}
