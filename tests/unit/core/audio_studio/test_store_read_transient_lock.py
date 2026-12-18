"""QUILL Studio stores ride out a momentary Windows lock on read, as saves do.

A scanner or backup agent can hold a file it just watched being replaced.
Writes already retry that (storage._atomic_replace); the readers gave up at
once and read the store as empty. For per-book settings that is data loss,
not just a slow read: the next volume change saved a store holding one book
over the file that held them all. It was also the intermittent "reload reads
-1" failure in the Studio settings tests on Windows CI runners.
"""

from __future__ import annotations

import errno
from pathlib import Path

import pytest

from quill.core import storage
from quill.core.audio_studio import book_prefs, history, library, play_queue, sleep_timer


@pytest.fixture
def held_once(monkeypatch: pytest.MonkeyPatch):
    """Make the first two reads of the named file fail as a sharing violation."""
    real = Path.read_text
    state = {"name": "", "left": 0}

    def flaky(self: Path, *args, **kwargs):
        if self.name == state["name"] and state["left"] > 0:
            state["left"] -= 1
            raise PermissionError(errno.EACCES, "The process cannot access the file")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", flaky)

    def arm(name: str) -> dict:
        state["name"] = name
        state["left"] = 2
        return state

    return arm


def _book_prefs(data_dir: Path):
    store = book_prefs.BookPrefsStore()
    book_prefs.set_volume(store, "C:/books/a.m4b", 55)
    book_prefs.set_muted(store, "C:/books/b.m4b", True)
    book_prefs.save_prefs(data_dir, store)
    loaded = book_prefs.load_prefs(data_dir)
    return (
        book_prefs.get_prefs(loaded, "C:/books/a.m4b").volume_percent,
        book_prefs.get_prefs(loaded, "C:/books/b.m4b").muted,
    ) == (55, True)


def _history(data_dir: Path):
    saved = history.AudioStudioHistory(resume_on_launch=True)
    history.save_history(data_dir, saved)
    return history.load_history(data_dir).resume_on_launch is True


def _library(data_dir: Path):
    state = library.LibraryState()
    library.add_book(state, "C:/books/a.m4b", "A", now=1.0)
    library.save_library(data_dir, state)
    return [b.path for b in library.load_library(data_dir).books] == ["C:/books/a.m4b"]


def _queue(data_dir: Path):
    queue = play_queue.PlayQueue()
    play_queue.add(queue, play_queue.QueueEntry(path="C:/books/a.m4b", title="A"))
    play_queue.save_queue(data_dir, queue)
    return [e.path for e in play_queue.load_queue(data_dir).entries] == ["C:/books/a.m4b"]


def _sleep(data_dir: Path):
    sleep_timer.save_sleep_setting(
        data_dir, sleep_timer.SleepTimerSetting(enabled=True, delay_minutes=12.0)
    )
    loaded = sleep_timer.load_sleep_setting(data_dir)
    return (loaded.enabled, loaded.delay_minutes) == (True, 12.0)


@pytest.mark.parametrize(
    ("round_trip", "file_name"),
    [
        (lambda d: _book_prefs(d), book_prefs._FILE_NAME),
        (lambda d: _history(d), history._store_path(Path(".")).name),
        (lambda d: _library(d), library._store_path(Path(".")).name),
        (lambda d: _queue(d), play_queue._store_path(Path(".")).name),
        (lambda d: _sleep(d), sleep_timer._store_path(Path(".")).name),
    ],
    ids=["book_prefs", "history", "library", "play_queue", "sleep_timer"],
)
def test_a_momentary_lock_on_read_does_not_read_as_empty(
    tmp_path: Path, held_once, round_trip, file_name: str
) -> None:
    state = held_once(file_name)
    assert round_trip(tmp_path)
    assert state["left"] == 0, "the read never met the lock it was meant to ride out"


def test_saving_after_a_momentary_lock_keeps_every_other_book(tmp_path: Path, held_once) -> None:
    store = book_prefs.BookPrefsStore()
    for index in range(3):
        book_prefs.set_volume(store, f"C:/books/{index}.m4b", 10 + index)
    book_prefs.save_prefs(tmp_path, store)

    held_once(book_prefs._FILE_NAME)
    reopened = book_prefs.load_prefs(tmp_path)  # Studio's launch read
    book_prefs.set_volume(reopened, "C:/books/new.m4b", 70)
    book_prefs.save_prefs(tmp_path, reopened)

    final = book_prefs.load_prefs(tmp_path)
    assert {path: p.volume_percent for path, p in final.entries.items()} == {
        "C:/books/0.m4b": 10,
        "C:/books/1.m4b": 11,
        "C:/books/2.m4b": 12,
        "C:/books/new.m4b": 70,
    }


def test_a_missing_file_is_not_retried(tmp_path: Path, monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr(storage.time, "sleep", sleeps.append)
    with pytest.raises(FileNotFoundError):
        storage.read_text_retrying(tmp_path / "absent.json")
    assert sleeps == []
    assert book_prefs.load_prefs(tmp_path).entries == {}
