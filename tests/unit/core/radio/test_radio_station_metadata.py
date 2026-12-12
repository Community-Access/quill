"""Radio import, directory and notification commands with synthetic metadata."""

from types import SimpleNamespace

from quill.core import notification_targets
from quill.core.notifications import add_notice
from quill.core.radio import playlist_formats, playlist_import, radio_browser
from quill.core.radio.natural_order import sorted_by_name


def test_import_preserves_first_station_and_identifies_manifest(tmp_path):
    source = tmp_path / "Music.m3u8"
    source.write_text("https://a.example/one\nhttps://b.example/two", encoding="utf-8-sig")
    assert [s.name for s in playlist_import.read_playlist_file(source)] == [
        "a.example",
        "b.example",
    ]
    text = "\ufeff#EXT-X-TARGETDURATION:10\nhttps://a.example/part"
    assert playlist_formats.classify_m3u(text) == "hls"
    assert playlist_formats.sniff(text) == "m3u8-hls"
    assert playlist_import.parse_playlist_file(text) == []


def test_import_keeps_each_winamp_title_with_its_own_station(tmp_path):
    source = tmp_path / "Music.b4s"
    source.write_text(
        '<WinampXML><playlist><entry Playstring="https://a.example/one"/>'
        '<entry Playstring="https://b.example/two"><Name>Arts &amp; News</Name></entry>'
        "</playlist></WinampXML>",
        encoding="utf-8",
    )
    assert [s.name for s in playlist_import.read_playlist_file(source)] == [
        "a.example",
        "Arts & News",
    ]


def test_optional_counts_do_not_drop_an_entire_directory_page():
    entries = [
        {"name": "One", "url": "https://a.example/one", "bitrate": float("inf"), "votes": "NaN"},
        {"name": "Two", "url": "https://b.example/two", "bitrate": "96", "votes": "2"},
    ]
    stations = radio_browser.stations_from_json(entries)
    assert [(s.name, s.bitrate_kbps, s.votes) for s in stations] == [("One", 0, 0), ("Two", 96, 2)]


def test_station_order_and_pls_numbers_agree_with_leading_zeroes():
    assert sorted_by_name(["FM 10", "FM ００２", "FM 1"]) == ["FM 1", "FM ００２", "FM 10"]
    text = "[playlist]\nFile10=https://a.example/ten\nFile002=https://a.example/two\nTitle2=Two"
    assert [s.name for s in playlist_import.parse_playlist_file(text)] == ["Two", "a.example"]


def test_whats_new_announces_a_show_title_starting_with_a_symbol_once(tmp_path):
    from quill.ui.radio.whats_new_wiring import announce_whats_new

    path = tmp_path / "notifications.json"
    add_notice(
        app="Quill Radio",
        title="² Radio",
        body="Science",
        target=notification_targets.for_show("show"),
        path=path,
    )
    said = []
    host = SimpleNamespace(_announce=said.append)
    announce_whats_new(host, path=path)
    announce_whats_new(host, path=path)
    assert "1 new episode" in said[0] and "Science" in said[0]
    assert "Science" not in said[1]
