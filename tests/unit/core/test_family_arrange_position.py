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
