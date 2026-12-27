"""Progress back to the server: sync, close, finished, and the offline queue."""

from __future__ import annotations

import socket
from pathlib import Path

import pytest

from quill.core.audiobookshelf.address import parse_address
from quill.core.audiobookshelf.client import Credentials, ServerClient
from quill.core.audiobookshelf.progress import (
    Outcome,
    PendingProgress,
    PendingStore,
    SessionReporter,
    flush_pending,
)
from tests.unit.core.audiobookshelf_fake import (
    BOOK_SINGLE,
    TOKEN,
    FakeAbs,
)


def _client(fake: FakeAbs) -> ServerClient:
    found = parse_address(f"http://127.0.0.1:{fake.port}")
    assert found is not None
    return ServerClient(found, credentials=Credentials(TOKEN))


def _reporter(fake: FakeAbs, tmp_path: Path) -> SessionReporter:
    client = _client(fake)
    session = client.start_session(BOOK_SINGLE)
    return SessionReporter(client, "srv", session, PendingStore(tmp_path), title="Middlemarch")


def test_playing_syncs_the_session_and_stopping_closes_it(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    reporter = _reporter(abs_server, tmp_path)
    assert reporter.report(100.0, sequence=reporter.next_sequence()) is Outcome.SENT
    assert abs_server.synced[-1][1]["currentTime"] == 100.0
    assert abs_server.synced[-1][1]["duration"] == 127200.0
    # A position that has not moved is not news.
    assert reporter.report(100.2, sequence=reporter.next_sequence()) is Outcome.SKIPPED
    assert reporter.report(130.0, sequence=reporter.next_sequence(), closing=True) is Outcome.SENT
    assert abs_server.closed[-1][1]["currentTime"] == 130.0
    # After the close, a further report goes without a session.
    assert reporter.report(150.0, sequence=reporter.next_sequence()) is Outcome.SENT
    assert abs_server.patched[-1][1]["currentTime"] == 150.0


def test_time_listened_never_counts_a_seek(abs_server: FakeAbs, tmp_path: Path) -> None:
    reporter = _reporter(abs_server, tmp_path)
    reporter.report(50000.0, sequence=reporter.next_sequence())
    assert abs_server.synced[-1][1]["timeListened"] <= 1.5


def test_an_older_report_never_follows_a_newer_one(abs_server: FakeAbs, tmp_path: Path) -> None:
    reporter = _reporter(abs_server, tmp_path)
    first, second = reporter.next_sequence(), reporter.next_sequence()
    assert reporter.report(200.0, sequence=second) is Outcome.SENT
    assert reporter.report(100.0, sequence=first) is Outcome.SKIPPED
    assert [body["currentTime"] for _id, body in abs_server.synced] == [200.0]


def test_the_end_marks_the_book_finished(abs_server: FakeAbs, tmp_path: Path) -> None:
    reporter = _reporter(abs_server, tmp_path)
    assert (
        reporter.report(127200.0, sequence=reporter.next_sequence(), finished=True) is Outcome.SENT
    )
    path, body = abs_server.patched[-1]
    assert path == BOOK_SINGLE and body["isFinished"] is True and body["progress"] == 1.0
    assert abs_server.closed  # the session closed too
    assert reporter.finished


def test_a_forgotten_session_falls_back_to_the_progress_patch(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    reporter = _reporter(abs_server, tmp_path)
    abs_server.forget_sessions = True
    assert reporter.report(300.0, sequence=reporter.next_sequence()) is Outcome.SENT
    assert abs_server.patched[-1][1]["currentTime"] == 300.0


def test_an_unreachable_server_queues_the_place_on_disk(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    reporter = _reporter(abs_server, tmp_path)
    abs_server.fail_status = 502
    assert reporter.report(400.0, sequence=reporter.next_sequence()) is Outcome.QUEUED
    assert reporter.report(500.0, sequence=reporter.next_sequence()) is Outcome.QUEUED
    store = PendingStore(tmp_path)
    (only,) = store.load()  # latest per book wins
    assert only.current_time == 500.0 and only.title == "Middlemarch"
    assert TOKEN not in (tmp_path / "audiobookshelf" / "pending_progress.json").read_text()
    abs_server.fail_status = None
    assert flush_pending(_client(abs_server), "srv", store) == 0
    assert abs_server.patched[-1][1]["currentTime"] == 500.0
    assert store.load() == []


def test_a_refused_sign_in_is_queued_and_reported(abs_server: FakeAbs, tmp_path: Path) -> None:
    reporter = _reporter(abs_server, tmp_path)
    abs_server.token = "rotated"
    assert reporter.report(400.0, sequence=reporter.next_sequence()) is Outcome.SIGN_IN_NEEDED
    assert PendingStore(tmp_path).count("srv") == 1


def test_a_queued_place_never_rewinds_a_newer_one_from_the_phone(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    store = PendingStore(tmp_path)
    store.add(PendingProgress("srv", BOOK_SINGLE, "", 400.0, 127200.0, False, recorded_ms=1000))
    abs_server.progress[(BOOK_SINGLE, "")] = {"currentTime": 9000.0, "lastUpdate": 5000}
    assert flush_pending(_client(abs_server), "srv", store) == 0
    assert abs_server.patched == []  # the phone's later place stands
    assert abs_server.progress[(BOOK_SINGLE, "")]["currentTime"] == 9000.0


def test_flushing_stops_at_the_first_unreachable_server(tmp_path: Path) -> None:
    with socket.socket() as spare:
        spare.bind(("127.0.0.1", 0))
        port = spare.getsockname()[1]
    found = parse_address(f"http://127.0.0.1:{port}")
    assert found is not None
    store = PendingStore(tmp_path)
    store.add(PendingProgress("srv", "a", "", 1.0, 2.0, False, recorded_ms=1))
    store.add(PendingProgress("srv", "b", "", 1.0, 2.0, False, recorded_ms=1))
    store.add(PendingProgress("other", "c", "", 1.0, 2.0, False, recorded_ms=1))
    assert flush_pending(ServerClient(found, credentials=Credentials(TOKEN)), "srv", store) == 2
    assert store.count() == 3


def test_safe_mode_reports_nothing_and_queues_nothing(abs_server: FakeAbs, tmp_path: Path) -> None:
    reporter = _reporter(abs_server, tmp_path)
    reporter._client.safe_mode = True  # noqa: SLF001
    before = len(abs_server.requests)
    assert reporter.report(400.0, sequence=reporter.next_sequence()) is Outcome.SKIPPED
    assert len(abs_server.requests) == before
    assert PendingStore(tmp_path).count() == 0


@pytest.mark.parametrize("bad", ["{", '{"pending": "x"}', '{"pending": [{"item_id": 1}]}'])
def test_a_damaged_queue_reads_as_empty(tmp_path: Path, bad: str) -> None:
    folder = tmp_path / "audiobookshelf"
    folder.mkdir()
    (folder / "pending_progress.json").write_text(bad, encoding="utf-8")
    assert PendingStore(tmp_path).load() == []
