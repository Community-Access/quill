"""Synthetic two-device portable library checks; no receiver or internet access."""

from dataclasses import replace
from pathlib import Path

import pytest

from quill.core.radio.browse_nodes import make_id
from quill.core.radio.favorites import FavoriteStation, RadioFavoritesStore, place_station
from quill.core.radio.models import RadioStation
from quill.core.sync.radio_library_merge import preview, publish, read_devices
from quill.core.sync.radio_library_records import apply_favorites, collect_favorites, public_url

A, B = "0123456789abcdef", "fedcba9876543210"
STATIONS = frozenset({"stations"})


def station(name="Station", address="https://radio.example.org/live"):
    return FavoriteStation(RadioStation(name, address))


def test_unsafe_public_addresses_stay_local():
    for address in (
        "http://localhost:8000/stream",
        "http://192.168.1.4/stream",
        "https://user:secret@radio.example.org/live",
        "https://radio.example.org/a?token=x",
        "https://radio.example.org/private/station",
        "https://radio.example.org/stream#key",
        "https://foo.local/live",
        "file:///tmp/radio.mp3",
        "https://radio.example.org/%2fsecret",
        "https://127.0.0.1/live",
    ):
        assert not public_url(address)
    assert public_url("http://radio.example.org/live")
    assert not public_url("https://radio.example.org/private", receiver=True)


def test_followed_list_only_source_not_cache():
    favorite = FavoriteStation(
        place_station(make_id("followedplaylist", "https://example.org/list.m3u"), "List")
    )
    records = collect_favorites(RadioFavoritesStore([favorite]))
    row = next(iter(records.values()))
    assert row.category == "playlists"
    assert row.address == "https://example.org/list.m3u"


def test_first_enrolment_no_deletion_and_private_favorites_preserved(tmp_path: Path):
    first = RadioFavoritesStore([station()])
    plan = preview(collect_favorites(first), {}, A, STATIONS)
    assert plan.changes == ("Share Station: https://radio.example.org/live",)
    publish(tmp_path, A, plan)
    private = station("Private", "https://radio.example.org/stream?token=hidden")
    local = RadioFavoritesStore([private])
    plan = preview(collect_favorites(local), read_devices(tmp_path), B, STATIONS)
    apply_favorites(local, plan.local_changes())
    assert local.favorites[0] is private
    assert [f.display_label for f in local.favorites] == ["Private", "Station"]
    publish(tmp_path, B, plan)
    assert "hidden" not in "".join(
        p.read_text() for p in (tmp_path / "QUILL Radio Library").glob("*")
    )


def test_delete_is_reviewed_and_stale_device_cannot_resurrect(tmp_path):
    first = RadioFavoritesStore([station()])
    original = collect_favorites(first)
    publish(tmp_path, A, preview(original, {}, A, STATIONS))
    publish(tmp_path, B, preview(original, read_devices(tmp_path), B, STATIONS))
    publish(tmp_path, A, preview({}, read_devices(tmp_path), A, STATIONS))
    plan = preview(original, read_devices(tmp_path), B, STATIONS)
    assert list(plan.local_changes().values()) == [None]
    apply_favorites(first, plan.local_changes())
    assert not first.favorites


def test_conflict_and_changed_folder_refuse_unreviewed_publish(tmp_path):
    original = collect_favorites(RadioFavoritesStore([station()]))
    publish(tmp_path, A, preview(original, {}, A, STATIONS))
    publish(tmp_path, B, preview(original, read_devices(tmp_path), B, STATIONS))
    key, row = next(iter(original.items()))
    a_edit = {key: replace(row, alias="First")}
    b_edit = {key: replace(row, alias="Second")}
    publish(tmp_path, A, preview(a_edit, read_devices(tmp_path), A, STATIONS))
    plan = preview(b_edit, read_devices(tmp_path), B, STATIONS)
    assert plan.conflicts and plan.records[key].row == b_edit[key]
    publish(tmp_path, A, preview({}, read_devices(tmp_path), A, STATIONS))
    with pytest.raises(ValueError, match="changed"):
        publish(tmp_path, B, plan)


