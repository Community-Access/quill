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
