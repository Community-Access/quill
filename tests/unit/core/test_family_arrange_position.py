from quill.core.media.player_playlist import move_rows
from quill.core.radio.favorites import RadioFavoritesStore
from quill.core.radio.models import RadioStation


def test_radio_numbered_move_preserves_other_folder_slots():
    store = RadioFavoritesStore()
    for name, folder in [("a", "news"), ("b", "music"), ("c", "news"), ("d", "news")]:
        store.add(RadioStation(name, name), folder=folder)
    assert store.move_to_position("d", 1)
    assert [f.key for f in store.favorites] == ["d", "b", "a", "c"]
    assert not store.move_to_position("d", 1)


def test_player_numbered_move_keeps_duplicate_titles_as_distinct_rows():
    rows = [("Same", "one"), ("Same", "two"), ("Third", "three")]
    assert move_rows(rows, [1], -1) == ([rows[1], rows[0], rows[2]], [0])
    assert move_rows(rows, [0], 2) == ([rows[1], rows[2], rows[0]], [2])


def test_radio_pins_and_hiding_stay_local_to_display_and_persist(tmp_path):
    from quill.core.radio.favorites import load_favorites, save_favorites

    store = RadioFavoritesStore()
    for name in ("a", "b", "c", "d"):
        store.add(RadioStation(name, name), folder="folder")
    store.presentation = store.presentation.toggle_pin("c").toggle_pin("d").set_hidden("b", True)
    assert [f.key for f in store.arranged_favorites("az")] == ["c", "d", "a"]
    assert store.move_arranged("d", 1)
    assert [f.key for f in store.arranged_favorites("az")] == ["d", "c", "a"]
    assert [f.key for f in store.favorites_in_display_order("az")] == ["a", "b", "c", "d"]
    save_favorites(tmp_path, store)
    loaded = load_favorites(tmp_path)
    assert loaded.presentation == store.presentation
    assert [f.key for f in loaded.arranged_favorites("az", show_hidden=True)] == [
        "d",
        "c",
        "a",
        "b",
    ]


def test_player_arranged_view_keeps_playback_index_and_retains_hidden_items():
    from quill.core.arrange_presentation import Presentation
    from quill.core.media.player_playlist import arrangement_indices

    rows = [("Same", "first"), ("Same", "second"), ("Third", "third")]
    state = Presentation().toggle_pin(str(id(rows[2]))).set_hidden(str(id(rows[0])), True)
    assert arrangement_indices(rows, state) == [2, 1]
    assert arrangement_indices(rows, state, show_hidden=True) == [2, 0, 1]
    assert [row[1] for row in rows] == ["first", "second", "third"]
    duplicate = [rows[0], rows[0], rows[2]]
    assert arrangement_indices(duplicate, state) == [0, 1, 2]


def test_player_saved_playlist_arrangement_remembers_only_exact_local_playlist(tmp_path):
    from quill.core.arrange_presentation import Presentation
    from quill.core.media.player_playlist import (
        arrangement_identity,
        arrangement_indices,
        restore_arrangement,
        serialize_arrangement,
        track_item,
    )

    path = tmp_path / "book.m3u8"
    rows = [track_item(tmp_path / "one.mp3"), track_item(tmp_path / "two.mp3")]
    scope, keys = arrangement_identity(path, rows)
    state = Presentation().toggle_pin(str(id(rows[1]))).set_hidden(str(id(rows[0])), True)
    raw = serialize_arrangement(state, rows, keys)
    fresh = [track_item(tmp_path / "one.mp3"), track_item(tmp_path / "two.mp3")]
    assert arrangement_identity(path, fresh) == (scope, keys)
    assert arrangement_indices(fresh, restore_arrangement(raw, fresh, keys)) == [1]
    assert arrangement_identity(path, list(reversed(fresh)))[0] != scope
    assert arrangement_identity(path, [rows[0], rows[0]]) == ("", [])
    assert arrangement_identity(path, [("Stream", ("load", "https://example.test/secret"))]) == (
        "",
        [],
    )
    assert str(tmp_path) not in str(raw)


def test_lineup_named_views_do_not_change_rows_or_overwrite_concurrent_view():
    from dataclasses import replace

    from quill.core.arrange_presentation import NamedView, ViewCollection
    from quill.core.lineups import ops
    from quill.core.lineups.model import Lineup, LineupBook, Row
    from quill.core.lineups.refs import ItemRef

    a, b = ItemRef("station", "one"), ItemRef("station", "two")
    lineup = Lineup("news", "News", rows=(Row(a, "One"), Row(b, "Two")))
    book = LineupBook(lineups=(lineup,))
    view = NamedView().rename(b.token, "My news")
    view = replace(
        view, presentation=view.presentation.toggle_pin(b.token).set_hidden(a.token, True)
    )
    views = ViewCollection(view).save("Short")
    updated, outcome = ops.set_views(lineup.id, lineup.views, views)(book)
    assert not outcome.stale
    saved = updated.find(lineup.id)
    assert saved.rows == lineup.rows
    assert saved.views.active.presentation.project([a.token, b.token]) == (b.token,)
    assert saved.views.active.label(b.token, "Two").startswith("My news")
    assert Lineup.from_dict(saved.to_dict()).views == views
    assert views.restore("Short").active == view
    unchanged, stale = ops.set_views(lineup.id, lineup.views, ViewCollection())(updated)
    assert stale.stale and unchanged == updated