def test_partially_uploaded_invalid_file_refuses_sync(tmp_path):
    publish(tmp_path, A, preview({}, {}, A, STATIONS))
    (tmp_path / "QUILL Radio Library" / f"{B}.json").write_text('{"format":')
    with pytest.raises(ValueError, match="damaged"):
        read_devices(tmp_path)


def test_local_entry_point_preserves_private_and_updates_disk(tmp_path):
    from quill.core.radio.favorites import load_favorites, save_favorites
    from quill.core.sync.radio_library_local import apply_local, finish, prepare

    one, two, shared = (tmp_path / part for part in ("one", "two", "shared"))
    for path in (one, two, shared):
        path.mkdir()
    first = RadioFavoritesStore([station()])
    save_favorites(one, first)
    review = prepare(one, shared, "stations")
    apply_local(one, review, live_favorites=first)
    finish(review)
    private = station("Private", "https://radio.example.org/stream?token=hidden")
    second = RadioFavoritesStore([private])
    save_favorites(two, second)
    review = prepare(two, shared, "stations")
    assert review.plan.changes
    # Nothing written to the second library before explicit apply.
    assert len(load_favorites(two).favorites) == 1
    updated = apply_local(two, review, live_favorites=second)
    assert updated is not None
    finish(review)
    assert [f.display_label for f in load_favorites(two).favorites] == ["Private", "Station"]
    assert len(read_devices(shared)) == 2


def test_local_entry_point_refuses_changed_favorites(tmp_path):
    from quill.core.radio.favorites import load_favorites, save_favorites
    from quill.core.sync.radio_library_local import apply_local, prepare

    local, shared = tmp_path / "local", tmp_path / "shared"
    local.mkdir()
    shared.mkdir()
    first = RadioFavoritesStore([station()])
    save_favorites(local, first)
    review = prepare(local, shared, "stations")
    first.favorites[0].custom_name = "Changed"
    save_favorites(local, first)
    with pytest.raises(ValueError, match="Favorites changed"):
        apply_local(local, review, live_favorites=first)
    assert load_favorites(local).favorites[0].custom_name == "Changed"
    assert not read_devices(shared)


def test_receiver_sync_is_separate_and_never_carries_connection_permissions(tmp_path):
    from decimal import Decimal

    from quill.core.radio.receiver_presets import StoredReceiverPreset, load_presets, save_preset
    from quill.core.sync.radio_library_local import apply_local, finish, prepare

    one, two, shared = (tmp_path / part for part in ("one", "two", "shared"))
    for path in (one, two, shared):
        path.mkdir()
    public = StoredReceiverPreset("https://rx.example.org", "Evening", Decimal("7.1"), "USB")
    private = StoredReceiverPreset("https://rx.local", "Local", Decimal("1.2"), "AM")
    assert save_preset(one, public)
    assert save_preset(one, private)
    review = prepare(one, shared, "receivers")
    apply_local(one, review)
    finish(review)
    review = prepare(two, shared, "receivers")
    apply_local(two, review)
    finish(review)
    assert load_presets(two) == (public,)
    for path in (shared / "QUILL Radio Library").glob("*"):
        saved = path.read_text()
        assert "rx.local" not in saved and "permission" not in saved and "access" not in saved


def test_empty_folders_are_records_and_deletion_never_deletes_private_stations():
    first = RadioFavoritesStore(folders=["News/Local", "Jazz"])
    rows = collect_favorites(first)
    assert len(rows) == 2 and all(row.folder_marker for row in rows.values())
    private = station("Private", "http://localhost/live")
    private.folder = "News/Local"
    second = RadioFavoritesStore([private])
    apply_favorites(second, rows)
    assert set(second.folders) == {"News/Local", "Jazz"}
    apply_favorites(second, {key: None for key in rows})
    assert not second.folders
    assert second.favorites == [private] and private.folder == "News/Local"


