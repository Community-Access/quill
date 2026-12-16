"""QUILL Player 2.0's Playlist rules, wx-free (player.md 3.3, 4.3, 16.4)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.media.player_playlist import (
    add_items,
    counts_as_book,
    follow_order,
    item_path,
    move_rows,
    place_words,
    randomised,
    remove_rows,
    sort_items,
    track_item,
)
from quill.core.media.playlist_files import read_playlist_text, write_m3u8


def _items(*names: str) -> list:
    return [track_item(Path(f"C:/music/{name}.mp3")) for name in names]


def test_a_track_is_its_stem_and_its_path() -> None:
    item = track_item(Path("C:/music/Arrival.mp3"))
    assert item[0] == "Arrival"
    assert item_path(item) == str(Path("C:/music/Arrival.mp3"))
    assert item_path(("Stream", ("load", "https://example.org/a.mp3"))) == (
        "https://example.org/a.mp3"
    )


@pytest.mark.parametrize(
    ("kwargs", "book"),
    [
        ({"length_ms": 4 * 60_000}, False),  # a song
        ({"length_ms": 11 * 60_000}, True),  # past the default ten minutes
        ({"length_ms": 11 * 60_000, "threshold_minutes": 15}, False),
        ({"length_ms": 0}, False),  # a stream that has not said its length
        ({"length_ms": 60_000, "has_chapters": True}, True),
        ({"length_ms": 60_000, "suffix": ".M4B"}, True),
        ({"length_ms": 60_000, "whole_book": True}, True),
    ],
)
def test_what_counts_as_a_book(kwargs: dict, book: bool) -> None:
    assert counts_as_book(**kwargs) is book


def test_a_move_says_the_place_and_the_neighbour_not_the_title() -> None:
    items = _items("a", "b", "c", "d")
    moved = move_rows(items, [2], -1)
    assert moved is not None
    new, rows = moved
    assert [i[0] for i in new] == ["a", "c", "b", "d"]
    assert rows == [1]
    assert place_words(new, rows) == "2 of 4, after a"
    assert place_words(new, [0]) == "1 of 4, at the top"
    assert place_words(new, [1, 2]) == "2 items, now 2 to 3 of 4"


def test_a_move_past_either_end_is_refused_rather_than_wrapped() -> None:
    items = _items("a", "b")
    assert move_rows(items, [0], -1) is None
    assert move_rows(items, [1], 1) is None


def test_a_block_moves_together_in_its_order() -> None:
    items = _items("a", "b", "c", "d", "e")
    new, rows = move_rows(items, [1, 2], 2)  # type: ignore[misc]
    assert [i[0] for i in new] == ["a", "d", "e", "b", "c"]
    assert rows == [3, 4]


def test_removing_keeps_the_playing_row_pointing_at_the_same_item() -> None:
    items = _items("a", "b", "c", "d")
    kept, current = remove_rows(items, [0, 1], 3)
    assert [i[0] for i in kept] == ["c", "d"] and current == 1
    _kept, gone = remove_rows(items, [2], 2)
    assert gone == -1


def test_adding_goes_after_the_selection_or_at_the_end() -> None:
    items = _items("a", "b")
    merged, rows = add_items(items, _items("x"), after=0)
    assert [i[0] for i in merged] == ["a", "x", "b"] and rows == [1]
    merged, rows = add_items(items, _items("y", "z"))
    assert [i[0] for i in merged] == ["a", "b", "y", "z"] and rows == [2, 3]


def test_sorting_is_natural_and_says_how() -> None:
    items = _items("Track 10", "Track 2", "Track 1")
    sorted_items, said = sort_items(items, "title")
    assert [i[0] for i in sorted_items] == ["Track 1", "Track 2", "Track 10"]
    assert said.startswith("Sorted by")


def test_randomise_reorders_the_list_itself() -> None:
    items = _items("a", "b", "c")
    mixed = randomised(items, shuffler=lambda rows: rows.reverse())
    assert [i[0] for i in mixed] == ["c", "b", "a"]
    assert [i[0] for i in items] == ["a", "b", "c"]  # the original is untouched


def test_a_shuffled_order_follows_its_items_through_a_move() -> None:
    old = _items("a", "b", "c")
    new = [old[2], old[0], old[1]]
    assert follow_order(old, new, [1, 0, 2]) == [2, 1, 0]
    assert follow_order(old, [old[0], old[2]], [1, 0, 2]) == [0, 1]  # b went


def test_undo_and_redo_walk_the_history_and_say_what_they_did() -> None:
    from quill.core.media.list_moves import ChangeHistory

    history: ChangeHistory[tuple[str, ...]] = ChangeHistory(limit=2)
    history.record(("a", "b"), "remove")
    history.record(("a",), "clear")
    history.record((), "add")
    assert len(history) == 2  # the oldest fell off
    restored = history.undo(("x",))
    assert restored == ((), "Undid add")
    assert history.redo(()) == (("x",), "Redid add")
    assert history.undo(("x",)) is not None and history.undo(()) is not None
    assert history.undo(()) is None
    history.record(("z",), "move")  # a new change clears what could be redone
    assert history.redo(()) is None


def test_an_m3u_reads_local_files_and_https_and_skips_the_rest(tmp_path: Path) -> None:
    song = tmp_path / "song.mp3"
    song.write_bytes(b"")
    text = (
        "#EXTM3U\n#EXTINF:-1,My Song\nsong.mp3\n"
        "https://example.org/live.mp3\nhttp://insecure.example/a.mp3\nmissing.mp3\n"
    )
    read = read_playlist_text(text, tmp_path / "list.m3u")
    assert [i[0] for i in read.items] == ["My Song", "live.mp3"]
    assert item_path(read.items[0]) == str(song)
    assert read.skipped == 2


def test_a_saved_m3u8_reads_back_the_same(tmp_path: Path) -> None:
    song = tmp_path / "a.mp3"
    song.write_bytes(b"")
    items = [("Alpha  one", track_item(song)[1]), ("Web", ("load", "https://example.org/w.mp3"))]
    text = write_m3u8(items)
    assert text.startswith("#EXTM3U\n#EXTINF:-1,Alpha one\n")
    read = read_playlist_text(text, tmp_path / "saved.m3u8")
    assert [i[0] for i in read.items] == ["Alpha one", "Web"]
    assert read.skipped == 0
