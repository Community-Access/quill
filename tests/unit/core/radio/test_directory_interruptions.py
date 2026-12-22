"""Exercise Radio directory entry points without opening a network connection."""

import http.client
import threading
import urllib.error
import urllib.request
from unittest.mock import DEFAULT, MagicMock

import pytest

from quill.core.radio import (
    directory_cache,
    laut_fm,
    live365,
    locus_sonus,
    m3u_catalog,
    one_eighty_one,
    radio_paradise,
    shoutcast,
    triton,
    tunein,
    xiph,
)


@pytest.fixture
def response(monkeypatch):
    reply = MagicMock()
    opened = MagicMock()
    opened.return_value.__enter__.return_value = reply
    # urllib.request.urlopen is patched module-wide, so a background thread a
    # neighbouring test left running in this worker can open it too and read
    # the same mock: main CI once counted two reads for Radio Paradise's one.
    # Only the test's own thread gets the fixture reply; any other is offline.
    test_thread = threading.get_ident()

    def _only_this_thread(*_args, **_kwargs):
        if threading.get_ident() != test_thread:
            raise urllib.error.URLError("offline in this test")
        return DEFAULT

    opened.side_effect = _only_this_thread
    monkeypatch.setattr(urllib.request, "urlopen", opened)
    monkeypatch.setattr(tunein, "no_downgrade_urlopen", opened)
    # Run a fresh lookup with no on-disk cache or retry, exposing the
    # provider error that the real cache uses for its offline recovery.
    monkeypatch.setattr(directory_cache, "resolve", lambda key, fetch, **kw: (fetch(), None))
    return reply


LOOKUPS = [
    (tunein, tunein.TuneInError, lambda: tunein.search("jazz")),
    (triton, triton.TritonResolverError, lambda: triton.resolve_station_streams("TEST")),
    (m3u_catalog, m3u_catalog.M3uCatalogError, lambda: m3u_catalog.fetch_genre_stations("jazz")),
    (shoutcast, shoutcast.ShoutcastError, lambda: shoutcast.fetch_genre_stations("Jazz")),
    (xiph, xiph.XiphError, lambda: xiph.fetch_genre_stations("Jazz")),
    (laut_fm, laut_fm.LautFmError, lambda: laut_fm.search_stations("jazz")),
    (one_eighty_one, one_eighty_one.OneEightyOneError, one_eighty_one.fetch_genres),
    (radio_paradise, radio_paradise.RadioParadiseError, radio_paradise.fetch_stations),
    (live365, live365.Live365Error, live365.fetch_stations),
    (locus_sonus, locus_sonus.LocusSonusError, locus_sonus.fetch_stations),
]


@pytest.mark.parametrize("provider,error,lookup", LOOKUPS)
@pytest.mark.parametrize(
    "failure",
    [http.client.IncompleteRead(b"partial"), http.client.BadStatusLine("private fixture")],
)
def test_incomplete_directory_uses_existing_error_type(response, provider, error, lookup, failure):
    response.read.side_effect = failure
    with pytest.raises(error) as caught:
        lookup()
    assert "private fixture" not in str(caught.value)
    assert response.read.call_count == 1


@pytest.mark.parametrize("provider,error,lookup", LOOKUPS[:3])
def test_incomplete_prefix_is_never_returned_as_a_directory(
    monkeypatch, response, provider, error, lookup
):
    monkeypatch.setattr(provider, "_MAX_BYTES", 8)
    response.read.side_effect = lambda size: b"123456789"[:size]
    with pytest.raises(error):
        lookup()
    response.read.assert_called_once_with(9)


def test_offline_m3u_fallback_still_works(response):
    response.read.side_effect = http.client.IncompleteRead(b"")
    assert m3u_catalog.fetch_genres() == list(m3u_catalog._FALLBACK_GENRES)


def test_station_search_does_not_abort_on_a_failed_source(response):
    from quill.core.radio.directory_search import tunein_search_stations

    response.read.side_effect = http.client.IncompleteRead(b"partial")
    assert tunein_search_stations("jazz") == []
    response.read.assert_called_once()
