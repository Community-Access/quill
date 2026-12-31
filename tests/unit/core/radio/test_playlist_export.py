"""Tests for exporting radio favorites to an M3U playlist (#1249)."""

from quill.core.radio.favorites import FavoriteStation, place_station
from quill.core.radio.models import RadioStation
from quill.core.radio.playlist_export import (
    export_m3u,
    export_xspf,
    selected_victor_favorites,
    victor_export_rows,
)
from quill.core.radio.playlist_formats import parse_xspf
from quill.core.radio.playlist_import import parse_m3u


def _fav(name: str, url: str, *, custom_name: str = "") -> FavoriteStation:
    return FavoriteStation(station=RadioStation(name=name, stream_url=url), custom_name=custom_name)


def test_export_m3u_emits_extinf_and_url_per_station() -> None:
    text = export_m3u([_fav("Jazz FM", "https://example.com/jazz")])
    assert text == "#EXTM3U\n#EXTINF:-1,Jazz FM\nhttps://example.com/jazz\n"


def test_export_m3u_honors_custom_name() -> None:
    text = export_m3u([_fav("noisy-directory-name", "https://x/1", custom_name="My Station")])
    assert "#EXTINF:-1,My Station" in text


def test_export_m3u_skips_stations_without_a_stream_url() -> None:
    favorites = [_fav("Good", "https://x/1"), _fav("Bad", "")]
    text = export_m3u(favorites)
    assert "Good" in text
    assert "Bad" not in text


def test_export_m3u_round_trips_through_parse_m3u() -> None:
    favorites = [_fav("One", "https://x/1"), _fav("Two", "https://x/2")]
    stations = parse_m3u(export_m3u(favorites))
    assert [(s.name, s.stream_url) for s in stations] == [
        ("One", "https://x/1"),
        ("Two", "https://x/2"),
    ]


def test_export_m3u_flattens_multiline_labels() -> None:
    text = export_m3u([_fav("Line one\nline two", "https://x/1")])
    # The EXTINF line must stay single-line so the playlist parses correctly.
    assert "#EXTINF:-1,Line one line two" in text


def test_victor_review_explains_exclusions_and_deduplicates_selected_rows() -> None:
    rows = victor_export_rows([
        _fav("First", "https://example.org/live"),
        _fav("Second", "https://example.org/live"),
        _fav("Directory", "ootunes"),
        _fav("Local", "C:\\music.mp3"),
        FavoriteStation(station=place_station("genre", "Genre")),
        FavoriteStation(
            station=RadioStation(name="Episode", stream_url="https://e/x", is_recording=True)
        ),
    ])
    assert [row.available for row in rows] == [True, True, False, False, False, False]
    assert "duplicate" in rows[1].description
    assert "ooTunes" in rows[2].description
    assert "local" in rows[3].description
    assert "browse place" in rows[4].description
    assert "recording" in rows[5].description
    assert [fav.display_label for fav in selected_victor_favorites(rows, [1, 0, 2, 3])] == ["First"]
    assert [fav.display_label for fav in selected_victor_favorites(rows, [1])] == ["Second"]


def test_victor_xspf_round_trip_preserves_selected_order_and_unicode() -> None:
    favorites = [_fav("Café & Jazz", "https://example.org/1?a=1&b=2"), _fav("二", "https://e/2")]
    text = export_xspf(favorites, title="Jeff & friends")
    assert "<title>Jeff &amp; friends</title>" in text
    assert [(s.name, s.stream_url) for s in parse_xspf(text)] == [
        (fav.display_label, fav.station.stream_url) for fav in favorites
    ]


def test_explicit_export_public_selector_is_preserved_without_relaxing_collection_policy():
    from quill.core.public_collection import portable_address
    from quill.core.radio.playlist_export import public_export_address

    address = "https://radio.example/City%20FM?style=a&station=b&mp=%2Fstream"
    assert public_export_address(address) == address
    assert not portable_address(address)
    for unsafe in (
        "https://radio.example/live?token=secret",
        "https://radio.example/live?%73ignature=secret",
        "https://radio.example/live?X-Amz-Signature=secret",
        "https://radio.example/live?station=one&session=secret",
        "https://radio.example/live?unknown=secret",
        "https://user:pass@radio.example/live",
        "http://127.0.0.1/" + "x" * 43 + "/stream",
        "https://radio.example/live?mp=http%3A%2F%2F127.0.0.1",
        "https://radio.example/live#private",
    ):
        assert not public_export_address(unsafe)


def test_generic_export_excludes_guarded_raw_rows_and_capabilities():
    from quill.core.radio.favorites import FavoriteStation
    from quill.core.radio.models import RadioStation
    from quill.core.radio.playlist_export import portable_favorites

    source = "https://source.example/list"
    raw = RadioStation("Raw", "https://radio.example/live", playlist_source_url=source)
    capability = RadioStation("Local", "http://127.0.0.1/" + "x" * 43 + "/stream")
    assert not portable_favorites([FavoriteStation(raw), FavoriteStation(capability)])
