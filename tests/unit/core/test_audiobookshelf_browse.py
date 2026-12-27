"""The shared Audiobookshelf rows and the playback arithmetic, against the fake server."""

from __future__ import annotations

from pathlib import Path

from quill.core.audiobookshelf import browse, playback
from quill.core.audiobookshelf.address import parse_address
from quill.core.audiobookshelf.client import Credentials
from quill.core.audiobookshelf.progress import PendingProgress, PendingStore
from quill.core.audiobookshelf.servers import SavedServer, ServerStore, save_credentials
from tests.unit.core.audiobookshelf_fake import (
    BOOK_MULTI,
    BOOK_SINGLE,
    LIB_BOOKS,
    PODCAST,
    TOKEN,
    FakeAbs,
)


def _connect(fake: FakeAbs, tmp_path: Path, name: str = "Home") -> SavedServer:
    address = parse_address(f"http://127.0.0.1:{fake.port}")
    assert address is not None
    server = SavedServer.new(name, address, user_name="jeff", plain_http_ok=True)
    ServerStore(tmp_path).put(server)
    save_credentials(server.id, Credentials(TOKEN))
    return server


def _labels(rows: list[browse.AbsNode]) -> list[str]:
    return [row.label for row in rows]


def test_no_server_offers_to_connect(tmp_path: Path) -> None:
    rows = browse.children(browse.ROOT_ID, tmp_path)
    assert [(r.node_id, r.kind) for r in rows] == [(browse.ACTION_CONNECT, browse.ACTION)]
    assert rows[0].label == "Connect an Audiobookshelf Server..."


def test_one_server_shows_its_libraries_directly(abs_server: FakeAbs, tmp_path: Path) -> None:
    _connect(abs_server, tmp_path)
    rows = browse.children(browse.ROOT_ID, tmp_path)
    assert _labels(rows) == ["Audiobooks", "Podcasts", "Audiobookshelf Servers..."]
    assert rows[1].note == "podcasts"


def test_several_servers_get_a_folder_each(abs_server: FakeAbs, tmp_path: Path) -> None:
    _connect(abs_server, tmp_path, "Home")
    cabin = _connect(abs_server, tmp_path, "Cabin")
    ServerStore(tmp_path).mark_sign_in_needed(cabin.id)
    assert _labels(browse.children(browse.ROOT_ID, tmp_path)) == [
        "Home",
        "Cabin, sign-in needed",
        "Audiobookshelf Servers...",
    ]


