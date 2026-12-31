"""Cast's public collection is independent of the podcast subscription library."""

from pathlib import Path

import pytest

from quill.core.net_public import HttpReply
from quill.core.podcasts import followed_collections as collections
from quill.core.podcasts.opml import parse_opml

URL = "https://directory.example.org/collection.opml"
A = "https://one.example.org/feed.xml"
B = "https://two.example.org/feed.xml"


def _opml(*urls: str) -> bytes:
    shows = "".join(
        f'<outline type="rss" text="Show {i}" xmlUrl="{url}"/>' for i, url in enumerate(urls)
    )
    return (
        f'<opml version="2.0"><body><outline text="News">{shows}</outline></body></opml>'.encode()
    )


def test_registry_deduplicates_and_removal_only_affects_collection(tmp_path: Path):
    row = collections.Collection("News", URL)
    assert collections.change(tmp_path, row)
    assert not collections.change(tmp_path, row)
    assert collections.load(tmp_path) == (row,)
    assert collections.change(tmp_path, row, remove=True)
    assert collections.load(tmp_path) == ()


def test_corrupt_registry_is_not_overwritten(tmp_path: Path):
    path = tmp_path / collections.REGISTRY
    path.write_text("broken")
    with pytest.raises(collections.CollectionError):
        collections.change(tmp_path, collections.Collection("News", URL))
    assert path.read_text() == "broken"


def test_refresh_counts_and_failed_refresh_uses_last_good(tmp_path, monkeypatch):
    monkeypatch.setattr(collections, "robots_allow", lambda url: True)
    monkeypatch.setattr(
        collections.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, _opml(A), URL)
    )
    first = collections.refresh(tmp_path, URL)
    assert [row.url for row in first.feeds] == [A]
    monkeypatch.setattr(
        collections.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, _opml(B), URL)
    )
    second = collections.refresh(tmp_path, URL)
    assert "1 added, 1 removed" in second.status
    monkeypatch.setattr(
        collections.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, _opml(), URL)
    )
    failure = collections.refresh(tmp_path, URL)
    assert failure.feeds == second.feeds
    assert failure.timestamp == second.timestamp
    monkeypatch.setattr(collections.net_public, "fetch", lambda *a, **k: pytest.fail("network"))
    assert collections.refresh(tmp_path, URL, safe_mode=True).feeds == second.feeds


def test_public_feeds_only_and_opml_snapshot_preserves_folders():
    rows = collections.parse_collection(_opml(A, B, "http://127.0.0.1/feed", A + "?token=abc"))
    assert [row.url for row in rows] == [A, B]
    snapshot = collections.Snapshot(rows, "", "")
    exported = parse_opml(collections.export_snapshot(snapshot, "News"))
    assert [row.feed_url for row in exported] == [A, B]
    assert all(row.folder_path == ["News"] for row in exported)


def test_robots_refusal_before_fetch(tmp_path, monkeypatch):
    monkeypatch.setattr(collections, "robots_allow", lambda url: False)
    monkeypatch.setattr(collections.net_public, "fetch", lambda *a, **k: pytest.fail("network"))
    with pytest.raises(collections.CollectionError, match="publisher"):
        collections.refresh(tmp_path, URL)


def test_partial_reply_preserves_last_good_collection(tmp_path, monkeypatch):
    monkeypatch.setattr(collections, "robots_allow", lambda url: True)
    monkeypatch.setattr(
        collections.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, _opml(A, B), URL)
    )
    first = collections.refresh(tmp_path, URL)
    monkeypatch.setattr(
        collections.net_public,
        "fetch",
        lambda *a, **k: HttpReply(200, {}, _opml(A, B + "?token=x"), URL),
    )
    assert collections.refresh(tmp_path, URL).feeds == first.feeds


def test_registry_does_not_lose_concurrent_changes(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    rows = [
        collections.Collection("News", URL),
        collections.Collection("Music", "https://music.example.org/music.opml"),
    ]
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(lambda row: collections.change(tmp_path, row), rows)) == [True, True]
    assert set(collections.load(tmp_path)) == set(rows)


