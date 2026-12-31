"""Guarded playlist station sync never upgrades a place into playback permission."""

import json
from dataclasses import replace

import pytest

from quill.core.arrange import ListState
from quill.core.radio.favorites import (
    FavoriteStation,
    RadioFavoritesStore,
    load_favorites,
    save_favorites,
)
from quill.core.radio.guarded_favorites import addresses, from_row
from quill.core.radio.models import RadioStation
from quill.core.radio.playlist_export import EXPORT_FORMATS, portable_favorites, victor_export_rows
from quill.core.sync.radio_library_local import apply_local, finish, prepare
from quill.core.sync.radio_library_merge import FORMAT, Record, read_devices
from quill.core.sync.radio_library_records import LibraryRow, collect_favorites

SOURCE = "https://publisher.example.org/list.m3u"
SECOND = "https://other.example.org/another.m3u"
STREAM = "https://radio.example.org/live"
PRIVATE = "https://radio.example.org/live?token=hidden"
CATEGORY = "guarded_stations"


def _guard(source=SOURCE, address=STREAM):
    place = from_row(RadioStation("Station", address, playlist_source_url=source))
    assert place is not None
    return FavoriteStation(place, custom=True)


def test_provenance_is_distinct_and_cannot_be_downgraded():
    first, second = _guard(), _guard(SECOND)
    ordinary = FavoriteStation(RadioStation("Ordinary", STREAM))
    marked = FavoriteStation(
        RadioStation("Marked", "https://radio.example.org/another", source="Followed playlist")
    )
    records = collect_favorites(RadioFavoritesStore([first, second, ordinary, marked]))
    guarded = [row for row in records.values() if row.category == CATEGORY]
    assert len(guarded) == 2
    assert len({row.key for row in guarded}) == 2
    assert {row.source_url for row in guarded} == {SOURCE, SECOND}
    assert len(records) == 3
    row = guarded[0]
    assert LibraryRow.from_dict(row.to_dict()) == row
    raw = row.to_dict()
    raw["category"] = "stations"
    raw["portable_id"] = "a" * 64
    assert LibraryRow.from_dict(raw) is None
    raw = row.to_dict()
    raw["category"] = "playlists"
    assert LibraryRow.from_dict(raw) is None
    with pytest.raises(ValueError, match="address or identity"):
        Record.from_dict({
            "key": guarded[1].key,
            "revision": 1,
            "writer": "0123456789abcdef",
            "row": row.to_dict(),
        })


@pytest.mark.parametrize(
    "value",
    (
        PRIVATE,
        "https://user:pass@radio.example.org/live",
        "http://127.0.0.1/stream",
        "https://radio.example.org/private/live",
        "https://radio.example.org/%2fkey",
        "https://radio.example.org/live#fragment",
        "https://radio.example.org/live?",
    ),
)
def test_refuses_private_source_or_stream_on_wire(value):
    row = next(iter(collect_favorites(RadioFavoritesStore([_guard()])).values()))
    assert LibraryRow.from_dict({**row.to_dict(), "source_url": value}) is None
    assert LibraryRow.from_dict({**row.to_dict(), "address": value}) is None
    assert LibraryRow.from_dict({**row.to_dict(), "source_url": ""}) is None
    assert LibraryRow.from_dict({**row.to_dict(), "permission": True}) is None


def test_reviewed_two_device_sync_keeps_guarded_place_and_private_rows(tmp_path, monkeypatch):
    from quill.core import net_public

    monkeypatch.setattr(net_public, "fetch", lambda *a, **k: pytest.fail("Sync must not fetch"))
    one, two, shared = (tmp_path / part for part in ("one", "two", "shared"))
    for path in (one, two, shared):
        path.mkdir()
    favorite = _guard()
    favorite.custom_name = "Alias"
    favorite.folder = "News"
    first = RadioFavoritesStore([favorite])
    first.presentation = replace(
        first.presentation, rows=ListState((favorite.key,), (favorite.key,))
    )
    save_favorites(one, first)
    # Selecting ordinary station sync does not share guarded rows.
    review = prepare(one, shared, "stations")
    assert not review.plan.changes
    apply_local(one, review, live_favorites=first)
    finish(review)
    review = prepare(one, shared, CATEGORY)
    assert SOURCE in review.plan.changes[0] and STREAM in review.plan.changes[0]
    apply_local(one, review, live_favorites=first)
    finish(review)
    private = FavoriteStation(RadioStation("Private", PRIVATE))
    ordinary = FavoriteStation(RadioStation("Ordinary", STREAM))
    second = RadioFavoritesStore([private, ordinary])
    keys = (private.key, ordinary.key)
    second.presentation = replace(second.presentation, rows=ListState(keys, keys))
    save_favorites(two, second)
    review = prepare(two, shared, CATEGORY)
    assert len(load_favorites(two).favorites) == 2
    updated = apply_local(two, review, live_favorites=second)
    assert updated is not None
    finish(review)
    restored = load_favorites(two)
    assert restored.presentation.rows.order == (*keys, favorite.key)
    assert restored.presentation.rows.pinned == (*keys, favorite.key)
    item = restored.find(favorite.key)
    assert item is not None
    assert item.station.stream_url == "" and addresses(item.station) == (SOURCE, STREAM)
    assert item.custom_name == "Alias" and item.folder == "News"
    assert not portable_favorites([item])
    assert not victor_export_rows([item])[0].available
    for _, _, export in EXPORT_FORMATS:
        assert STREAM not in export([item]) and SOURCE not in export([item])
    content = "\n".join(p.read_text() for p in (shared / "QUILL Radio Library").glob("*.json"))
    assert PRIVATE not in content and "token=hidden" not in content
    # A local alias/pin edit on the second device is proposed explicitly when
    # the first also changed the same identity. Nothing applies without review.
    first = load_favorites(one)
    first.favorites[0].custom_name = "First alias"
    save_favorites(one, first)
    review = prepare(one, shared, CATEGORY)
    apply_local(one, review, live_favorites=first)
    finish(review)
    item.custom_name = "Second alias"
    save_favorites(two, restored)
    review = prepare(two, shared, CATEGORY)
    assert review.plan.conflicts and review.plan.changes
    updated = apply_local(two, review, live_favorites=restored)
    assert updated is not None
    finish(review)
    restored = load_favorites(two)
    assert restored.find(favorite.key).custom_name == "Second alias"
    # Removing a guarded place on one device never deletes an ordinary station
    # with the same address, nor the private pin.
    first = load_favorites(one)
    assert first.remove(favorite.key)
    save_favorites(one, first)
    review = prepare(one, shared, CATEGORY)
    assert review.plan.changes
    apply_local(one, review, live_favorites=first)
    finish(review)
    review = prepare(two, shared, CATEGORY)
    updated = apply_local(two, review, live_favorites=restored)
    assert updated is not None
    finish(review)
    assert [item.key for item in load_favorites(two).favorites] == list(keys)


def test_unreleased_previous_format_is_refused_without_mutation(tmp_path):
    directory = tmp_path / "QUILL Radio Library"
    directory.mkdir()
    path = directory / "0123456789abcdef.json"
    path.write_text(
        json.dumps({
            "format": "quill-radio-library/2",
            "device": path.stem,
            "records": [],
        })
    )
    before = path.read_bytes()
    assert FORMAT == "quill-radio-library/3"
    with pytest.raises(ValueError, match="Unsupported shared format"):
        read_devices(tmp_path)
    assert path.read_bytes() == before
