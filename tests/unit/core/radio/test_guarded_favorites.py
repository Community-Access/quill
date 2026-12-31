"""Guarded saved stations cannot become generic stream records."""

from quill.core.radio import guarded_favorites as guarded
from quill.core.radio.browse_sources import _favorite_node
from quill.core.radio.favorites import RadioFavoritesStore, load_favorites, save_favorites
from quill.core.radio.models import RadioStation
from quill.core.radio.playlist_export import portable_favorites
from quill.core.sync.radio_library_records import favorite_row

SOURCE = "https://source.example.org/list.m3u"
ADDR = "https://radio.example.org/live%20now.mp3"


def row(source=SOURCE, address=ADDR):
    return RadioStation("Station", address, source="Followed playlist", playlist_source_url=source)


def test_persistence_preserves_only_opaque_browse_identity(tmp_path):
    store = RadioFavoritesStore()
    assert guarded.save(store, row(), folder="News")
    stored = store.favorites[0]
    stored.custom_name = "Morning news"
    save_favorites(tmp_path, store)
    reloaded = load_favorites(tmp_path).favorites[0]
    assert reloaded.folder == "News"
    assert reloaded.custom_name == "Morning news"
    assert reloaded.station.stream_url == ""
    assert guarded.addresses(reloaded.station) == (SOURCE, ADDR)
    assert _favorite_node(reloaded).is_action
    assert not portable_favorites([reloaded])
    assert favorite_row(reloaded, 0, False) is None
    playable = guarded.playable(reloaded.station, label=reloaded.display_label)
    assert playable.name == "Morning news"
    assert playable.stream_url == ADDR
    assert playable.playlist_source_url == SOURCE


def test_duplicates_and_unsafe_rows_are_not_saved():
    store = RadioFavoritesStore()
    assert store.add(RadioStation("Original", ADDR, station_uuid="directory-id"))
    store.favorites[0].custom_name = "My name"
    assert not guarded.save(store, row())
    assert store.favorites[0].custom_name == "My name"
    assert not guarded.save(store, row(address="https://radio.example.org/live?token=x"))
    assert not guarded.save(store, row(source="http://127.0.0.1/list"))
    store = RadioFavoritesStore()
    assert guarded.save(store, row())
    assert not guarded.save(store, row(source="https://other.example.org/list"))
    assert len(store.favorites) == 1
    assert guarded.playable(RadioStation("False", ADDR), label="False") is None


def test_retired_subscription_only_and_local_addresses_are_never_saved_or_reconstructed():
    from quill.core.radio.browse_nodes import make_id
    from quill.core.radio.favorites import place_station

    store = RadioFavoritesStore()
    for address in (
        "https://ice.somafm.com/groovesalad",
        "https://prem.di.fm/stream",
        "https://radio.example.org/premium/live",
        "http://127.0.0.1/" + "x" * 43 + "/stream",
    ):
        assert not guarded.save(store, row(address=address))
        forged = place_station(make_id(guarded.KIND, SOURCE, address), "Unusable")
        assert guarded.playable(forged, label="Unusable") is None
