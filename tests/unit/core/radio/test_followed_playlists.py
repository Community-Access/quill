"""Followed station collections use public addresses and keep the last good list."""

from pathlib import Path

import pytest

from quill.core.net_public import HttpReply
from quill.core.radio import followed_playlists as lists
from quill.core.radio.favorites import RadioFavoritesStore
from quill.core.radio.models import RadioStation

URL = "https://stations.example.org/list.m3u"
A = "https://one.example.org/live.m3u8"
B = "https://two.example.org/live.mp3"


def _body(*urls: str) -> bytes:
    return (
        "#EXTM3U\n"
        + "\n".join(f"#EXTINF:-1,Station {index}\n{url}" for index, url in enumerate(urls))
    ).encode()


def test_saved_as_one_place_and_roundtrips() -> None:
    store = RadioFavoritesStore()
    favorite = lists.favorite(URL, "Reading services")
    assert store.add(favorite)
    assert not favorite.stream_url
    assert lists.source_url(RadioStation.from_dict(favorite.to_dict())) == URL
    assert not store.add(lists.favorite(URL, "Different label"))


@pytest.mark.parametrize(
    "url",
    [
        "file:///tmp/a",
        "https://127.0.0.1/live",
        "http://user:pass@stations.example.org/a",
        "https://stations.example.org/a?token=secret",
        "https://stations.example.org/a#fragment",
    ],
)
def test_nonportable_addresses_are_excluded(url: str) -> None:
    assert lists.public_station_address(url) == ""
    with pytest.raises(lists.FollowError):
        lists.favorite(url, "Wrong")


def test_hls_never_becomes_a_station_collection() -> None:
    with pytest.raises(lists.FollowError, match="HLS"):
        lists.parse_stations(
            "#EXTM3U\n#EXT-X-TARGETDURATION:8\nhttps://one.example.org/segment.ts", URL
        )


def test_refresh_and_offline_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(lists, "robots_allow", lambda url: True)
    monkeypatch.setattr(
        lists.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, _body(A), URL)
    )
    first = lists.refresh(tmp_path, URL)
    assert [s.stream_url for s in first.stations] == [A]
    assert "1 added" in first.status
    monkeypatch.setattr(
        lists.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, _body(B), URL)
    )
    second = lists.refresh(tmp_path, URL)
    assert "1 added, 1 removed" in second.status
    monkeypatch.setattr(
        lists.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, b"#EXTM3U", URL)
    )
    offline = lists.refresh(tmp_path, URL)
    assert [s.stream_url for s in offline.stations] == [B]
    assert offline.timestamp == second.timestamp
    assert "last good" in offline.status
    monkeypatch.setattr(lists.net_public, "fetch", lambda *a, **k: pytest.fail("Safe mode fetched"))
    assert lists.refresh(tmp_path, URL, safe_mode=True).stations == second.stations


def test_robots_policy_precedes_fetch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(lists, "robots_allow", lambda url: False)
    monkeypatch.setattr(lists.net_public, "fetch", lambda *a, **k: pytest.fail("Disallowed fetch"))
    with pytest.raises(lists.FollowError, match="publisher"):
        lists.refresh(tmp_path, URL)


def test_public_export_preserves_manifest_but_omits_private_or_expiring_links():
    from quill.core.radio.favorites import FavoriteStation
    from quill.core.radio.playlist_export import export_xspf, portable_favorites

    good = FavoriteStation(
        RadioStation(name="HLS", stream_url=A, homepage="https://site.example.org/?token=secret")
    )
    bad = FavoriteStation(RadioStation(name="Expiring", stream_url=B + "?token=abc"))
    private = FavoriteStation(RadioStation(name="Private", stream_url="http://127.0.0.1/stream"))
    rows = portable_favorites([good, bad, private])
    assert len(rows) == 1
    text = export_xspf(rows)
    assert A in text and "token=" not in text and "127.0.0.1" not in text


def test_playlist_source_provenance_roundtrip():
    row = lists.parse_stations(_body(A).decode(), URL)[0]
    assert row.playlist_source_url == URL
    persisted = RadioStation.from_dict(row.to_dict())
    assert persisted is not None and persisted.playlist_source_url == URL
    assert "Found on playlist:" in persisted.details_text


def test_reviewed_repair_preserves_key_name_pin_and_order():
    from quill.core.radio.portable_repair import apply_repair

    store = RadioFavoritesStore()
    store.add(RadioStation(name="A", stream_url=A))
    store.add(RadioStation(name="Other", stream_url="https://example.org/live"))
    store.rename(A, "My station")
    store.presentation = store.presentation.toggle_pin(A)
    assert apply_repair(store, A, A, B)
    assert store.find(A) is store.favorites[0]
    assert store.favorites[0].station.stream_url == B
    assert store.favorites[0].display_label == "My station"
    assert A in store.presentation.rows.pinned
    assert not apply_repair(store, A, A, "https://different.example.org/live")


def test_repair_refuses_duplicate_and_expiring_address():
    from quill.core.radio.portable_repair import apply_repair

    store = RadioFavoritesStore()
    store.add(RadioStation(name="One", stream_url=A))
    store.add(RadioStation(name="Two", stream_url=B))
    assert not apply_repair(store, A, A, B)
    assert not apply_repair(store, A, A, B + "?token=x")
    assert store.find(A).station.stream_url == A


def test_partial_reply_keeps_entire_previous_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(lists, "robots_allow", lambda url: True)
    monkeypatch.setattr(
        lists.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, _body(A, B), URL)
    )
    first = lists.refresh(tmp_path, URL)
    monkeypatch.setattr(
        lists.net_public,
        "fetch",
        lambda *a, **k: HttpReply(200, {}, _body(A, "http://127.0.0.1/a"), URL),
    )
    assert lists.refresh(tmp_path, URL).stations == first.stations


def test_concurrent_refresh_defers_to_current_cache(tmp_path, monkeypatch):
    from threading import Event, Thread

    monkeypatch.setattr(lists, "robots_allow", lambda url: True)
    monkeypatch.setattr(
        lists.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, _body(A), URL)
    )
    first = lists.refresh(tmp_path, URL)
    started, release = Event(), Event()

    def fetch(*_a, **_k):
        started.set()
        assert release.wait(3)
        return HttpReply(200, {}, _body(B), URL)

    monkeypatch.setattr(lists.net_public, "fetch", fetch)
    results = []
    thread = Thread(target=lambda: results.append(lists.refresh(tmp_path, URL)))
    thread.start()
    assert started.wait(2)
    try:
        assert lists.refresh(tmp_path, URL).stations == first.stations
    finally:
        release.set()
        thread.join(3)
    assert results[0].stations[0].stream_url == B


def test_public_policy_refuses_redirect_before_network(monkeypatch):
    from urllib.error import HTTPError

    from quill.core import net_public
    from quill.core.public_collection import require_portable_address

    seen = []

    def fake(url, *args):
        seen.append(url)
        raise HTTPError(
            url, 302, "redirect", {"Location": "https://example.org/redirect?secret=x"}, None
        )

    monkeypatch.setattr(net_public, "_fetch_once", fake)
    with pytest.raises(net_public.RefusedAddress):
        net_public.fetch(URL, max_bytes=10, timeout=1, url_policy=require_portable_address)
    assert seen == [URL]
