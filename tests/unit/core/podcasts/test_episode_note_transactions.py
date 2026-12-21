"""A Cast note edit must start from the last committed note file."""

import json
import multiprocessing
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event

import pytest

from quill.core.podcasts import episode_notes as notes
from quill.core.storage import StoreUnreadableError


@pytest.fixture
def path(tmp_path, monkeypatch):
    p = tmp_path / "notes.json"
    monkeypatch.setattr(notes, "episode_notes_path", lambda: p)
    return p


@pytest.mark.parametrize("operation", ["add", "edit", "delete"])
def test_second_writer_reads_the_first_committed_change(path, monkeypatch, operation):
    old = notes.add_episode_note("s", "old", 2, "old")[0]
    entering = Event()
    second_started = Event()
    first_write = notes.write_json_atomic

    def write(p, raw):
        if not entering.is_set():
            entering.set()
            assert second_started.wait(timeout=5)
            # Give a concurrent unlocked writer a deterministic chance to commit.
            second_finished.wait(timeout=0.08)
        first_write(p, raw)

    monkeypatch.setattr(notes, "write_json_atomic", write)
    # How long the second writer may queue behind the first is the product's
    # choice (0.6 s), not this test's: the first save is held 0.08 s on purpose
    # and then does one real atomic save, which a slow hosted Windows runner
    # stretched past 0.6 s ("Another episode note is still saving", shard 4 on
    # PR #5055, 2026-12-21). Same cure as test_two_local_writers_serialize_*.
    monkeypatch.setattr(notes, "LOCAL_WAIT_SECONDS", 5.0)
    second_finished = Event()

    def second():
        second_started.set()
        if operation == "add":
            notes.add_episode_note("s", "other", 3, "second")
        elif operation == "edit":
            notes.set_episode_level_note("s", "other", "second")
        else:
            notes.delete_episode_note(old.note_id)
        second_finished.set()

    with ThreadPoolExecutor(max_workers=2) as pool:
        task = pool.submit(notes.add_episode_note, "s", "new", 4, "first")
        assert entering.wait(timeout=5)
        pool.submit(second).result(timeout=5)
        task.result(timeout=5)
    texts = {n.text for n in notes.load_episode_notes()}
    assert texts == ({"first"} if operation == "delete" else {"first", "second", "old"})


@pytest.mark.parametrize("bad", [b"{", b"{}", b"null", b"[null]", b"[{}]"])
@pytest.mark.parametrize("operation", ["add", "edit", "delete"])
def test_unreadable_file_survives_each_command(path, bad, operation):
    path.write_bytes(bad)
    with pytest.raises(StoreUnreadableError):
        if operation == "add":
            notes.add_episode_note("s", "e", 3)
        elif operation == "edit":
            notes.set_episode_level_note("s", "e", "new")
        else:
            notes.delete_episode_note("id")
    assert path.read_bytes() == bad


def test_unknown_fields_survive_add_and_edit(path):
    first = notes.add_episode_note("s", "e", 12, "kept")[0]
    original = {**first.to_dict(), "future": 12}
    path.write_text(json.dumps([original]), encoding="utf-8")
    notes.add_episode_note("s", "e", 14, "later")
    notes.set_episode_level_note("s", "e", "summary")
    assert json.loads(path.read_text(encoding="utf-8"))[0] == original


def _add_in_other_app(path, writing, contended, committed):
    """Spawned writer uses only the synthetic test file, even on Windows."""
    notes.episode_notes_path = lambda: path
    write = notes.write_json_atomic

    def pause_before_replace(target, data):
        writing.set()
        assert contended.wait(10)
        write(target, data)

    notes.write_json_atomic = pause_before_replace
    notes.add_episode_note("s", "first", 1, "from Cast")
    committed.set()


def test_two_processes_add_to_the_same_real_store(path, monkeypatch):
    # Pause one real writer before replacement. Require the other to encounter
    # actual OS lock contention before letting the first one commit.
    spawn = multiprocessing.get_context("spawn")
    writing, contended, committed = spawn.Event(), spawn.Event(), spawn.Event()
    other = spawn.Process(target=_add_in_other_app, args=(path, writing, contended, committed))
    exclusive = notes._exclusive

    @contextmanager
    def observe_contention(target):
        try:
            with exclusive(target):
                yield
        except OSError:
            contended.set()
            assert committed.wait(10)
            raise

    monkeypatch.setattr(notes, "_exclusive", observe_contention)
    other.start()
    try:
        assert writing.wait(15)
        notes.add_episode_note("s", "second", 2, "from QUILL")
        assert contended.is_set() and committed.is_set()
    finally:
        contended.set()
        other.join(10)
        if other.is_alive():
            other.terminate()
            other.join(5)
    assert other.exitcode == 0
    assert [note.text for note in notes.load_episode_notes()] == ["from Cast", "from QUILL"]


def test_two_local_writers_serialize_through_a_slow_commit(path, monkeypatch):
    """A local writer should not race the OS lock held by this process."""
    entered, waiting = Event(), Event()
    original = notes.write_json_atomic
    attempted = Event()

    def pause_first(target, raw):
        if not entered.is_set():
            entered.set()
            assert waiting.wait(5)
            # Keep the first commit busy beyond the short OS retry window.
            attempted.wait(0.30)
        original(target, raw)

    def second():
        waiting.set()
        try:
            notes.add_episode_note("s", "b", 2, "second")
        finally:
            attempted.set()

    monkeypatch.setattr(notes, "write_json_atomic", pause_first)
    # The property is that the second writer queues on the in-process lock
    # instead of spending the 0.2 s OS retry budget on our own commit: the 0.3 s
    # hold above proves that. How long it may queue is the product's choice,
    # not this test's, and 0.6 s left a busy Windows runner about 0.3 s for one
    # real atomic save (PR CI on main, 2026-12-17).
    monkeypatch.setattr(notes, "LOCAL_WAIT_SECONDS", 5.0)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(notes.add_episode_note, "s", "a", 1, "first")
        assert entered.wait(5)
        b = pool.submit(second)
        a.result(timeout=5)
        b.result(timeout=5)
    assert [n.text for n in notes.load_episode_notes()] == ["first", "second"]


def test_busy_local_writer_never_falls_back_to_an_unlocked_save(path, monkeypatch):
    from unittest.mock import Mock

    writer = Mock()
    writer.acquire.return_value = False
    monkeypatch.setattr(notes, "_LOCAL_WRITER", writer)
    path.write_bytes(b"[]")
    with pytest.raises(TimeoutError, match="still saving"):
        notes.add_episode_note("s", "e", 1, "pending")
    writer.release.assert_not_called()
    assert path.read_bytes() == b"[]"