def test_a_library_then_a_page_then_a_book_then_its_chapters(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    server = _connect(abs_server, tmp_path)
    library = browse.make_id("abslib", server.id, LIB_BOOKS, "book")
    rows = browse.children(library, tmp_path)
    assert _labels(rows) == [
        "Continue Listening",
        "Titles",
        "Authors",
        "Recently Added",
        "Search This Library...",
    ]
    assert rows[1].note == "2 books"
    books = browse.children(rows[1].node_id, tmp_path)
    assert books[0].label.startswith("Middlemarch, by George Eliot, 35 hours 20 minutes")
    chapters = browse.children(books[0].node_id, tmp_path)
    assert chapters[0].label == "Play from the beginning" and chapters[0].kind == browse.PLAY
    assert chapters[1].label == "Chapter 1, Prelude, 6 minutes"
    kind, args = browse.split_id(chapters[2].node_id)
    assert kind == "absplay" and args[1] == BOOK_SINGLE and float(args[3]) == 360.5


def test_paging_says_which_rows_come_next(abs_server: FakeAbs, tmp_path: Path, monkeypatch) -> None:
    server = _connect(abs_server, tmp_path)
    monkeypatch.setattr(browse, "PAGE_SIZE", 1)
    rows = browse.children(
        browse.make_id("abslist", server.id, LIB_BOOKS, browse.SORT_TITLE, "0"), tmp_path
    )
    assert rows[-1].label == "More books, 2 to 2 of 2"


def test_a_server_that_is_down_says_so_and_offers_to_try_again(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    server = _connect(abs_server, tmp_path)
    abs_server.fail_status = 502
    (row,) = browse.children(browse.make_id("absserver", server.id), tmp_path)
    assert row.kind == browse.ACTION and row.label == "Home is not answering. Try Again..."


def test_a_refused_sign_in_offers_sign_in_again(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _connect(abs_server, tmp_path)
    abs_server.token = "rotated"
    (row,) = browse.children(browse.make_id("absserver", server.id), tmp_path)
    assert row.label == "Sign In to Home Again..."
    stored = ServerStore(tmp_path).get(server.id)
    assert stored is not None and stored.sign_in_needed


def test_safe_mode_lists_nothing_and_asks_nothing(abs_server: FakeAbs, tmp_path: Path) -> None:
    _connect(abs_server, tmp_path)
    rows = browse.children(browse.ROOT_ID, tmp_path, safe_mode=True)
    assert _labels(rows) == ["Audiobookshelf is turned off in Safe Mode."]
    assert abs_server.requests == []


def test_waiting_progress_is_offered_at_the_root(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _connect(abs_server, tmp_path)
    PendingStore(tmp_path).add(PendingProgress(server.id, BOOK_SINGLE, "", 1.0, 2.0, False, 1))
    rows = browse.children(browse.ROOT_ID, tmp_path)
    assert "Send Waiting Progress Now, 1 book" in _labels(rows)


def test_podcast_episodes_are_play_rows(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _connect(abs_server, tmp_path)
    (row,) = browse.children(browse.make_id("absshow", server.id, PODCAST), tmp_path)
    assert row.kind == browse.PLAY and row.label.startswith("Episode One")


# -- playback ---------------------------------------------------------------------


def test_a_single_file_book_resumes_with_its_chapters(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _connect(abs_server, tmp_path)
    abs_server.progress[(BOOK_SINGLE, "")] = {"currentTime": 5000.0, "duration": 127200.0}
    play = playback.open_playback(tmp_path, server.id, BOOK_SINGLE)
    assert play.start_position == 5000.0 and not play.is_multi_track
    assert [m.start_ms for m in play.chapter_marks()] == [0, 360500, 4000000]
    assert "token=" not in play.identity_url()
    assert play.engine_url().endswith(f"?token={TOKEN}")
    url = playback.register(play)
    assert playback.active_for(url) is play
    playback.forget(url)
    assert playback.active_for(url) is None


def test_a_multi_file_book_maps_positions_across_tracks(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    server = _connect(abs_server, tmp_path)
    play = playback.open_playback(tmp_path, server.id, BOOK_MULTI, start=450.0)
    assert play.track_index == 1 and play.local_seconds(450.0) == 50.0
    assert play.global_seconds(10_000) == 410.0
    assert play.display_name() == "Title, part 2 of 2"
    assert play.next_track() is None
    play.track_index = 0
    assert play.next_track() is not None and play.track_index == 1


def test_queued_places_are_sent_before_a_session_opens(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _connect(abs_server, tmp_path)
    PendingStore(tmp_path).add(
        PendingProgress(server.id, BOOK_SINGLE, "", 777.0, 127200.0, False, recorded_ms=10)
    )
    play = playback.open_playback(tmp_path, server.id, BOOK_SINGLE)
    assert abs_server.patched and abs_server.patched[0][1]["currentTime"] == 777.0
    assert play.start_position == 777.0  # the session opened at the newer place
    assert PendingStore(tmp_path).count() == 0


def test_the_end_of_a_book_marks_it_finished(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _connect(abs_server, tmp_path)
    play = playback.open_playback(tmp_path, server.id, BOOK_SINGLE)
    play.report(127_190_000, sequence=play.reporter.next_sequence())
    assert abs_server.patched[-1][1]["isFinished"] is True