def test_registry_waits_for_slow_atomic_writer(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    first_saving = Event()
    release_first = Event()
    second_started = Event()
    save = collections._save_registry
    first = collections.Collection("News", URL)
    second = collections.Collection("Music", "https://music.example.org/music.opml")

    def slow_save(base, rows):
        if rows == [first]:
            first_saving.set()
            assert release_first.wait(5), "test did not release the first writer"
        save(base, rows)

    def change_second():
        second_started.set()
        return collections.change(tmp_path, second)

    monkeypatch.setattr(collections, "_save_registry", slow_save)
    with ThreadPoolExecutor(max_workers=2) as pool:
        one = pool.submit(collections.change, tmp_path, first)
        try:
            assert first_saving.wait(5)
            two = pool.submit(change_second)
            assert second_started.wait(5)
            # Simulate a slow Windows atomic save (its replacement retries alone
            # permit up to 200ms). The old 200ms total lock budget loses this edit.
            with pytest.raises(TimeoutError):
                two.result(timeout=0.35)
            assert not two.done(), "the second writer timed out instead of waiting"
        finally:
            release_first.set()
        assert one.result(timeout=5)
        assert two.result(timeout=5)
    assert set(collections.load(tmp_path)) == {first, second}


def test_short_interactive_lock_timeout_is_fail_closed_and_retryable(tmp_path):
    from quill.core.file_lock import serialized_write

    first = collections.Collection("News", URL)
    second = collections.Collection("Music", "https://music.example.org/music.opml")
    assert collections.change(tmp_path, first)
    path = tmp_path / collections.REGISTRY
    before = path.read_bytes()
    with serialized_write(path):
        with pytest.raises(TimeoutError):
            collections.change(tmp_path, second, lock_timeout_s=0.02)
        with pytest.raises(TimeoutError):
            collections.rename(tmp_path, first, "Renamed", lock_timeout_s=0.02)
        with pytest.raises(TimeoutError):
            collections.change(tmp_path, first, remove=True, lock_timeout_s=0.02)
        assert path.read_bytes() == before

    assert collections.change(tmp_path, second, lock_timeout_s=0.2)
    assert collections.rename(tmp_path, first, "Renamed", lock_timeout_s=0.2)
    assert set(row.url for row in collections.load(tmp_path)) == {first.url, second.url}
    updated = next(row for row in collections.load(tmp_path) if row.url == first.url)
    assert updated.custom_name == "Renamed"
    assert collections.change(tmp_path, updated, remove=True, lock_timeout_s=0.2)
    assert collections.load(tmp_path) == (second,)


def test_publisher_metadata_retains_alias_and_never_owner_email(tmp_path, monkeypatch):
    body = (
        b'<opml version="2.0"><head><ownerName>Community Radio Co</ownerName>'
        b"<ownerEmail>private@example.org</ownerEmail><title>Daily Shows</title></head>"
        b'<body><outline text="News" xmlUrl="https://one.example.org/feed.xml"/></body></opml>'
    )
    monkeypatch.setattr(collections, "robots_allow", lambda url: True)
    monkeypatch.setattr(
        collections.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, body, URL)
    )
    first = collections.refresh(tmp_path, URL)
    assert first.publisher == "Community Radio Co"
    assert first.title == "Daily Shows"
    row = collections.Collection(
        first.title,
        URL,
        publisher=first.publisher,
        title=first.title,
        folder="My folder",
        pinned=True,
        pin_order=1,
    )
    assert collections.change(tmp_path, row)
    assert collections.rename(tmp_path, row, "My news")
    body = body.replace(b"Daily Shows", b"Evening Shows")
    collections.refresh(tmp_path, URL)
    updated = collections.load(tmp_path)[0]
    assert updated.custom_name == "My news"
    assert updated.title == "Evening Shows"
    assert updated.folder == "My folder"
    assert updated.pinned and updated.pin_order == 1
    assert "private@example.org" not in (tmp_path / collections.REGISTRY).read_text()
    assert "private@example.org" not in collections.export_snapshot(first, "Daily")


def test_missing_publisher_uses_title_or_explicit_source_label():
    assert collections.parse_metadata(
        b"<opml><head><ownerName>name@example.org</ownerName><title>Shows</title></head></opml>"
    ) == ("", "Shows")
    row = collections.Collection("", URL)
    assert row.publisher_label == "Source: directory.example.org"
    assert row.display_label == row.publisher_label


def test_registry_does_not_overwrite_unknown_future_fields(tmp_path):
    import json

    path = tmp_path / collections.REGISTRY
    raw = {"version": 1, "collections": [{"name": "News", "url": URL, "future": 1}]}
    path.write_text(json.dumps(raw))
    with pytest.raises(collections.CollectionError):
        collections.change(tmp_path, collections.Collection("Another", URL))
    assert json.loads(path.read_text()) == raw
