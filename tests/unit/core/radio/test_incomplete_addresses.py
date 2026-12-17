"""A station with an incomplete address must not drop its neighbors (#3375, #3570)."""

from types import SimpleNamespace

import pytest

from quill.core.radio import address_kind, link_finder, website_overrides
from quill.core.radio.catalog import keys, sources
from quill.core.radio.enrichment.store import EnrichmentStore

_INCOMPLETE = [
    "https://station.example:port/live",
    "https://station.example:99999/live",
    "https://[station",
]


@pytest.mark.parametrize("address", _INCOMPLETE)
def test_catalog_and_details_keep_working_around_an_incomplete_address(
    address, tmp_path, monkeypatch
):
    first = "https://first.example/live"
    last = "https://last.example/live"
    items = [{"name": "Channel", "url": url} for url in [first, address, "", last]]
    monkeypatch.setattr(sources, "PAGE_GAP_SECONDS", 0)
    pages = list(sources._radio_browser_pages(lambda offset, limit: items if not offset else []))
    assert [row.key for row in pages[0]] == [first, address, last]
    assert keys.normalize_stream_url(f" {address} ") == address
    assert keys.canonical_key("station-id", address) == "station-id"
    assert (
        keys.normalize_stream_url("HTTPS://Test.example:443/live?sid=1")
        == "https://test.example/live"
    )

    station = SimpleNamespace(name="Channel", stream_url=address)
    correction = {website_overrides.station_key(station): "https://example.org/info"}
    assert website_overrides.website_for(station, correction) == "https://example.org/info"
    store = EnrichmentStore(tmp_path / "directory.db")
    try:
        assert store.find_for_station("", address, station.name) is None
    finally:
        store.close()


@pytest.mark.parametrize("address", _INCOMPLETE)
def test_invalid_page_is_never_classified_or_fetched(address, monkeypatch):
    for classify in (
        address_kind.is_web_page_address,
        address_kind.is_help_page_url,
        address_kind.is_portal_page_url,
        address_kind.is_player_page_url,
    ):
        assert not classify(address)
    assert not address_kind.same_page(address, address)
    assert not address_kind.same_page("https://first.example", address)
    assert not address_kind.is_listen_subdomain(address, "https://first.example")
    monkeypatch.setattr(link_finder, "_fetch_html", lambda _: pytest.fail("unexpected lookup"))
    with pytest.raises(link_finder.LinkFinderError):
        link_finder.scan_page_for_streams(address)


@pytest.mark.parametrize("address", _INCOMPLETE)
def test_find_streams_skips_only_the_incomplete_link(address, monkeypatch):
    page = "https://station.example/"
    html = f'<a href="first.mp3">One</a><a href="{address}">Live</a><a href="last.mp3">Two</a>'

    def fetch(url):
        assert url == page
        return html

    monkeypatch.setattr(link_finder, "_fetch_html", fetch)
    found = link_finder.scan_page_for_streams(page, check_live=False)
    assert [item.url for item in found.candidates] == [page + "first.mp3", page + "last.mp3"]
