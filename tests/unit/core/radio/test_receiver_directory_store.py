"""Discovery persists offline without carrying over permissions or session data."""

from dataclasses import replace
from datetime import UTC, datetime

from quill.core.radio.receiver_directory_store import (
    load_receiver_directory,
    retain_known_receivers,
    save_receiver_directory,
)
from quill.core.radio.receivers import ReceiverAccess, ReceiverCache, ReceiverType, RemoteReceiver


def _receiver(address, **overrides):
    row = RemoteReceiver(
        identity=address,
        name="Example receiver",
        location="Tucson",
        country="US",
        receiver_type=ReceiverType.FM_DX,
        address=address,
        website=address,
        source="Test directory",
    )
    return replace(row, **overrides)


def test_directory_round_trips_without_restoring_permission(tmp_path):
    fetched = datetime(2026, 12, 21, tzinfo=UTC)
    items = (
        _receiver("https://example.test", access=ReceiverAccess.ALLOWED),
        _receiver("https://denied.example.test", access=ReceiverAccess.DENIED),
    )
    save_receiver_directory(tmp_path, ReceiverCache(items, fetched))
    loaded = load_receiver_directory(tmp_path)
    assert loaded.fetched_at == fetched
    assert [item.address for item in loaded.receivers] == [item.address for item in items]
    assert [item.access for item in loaded.receivers] == [
        ReceiverAccess.UNKNOWN,
        ReceiverAccess.DENIED,
    ]


def test_directory_does_not_write_credential_bearing_urls(tmp_path):
    addresses = (
        "https://sam:secret@example.test",
        "https://example.test/secret",
        "https://example.test?token=secret",
        "https://example.test#secret",
    )
    keep = _receiver("https://safe.example.test", website="https://example.test/secret")
    cache = ReceiverCache(tuple(_receiver(address) for address in addresses) + (keep,))
    save_receiver_directory(tmp_path, cache)
    assert "secret" not in (tmp_path / "radio_receiver_directory.json").read_text()
    assert [item.address for item in load_receiver_directory(tmp_path).receivers] == [keep.address]


def test_bad_cache_is_ignored_and_empty_refresh_keeps_last_snapshot(tmp_path):
    (tmp_path / "radio_receiver_directory.json").write_text("{", encoding="utf-8")
    assert load_receiver_directory(tmp_path) == ReceiverCache()
    fetched = datetime(2026, 12, 21, tzinfo=UTC)
    listing = _receiver("https://example.test")
    current = ReceiverCache((listing,), fetched)
    failed = ReceiverCache(failed_sources=("FM-DX",))
    assert retain_known_receivers(current, failed) == replace(current, failed_sources=("FM-DX",))
    new_listing = replace(listing, name="Updated name")
    assert retain_known_receivers(current, ReceiverCache((new_listing,), fetched)).receivers == (
        new_listing,
    )