@pytest.mark.parametrize(
    "directory_id", ("", "radio-browser-id", "12345678-1234-5678-1234-123456789abc")
)
def test_repair_keeps_stable_identity_and_local_metadata(tmp_path, directory_id):
    from quill.core.radio.favorites import load_favorites, save_favorites
    from quill.core.sync.radio_library_local import apply_local, finish, prepare

    one, two, shared = (tmp_path / part for part in ("one", "two", "shared"))
    for path in (one, two, shared):
        path.mkdir()
    old_url = "https://radio.example.org/old"
    new_url = "https://radio.example.org/new"
    for path in (one, two):
        store = RadioFavoritesStore([
            FavoriteStation(
                RadioStation("Station", old_url, station_uuid=directory_id),
                volume_percent=7,
                user_tags=("my tag",),
                custom_name="My station",
            )
        ])
        save_favorites(path, store)
        review = prepare(path, shared, "stations")
        apply_local(path, review, live_favorites=store)
        finish(review)
    a = load_favorites(one)
    a.favorites[0].station.stream_url = new_url
    save_favorites(one, a)
    review = prepare(one, shared, "stations")
    apply_local(one, review, live_favorites=a)
    finish(review)
    b = load_favorites(two)
    review = prepare(two, shared, "stations")
    assert len(review.plan.local_changes()) == 1
    assert None not in review.plan.local_changes().values()
    updated = apply_local(two, review, live_favorites=b)
    assert updated is not None and len(updated.favorites) == 1
    favorite = updated.favorites[0]
    assert favorite.station.stream_url == new_url
    assert favorite.station.station_uuid == directory_id
    assert favorite.volume_percent == 7 and favorite.user_tags == ("my tag",)
    assert favorite.custom_name == "My station"
    assert favorite.portable_id


def test_public_alias_change_keeps_private_pin_position():
    from quill.core.arrange import ListState

    a = station("A", "https://radio.example.org/a")
    private = station("Private", "https://radio.example.org/?token=secret")
    b = station("B", "https://radio.example.org/b")
    store = RadioFavoritesStore([a, private, b])
    keys = (a.key, private.key, b.key)
    store.presentation = replace(store.presentation, rows=ListState(keys, keys))
    original = collect_favorites(store)
    row_b = next(r for r in original.values() if r.name == "B")
    original[row_b.key] = replace(row_b, alias="Renamed")
    apply_favorites(store, original)
    assert store.presentation.rows.order == keys
    assert store.presentation.rows.pinned == keys
    assert b.custom_name == "Renamed"


def test_future_nested_favorite_field_refuses_sync_without_rewrite(tmp_path):
    import json

    from quill.core.radio.favorites import save_favorites
    from quill.core.sync.radio_library_local import prepare

    local, shared = tmp_path / "local", tmp_path / "shared"
    local.mkdir()
    shared.mkdir()
    save_favorites(local, RadioFavoritesStore([station("Private", "http://localhost/live")]))
    path = local / "radio_favorites.json"
    raw = json.loads(path.read_text())
    raw["favorites"][0]["station"]["future_field"] = {"keep": True}
    path.write_text(json.dumps(raw))
    before = path.read_bytes()
    with pytest.raises(ValueError, match="Favorites could not be read safely"):
        prepare(local, shared, "stations")
    assert path.read_bytes() == before and not list(shared.iterdir())


def test_revision_limit_refused_before_writing():
    from quill.core.sync.radio_library_merge import Record

    rows = collect_favorites(RadioFavoritesStore([station()]))
    key, row = next(iter(rows.items()))
    with pytest.raises(ValueError, match="revision limit"):
        preview(
            {key: replace(row, alias="Changed")},
            {A: {key: Record(key, 2**53 - 1, A, row)}},
            A,
            STATIONS,
        )