def test_player_named_views_roundtrip_labels_and_migrate_old_format(tmp_path):
    from dataclasses import replace

    from quill.core.arrange_presentation import NamedView, ViewCollection
    from quill.core.media.player_playlist import (
        arrangement_identity,
        restore_views,
        serialize_views,
        track_item,
    )

    rows = [track_item(tmp_path / "one.mp3"), track_item(tmp_path / "two.mp3")]
    _, keys = arrangement_identity(tmp_path / "book.m3u8", rows)
    view = NamedView().rename(str(id(rows[1])), "The finale")
    view = replace(
        view, presentation=view.presentation.toggle_pin(str(id(rows[1]))), show_hidden=True
    )
    views = ViewCollection(view).save("Favorite listening")
    raw = serialize_views(views, rows, keys)
    fresh = [track_item(tmp_path / "one.mp3"), track_item(tmp_path / "two.mp3")]
    restored = restore_views(raw, fresh, keys)
    assert restored.active.label(str(id(fresh[1])), "Two").startswith("The finale")
    assert restored.restore("Favorite listening").active.show_hidden
    assert restored.active.presentation.rows.pinned == (str(id(fresh[1])),)
    legacy = restore_views({"pinned": [keys[0]]}, fresh, keys)
    assert legacy.active.presentation.rows.pinned == (str(id(fresh[0])),)
    assert "one.mp3" not in str(raw)


def test_radio_named_views_preserve_station_metadata_and_roundtrip(tmp_path):
    from dataclasses import replace

    from quill.core.radio.favorites import load_favorites, save_favorites

    store = RadioFavoritesStore()
    store.add(RadioStation("Station A", "a"))
    store.add(RadioStation("Station B", "b"))
    view = store.views.active.rename("b", "My station")
    store.views = replace(
        store.views, active=replace(view, presentation=view.presentation.toggle_pin("b"))
    ).save("Morning")
    save_favorites(tmp_path, store)
    fresh = load_favorites(tmp_path)
    assert fresh.views == store.views
    assert fresh.arranged_favorites()[0].key == "b"
    assert fresh.find("b").display_label == "Station B"
    assert (
        fresh.views
        .restore("Morning")
        .active.label("b", fresh.find("b").display_label)
        .startswith("My station")
    )


def test_library_results_project_distinct_provider_ids_without_losing_duplicates():
    from dataclasses import replace

    from quill.core.arrange_presentation import NamedView, project_items
    from quill.core.media.librivox import LibriVoxBook

    books = [LibriVoxBook("1", "Same"), LibriVoxBook("2", "Same"), LibriVoxBook("3", "Third")]
    view = NamedView()
    view = replace(view, presentation=view.presentation.toggle_pin("3").set_hidden("1", True))
    assert [b.book_id for b in project_items(books, view, lambda b: b.book_id)] == ["3", "2"]
    assert [
        b.book_id
        for b in project_items(books, replace(view, show_hidden=True), lambda b: b.book_id)
    ] == ["3", "1", "2"]
    duplicate = books + [books[0]]
    assert project_items(duplicate, view, lambda b: b.book_id) == duplicate


def test_station_directory_views_private_hashed_identity_and_independent_favorites(tmp_path):
    from dataclasses import replace

    from quill.core.arrange_presentation import project_items
    from quill.core.radio.arrange_station import station_view_key
    from quill.core.radio.favorites import load_favorites, save_favorites

    store = RadioFavoritesStore()
    stations = [
        RadioStation("One", "https://user:secret@example.test/one"),
        RadioStation("Two", "https://example.test/two"),
    ]
    view = store.station_views.active
    key = station_view_key(stations[1])
    view = replace(
        view.rename(key, "My favorite news"), presentation=view.presentation.toggle_pin(key)
    )
    store.station_views = replace(store.station_views, active=view).save("News")
    assert project_items(stations, view, station_view_key) == [stations[1], stations[0]]
    assert store.views.active.presentation.write() == {}
    save_favorites(tmp_path, store)
    assert load_favorites(tmp_path).station_views == store.station_views
    assert "secret" not in str(store.station_views.write())


def test_radio_browse_leaf_bucket_projection_never_reorders_unloaded_mixed_folders():
    from dataclasses import replace

    from quill.core.arrange_presentation import NamedView
    from quill.core.radio.arrange_station import (
        arrangeable_station_children,
        arranged_station_children,
        station_view_key,
    )
    from quill.core.radio.browse_nodes import BrowseNode

    a = RadioStation("One", "https://example.test/one")
    b = RadioStation("Two", "https://example.test/two")
    nodes = [BrowseNode("one", "One", station=a), BrowseNode("two", "Two", station=b)]
    view = NamedView()
    view = replace(
        view,
        presentation=view.presentation.toggle_pin(station_view_key(b)).set_hidden(
            station_view_key(a), True
        ),
    )
    assert arrangeable_station_children(nodes)
    assert [node.node_id for node in arranged_station_children(nodes, view)] == ["two"]
    assert arranged_station_children(nodes, replace(view, show_hidden=True))[1].node_id == "one"
    mixed = [nodes[0], BrowseNode("folder", "Folder", is_folder=True), nodes[1]]
    assert not arrangeable_station_children(mixed)
    assert arranged_station_children(mixed, view) == mixed
    assert len(nodes) == 2
