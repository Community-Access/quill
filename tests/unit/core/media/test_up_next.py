"""Up Next, as data: every change, its words, undo and redo, play order and the file.

player.md section 10.8. The model is wx-free, so all of this runs without a
window: what a listener hears after each key is decided here and asserted here.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from quill.core.media.list_moves import ChangeHistory, Grab, find_places
from quill.core.media.up_next import (
    FILE_NAME,
    UpNext,
    UpNextEntry,
    block_next_to,
    block_to,
    block_to_end,
    load_up_next,
    nudge,
    ordinal,
    paste_block,
    place_relative,
    place_words,
    save_up_next,
    shift_block,
)


def _entries(*titles: str) -> list[UpNextEntry]:
    return [UpNextEntry(path=f"C:/music/{t}.mp3", title=t) for t in titles]


def _titles(up_next: UpNext) -> list[str]:
    return up_next.titles()


# -- the words ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("number", "said"),
    [
        (1, "1st"),
        (2, "2nd"),
        (3, "3rd"),
        (4, "4th"),
        (11, "11th"),
        (12, "12th"),
        (13, "13th"),
        (21, "21st"),
        (22, "22nd"),
        (101, "101st"),
        (111, "111th"),
    ],
)
def test_ordinals(number: int, said: str) -> None:
    assert ordinal(number) == said


def test_place_words_for_one_row_and_a_block() -> None:
    titles = ["Arrival", "The Storm", "Home", "Away"]
    assert place_words(titles, [1]) == "2 of 4, after Arrival"
    assert place_words(titles, [0]) == "1 of 4, at the top"
    assert place_words(titles, [1, 2, 3]) == "3 items, now 2 to 4 of 4"
    assert place_words([], [0]) == ""


# -- adding -------------------------------------------------------------------------


def test_q_queues_at_the_end_and_says_the_place() -> None:
    up_next = UpNext(_entries("Arrival", "Home"))
    (storm,) = _entries("The Storm")
    result = up_next.add([storm])
    assert result.said == "Queued, 3rd" and result.changed and result.rows == (2,)
    assert _titles(up_next) == ["Arrival", "Home", "The Storm"]


def test_q_on_a_selection_queues_it_in_order() -> None:
    up_next = UpNext(_entries("Arrival", "Home"))
    result = up_next.add(_entries("A", "B", "C", "D"))
    assert result.said == "4 queued, 3rd to 6th"
    assert _titles(up_next) == ["Arrival", "Home", "A", "B", "C", "D"]


def test_q_on_an_item_already_queued_takes_it_off_as_winamp_does() -> None:
    up_next = UpNext(_entries("Arrival", "The Storm"))
    (storm,) = _entries("The Storm")
    result = up_next.toggle(storm)
    assert result.said == "Taken off Up Next"
    assert _titles(up_next) == ["Arrival"]
    assert up_next.toggle(storm).said == "Queued, 2nd"


def test_adding_what_is_queued_already_changes_nothing_and_says_where() -> None:
    up_next = UpNext(_entries("Arrival", "The Storm"))
    result = up_next.add(_entries("The Storm"))
    assert result.said == "Already queued, 2nd" and not result.changed


def test_shift_q_plays_next_moving_one_that_was_queued() -> None:
    up_next = UpNext(_entries("Arrival", "Home", "The Storm"))
    result = up_next.play_next(_entries("The Storm"))
    assert result.said == "Plays next" and result.rows == (0,)
    assert _titles(up_next) == ["The Storm", "Arrival", "Home"]
    assert up_next.play_next(_entries("X", "Y")).said == "2 play next"
    assert _titles(up_next)[:2] == ["X", "Y"]


def test_the_status_column_and_the_name_say_the_place_and_the_count() -> None:
    up_next = UpNext(_entries("Arrival", "The Storm"))
    assert up_next.status_words("C:/music/The Storm.mp3") == "Up next, 2nd"
    assert up_next.status_words("C:/elsewhere.mp3") == ""
    assert up_next.count_words() == "Up Next, 2 items"
    assert UpNext(_entries("One")).count_words() == "Up Next, 1 item"


def test_where_am_i_ends_with_what_comes_next() -> None:
    assert UpNext(_entries("The Storm", "A", "B", "C")).tail_words() == (
        "Then: The Storm, and 3 more queued"
    )
    assert UpNext(_entries("The Storm")).tail_words() == "Then: The Storm"
    assert UpNext().tail_words() == ""


# -- moving -------------------------------------------------------------------------


def test_alt_down_moves_one_place_and_says_the_place_and_neighbour() -> None:
    up_next = UpNext(_entries("Arrival", "The Storm", "Home"))
    result = up_next.move([0], 1)
    assert result.said == "2 of 3, after The Storm" and result.rows == (1,)
    assert _titles(up_next) == ["The Storm", "Arrival", "Home"]


def test_edges_say_so_and_never_wrap() -> None:
    up_next = UpNext(_entries("Arrival", "Home"))
    assert up_next.move([0], -1).said == "Already at the top"
    assert up_next.move([1], 1).said == "Already at the bottom"
    assert _titles(up_next) == ["Arrival", "Home"]
    assert len(up_next.history) == 0  # a refusal is not a change


def test_ten_places_stops_at_the_end_rather_than_refusing() -> None:
    up_next = UpNext(_entries(*"ABCDE"))
    assert up_next.move([1], 10).said == "5 of 5, after E"
    assert _titles(up_next) == list("ACDEB")


def test_a_block_moves_as_one_and_keeps_its_order() -> None:
    up_next = UpNext(_entries(*"ABCDEF"))
    result = up_next.move([1, 3], 1)
    assert result.said == "2 items, now 3 to 4 of 6"
    assert _titles(up_next) == ["A", "C", "B", "D", "E", "F"]


def test_alt_home_and_alt_end_go_to_the_ends() -> None:
    up_next = UpNext(_entries(*"ABCD"))
    assert up_next.move_to([2], 0).said == "1 of 4, at the top"
    assert _titles(up_next) == list("CABD")
    assert up_next.move_to([0], len(up_next)).said == "4 of 4, after D"
    assert up_next.move_to([3], len(up_next)).said == "Already at the bottom"
    assert up_next.move_to([0], 0).said == "Already at the top"


def test_cut_and_paste_after_and_before() -> None:
    up_next = UpNext(_entries(*"ABCDE"))
    assert up_next.paste([0, 1], 3, after=True).said == "2 items, now 3 to 4 of 5"
    assert _titles(up_next) == list("CDABE")
    assert up_next.paste([4], 0, after=False).said == "1 of 5, at the top"
    assert _titles(up_next) == list("ECDAB")
    assert not up_next.paste([0], 0, after=True).changed


def test_delete_takes_off_and_says_how_to_bring_it_back() -> None:
    up_next = UpNext(_entries("Arrival", "The Storm", "Home"))
    result = up_next.remove([1])
    assert result.said == "Took The Storm off Up Next. Ctrl+Z puts it back."
    assert result.rows == (1,)
    assert up_next.remove([0, 1]).said == "Took 2 items off Up Next. Ctrl+Z puts them back."
    assert up_next.remove([]).said == "Nothing is selected in Up Next."


def test_clear_asks_nothing_and_undo_brings_it_back() -> None:
    up_next = UpNext(_entries("A", "B"))
    assert up_next.clear().said == "Up Next cleared. Ctrl+Z brings it back."
    assert up_next.clear().said == "Up Next is already empty."
    assert up_next.undo().said == "Undid clearing Up Next"
    assert _titles(up_next) == ["A", "B"]


# -- undo and redo, for every kind of change ----------------------------------------


@pytest.mark.parametrize(
    ("change", "undone"),
    [
        (lambda u: u.add(_entries("Z")), "Undid queue of Z"),
        (lambda u: u.toggle(_entries("A")[0]), "Undid taking off A"),
        (lambda u: u.play_next(_entries("C")), "Undid play next of C"),
        (lambda u: u.move([0], 1), "Undid move of A"),
        (lambda u: u.move([0, 1], 1), "Undid move of 2 items"),
        (lambda u: u.move_to([2], 0), "Undid move of C"),
        (lambda u: u.paste([0], 2, after=True), "Undid move of A"),
        (lambda u: u.remove([1]), "Undid taking off B"),
        (lambda u: u.clear(), "Undid clearing Up Next"),
    ],
)
def test_every_change_undoes_and_redoes(change, undone: str) -> None:
    up_next = UpNext(_entries("A", "B", "C"))
    change(up_next)
    after = _titles(up_next)
    result = up_next.undo()
    assert result.said == undone and _titles(up_next) == ["A", "B", "C"]
    assert up_next.redo().said == undone.replace("Undid", "Redid")
    assert _titles(up_next) == after


def test_nothing_to_undo_or_redo_is_said() -> None:
    up_next = UpNext()
    assert up_next.undo().said == "Nothing to undo."
    assert up_next.redo().said == "Nothing to redo."


def test_a_host_history_of_its_own_means_no_second_one_here() -> None:
    up_next = UpNext(_entries("A", "B"), history_limit=0)
    up_next.move([0], 1)
    assert len(up_next.history) == 0


def test_the_history_keeps_its_limit_and_a_new_change_clears_redo() -> None:
    history: ChangeHistory[int] = ChangeHistory(limit=2)
    for state in range(4):
        history.record(state, f"step {state}")
    assert len(history) == 2
    assert history.undo(9) == (3, "Undid step 3")
    history.record(5, "fresh")
    assert history.redo(0) is None


# -- play order (10.2) ----------------------------------------------------------------


def test_up_next_plays_top_to_bottom_each_leaving_as_it_starts() -> None:
    up_next = UpNext(_entries("A", "B"))
    first = up_next.start_next(is_book=lambda _e: False)
    assert first is not None and first.title == "A"
    assert _titles(up_next) == ["B"]
    assert up_next.start_next(is_book=lambda _e: False).title == "B"  # type: ignore[union-attr]
    assert up_next.start_next(is_book=lambda _e: False) is None


def test_a_book_stays_in_progress_until_it_is_finished() -> None:
    book = UpNextEntry(path="C:/books/Long.m4b", title="Long", position_ms=60_000)
    up_next = UpNext([book, *_entries("Song")])
    started = up_next.start_next(is_book=lambda e: e.path.endswith(".m4b"))
    assert started is not None and started.in_progress and started.position_ms == 60_000
    assert _titles(up_next) == ["Long", "Song"]
    # B while the book plays moves on past it; the book keeps its place.
    following = up_next.start_next(is_book=lambda _e: False, skip_path=book.path)
    assert following is not None and following.title == "Song"
    assert up_next.keep_position(book.path, 90_000)
    assert up_next.entries[0].position_ms == 90_000
    assert up_next.finish(book.path) and _titles(up_next) == []
    assert not up_next.finish(book.path)


# -- the shared moves Cast gave up ------------------------------------------------------


def test_the_moves_that_came_from_cast_behave_as_they_did() -> None:
    items = list("ABCDE")
    assert nudge(items, 0, 1) == 1 and items == list("BACDE")
    assert nudge(items, 0, -1) == 0 and items == list("BACDE")
    assert place_relative(items, 0, 3, above=True) == 2 and items == list("ACBDE")
    assert block_to_end(items, [3, 4], where="top") == [0, 1] and items == list("DEACB")
    assert block_to_end(items, [0], where="bottom") == [4] and items == list("EACBD")
    assert block_next_to(items, [0, 1], [4], above=True) == [2, 3]
    assert items == list("CBEAD")
    assert block_next_to(items, [0], [0], above=True) == []


def test_shift_block_block_to_and_paste_block_leave_the_input_alone() -> None:
    items = list("ABCD")
    assert shift_block(items, [0], -1) is None
    assert shift_block(items, [3], 1) is None
    assert shift_block(items, [1], 1) == (list("ACBD"), [2])
    assert block_to(items, [0, 1], 99) == (list("CDAB"), [2, 3])
    assert paste_block(items, [3], 0, after=False) == (list("DABC"), [0])
    assert paste_block(items, [1], 1, after=True) is None
    assert items == list("ABCD")


# -- grab mode (10.6) -------------------------------------------------------------------


def _names(items):
    return list(items)


def test_grab_walks_the_item_and_puts_it_back() -> None:
    items = list("ABCD")
    grab = Grab.pick(items, 1, _names)
    assert grab is not None
    assert grab.picked_words().startswith("Picked up B. Up and Down to move it")
    stepped = grab.step(items, 1)
    assert stepped == (list("ACBD"), "after C")
    items = stepped[0]
    assert grab.step(items, -5) == (list("BACD"), "at the top")
    items = list("BACD")
    assert grab.step(items, -1) is None and grab.edge_words(-1) == "Already at the top"
    assert grab.put_back_words() == "Put back, 2 of 4"
    assert grab.before == list("ABCD")
    assert grab.drop_words(4) == "Dropped, 1 of 4"


# -- Move To... (10.5) ------------------------------------------------------------------


def test_move_to_finds_by_place_and_by_title() -> None:
    titles = ["Arrival", "The Storm", "Home", "Storm Warning", "Away"]
    assert [p.said for p in find_places("1", titles, [4])] == ["1 of 5, at the top"]
    assert [p.target for p in find_places("last", titles, [0])] == [4]
    after = find_places("after storm", titles, [0])
    assert [p.said for p in after] == ["2 of 5, after The Storm", "4 of 5, after Storm Warning"]
    before = find_places("before home", titles, [4])
    assert [(p.target, p.said) for p in before] == [(2, "3 of 5, after The Storm")]
    assert find_places("nothing like it", titles, [0]) == []
    assert find_places("", titles, [0]) == []
    block = find_places("top", titles, [3, 4])
    assert block[0].said == "1 to 2 of 5, at the top"


# -- keeping it (10.7) ------------------------------------------------------------------


def test_a_save_and_load_round_trip_keeps_every_field(tmp_path: Path) -> None:
    entries = [
        UpNextEntry(path="C:/books/Long.m4b", title="Long", position_ms=61_000, in_progress=True),
        UpNextEntry(path="https://example.org/a.mp3", title="Stream", speed=1.5, effects="Voice"),
    ]
    save_up_next(tmp_path, entries)
    loaded, said = load_up_next(tmp_path)
    assert loaded == entries and said == ""


def test_no_file_is_an_empty_queue_said_nothing_about(tmp_path: Path) -> None:
    assert load_up_next(tmp_path) == ([], "")


@pytest.mark.parametrize("text", ["{not json", "[]", '{"entries": 3}'])
def test_a_damaged_file_is_an_empty_queue_and_says_so(tmp_path: Path, text: str) -> None:
    (tmp_path / FILE_NAME).write_text(text, encoding="utf-8")
    entries, said = load_up_next(tmp_path)
    assert entries == [] and said == "Up Next could not be read, so it starts empty."


def test_a_bad_entry_is_skipped_not_fatal(tmp_path: Path) -> None:
    data = {"entries": [{"path": ""}, "nonsense", {"path": "C:/a.mp3", "position_ms": "x"}]}
    (tmp_path / FILE_NAME).write_text(json.dumps(data), encoding="utf-8")
    entries, said = load_up_next(tmp_path)
    assert [e.path for e in entries] == ["C:/a.mp3"] and said == ""


def test_the_write_is_atomic(tmp_path: Path, monkeypatch) -> None:
    from quill.core import storage

    written: list[Path] = []
    real = storage.write_json_atomic

    def spy(path, data, *args, **kwargs):
        written.append(Path(path))
        return real(path, data, *args, **kwargs)

    monkeypatch.setattr(storage, "write_json_atomic", spy)
    save_up_next(tmp_path, _entries("A"))
    assert written == [tmp_path / FILE_NAME]


# -- a long list ------------------------------------------------------------------------


def test_every_move_on_a_500_item_list_is_under_50_ms() -> None:
    up_next = UpNext(_entries(*(f"Track {n}" for n in range(500))))
    moves = [
        lambda: up_next.move([250], 1),
        lambda: up_next.move([250], -10),
        lambda: up_next.move_to([10], 0),
        lambda: up_next.move_to([10], 500),
        lambda: up_next.move(list(range(100, 200)), 10),
        lambda: up_next.paste([5, 6, 7], 400, after=True),
        lambda: up_next.remove([3]),
        lambda: up_next.undo(),
        lambda: up_next.redo(),
    ]
    for move in moves:
        start = time.perf_counter()
        move()
        assert time.perf_counter() - start < 0.05
    start = time.perf_counter()
    places = find_places("after track 49", up_next.titles(), [0])
    assert time.perf_counter() - start < 0.05
    assert places and all("Track 49" in p.said for p in places)


def test_invalid_utf8_is_a_damaged_queue(tmp_path: Path) -> None:
    (tmp_path / FILE_NAME).write_bytes(b"\xff")
    restored, warning = load_up_next(tmp_path)
    assert restored == []
    assert "could not be read" in warning


def test_load_ignores_unsafe_or_duplicate_entries_and_repairs_numbers(tmp_path: Path) -> None:
    raw = {
        "entries": [
            {"path": ["bad"]},
            {"path": " "},
            {"path": "http://example.org/a"},
            {"path": "https://example.org:bad/audio"},
            {"path": "https://[x/audio"},
            {"path": "https://user:password@example.org/a"},
            {"path": "javascript://example.org"},
            {
                "path": "a.mp3",
                "title": "A",
                "position_ms": float("inf"),
                "in_progress": "false",
                "speed": float("nan"),
            },
            {"path": "a.mp3", "title": "Duplicate"},
            {"path": "b.mp3", "title": "B", "speed": -3, "position_ms": 218},
        ]
    }
    (tmp_path / FILE_NAME).write_text(json.dumps(raw), encoding="utf-8")
    restored, _ = load_up_next(tmp_path)
    assert restored == [UpNextEntry("a.mp3", "A"), UpNextEntry("b.mp3", "B", 218)]