def test_nonregular_device_file_refused_without_reading(tmp_path):
    import os

    if not hasattr(os, "mkfifo"):
        pytest.skip("This platform has no FIFO fixture.")
    directory = tmp_path / "QUILL Radio Library"
    directory.mkdir()
    os.mkfifo(directory / f"{A}.json")
    with pytest.raises(ValueError):
        read_devices(tmp_path)


def test_saved_receiver_without_preset_syncs_explicit_identity_not_permissions(tmp_path):
    from quill.core.radio.receivers import (
        ReceiverAccess,
        ReceiverCache,
        ReceiverType,
        RemoteReceiver,
    )
    from quill.core.radio.saved_receivers import (
        load_saved_receivers,
        merge_saved_receivers,
        remember_receiver,
    )
    from quill.core.sync.radio_library_local import apply_local, finish, prepare

    one, two, shared = (tmp_path / part for part in ("one", "two", "shared"))
    for path in (one, two, shared):
        path.mkdir()
    rx = RemoteReceiver(
        "https://rx.example.org",
        "Radio Hill",
        "Some city",
        "Some country",
        ReceiverType.KIWI_SDR,
        "https://rx.example.org",
        "https://rx.example.org",
        "Directory",
        ReceiverAccess.ALLOWED,
        operator_notes="Operator note",
    )
    assert remember_receiver(one, rx)
    review = prepare(one, shared, "receiver_entries")
    apply_local(one, review)
    finish(review)
    review = prepare(two, shared, "receiver_entries")
    apply_local(two, review)
    finish(review)
    saved = load_saved_receivers(two)
    assert len(saved) == 1 and saved[0].name == "Radio Hill"
    restored = merge_saved_receivers(two, ReceiverCache()).receivers[0]
    assert restored.access == ReceiverAccess.UNKNOWN and restored.operator_notes == ""
    denied = replace(rx, access=ReceiverAccess.DENIED)
    assert merge_saved_receivers(two, ReceiverCache((denied,))).receivers[0] == denied
    for path in (shared / "QUILL Radio Library").glob("*"):
        raw = path.read_text()
        assert "permission" not in raw and "allowed" not in raw and "Operator note" not in raw


def test_explicit_receiver_store_rejects_session_only_bridge(tmp_path):
    from types import SimpleNamespace

    from quill.core.radio.receivers import ReceiverType
    from quill.core.radio.saved_receivers import remember_receiver

    receiver = SimpleNamespace(
        address="https://rx.example.org",
        name="Listen only session",
        receiver_type=ReceiverType.KIWI_SDR,
        bridge_initial=object(),
    )
    assert not remember_receiver(tmp_path, receiver)
    assert not list(tmp_path.iterdir())


def test_saved_receiver_rows_do_not_leak_into_discovery_cache(tmp_path):
    from quill.core.radio.receivers import ReceiverCache, ReceiverType, RemoteReceiver
    from quill.core.radio.saved_receivers import (
        SOURCE,
        forget_receiver,
        merge_saved_receivers,
        remember_receiver,
        without_saved_receivers,
    )

    row = RemoteReceiver(
        identity="https://r.example",
        address="https://r.example",
        website="https://r.example",
        name="Radio",
        location="",
        country="",
        receiver_type=ReceiverType.KIWI_SDR,
        source="Public directory",
    )
    assert remember_receiver(tmp_path, row)
    displayed = merge_saved_receivers(tmp_path, ReceiverCache())
    assert len(displayed.receivers) == 1
    assert displayed.receivers[0].source == SOURCE
    assert without_saved_receivers(displayed).receivers == ()
    assert forget_receiver(tmp_path, row.identity)
    assert merge_saved_receivers(tmp_path, displayed).receivers == ()
