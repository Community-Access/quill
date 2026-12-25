"""The watcher's look at the disk is taken off the caller's thread (#4713 row 9).

A stat of a file on a share that has gone away can block for many seconds, and
both editors' watchers tick on the UI thread. ``DiskLook`` runs one look at a
time on a worker, and ``ExternalChangeWatcher.adopt`` takes the result back.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path

from quill.core.external_change import (
    CHANGE_MODIFIED,
    CHANGE_NONE,
    DiskLook,
    ExternalChangeWatcher,
    poll_disk,
)


def test_a_look_runs_on_another_thread_and_delivers_its_result() -> None:
    look = DiskLook()
    delivered = threading.Event()
    seen: dict[str, object] = {}

    def slow_look() -> str:
        seen["thread"] = threading.get_ident()
        return "found"

    def deliver(result: str) -> None:
        seen["result"] = result
        delivered.set()

    assert look.start(slow_look, deliver) is True
    assert delivered.wait(5)
    assert seen["result"] == "found"
    assert seen["thread"] != threading.get_ident()
    assert look.in_flight is False


def test_a_share_that_never_answers_holds_one_look_not_one_per_tick() -> None:
    look = DiskLook()
    release = threading.Event()
    started = threading.Event()
    delivered: list[str] = []
    done = threading.Event()

    def hung_look() -> str:
        started.set()
        release.wait(5)
        return "late"

    def deliver(result: str) -> None:
        delivered.append(result)
        done.set()

    assert look.start(hung_look, deliver) is True
    assert started.wait(5)
    # The caller was not held, and the next ticks start nothing more.
    assert look.in_flight is True
    assert look.start(hung_look, deliver) is False
    assert look.start(hung_look, deliver) is False
    release.set()
    assert done.wait(5)
    assert delivered == ["late"]
    assert look.start(lambda: "again", deliver) is True


def test_a_look_that_raises_delivers_nothing_and_frees_the_next() -> None:
    look = DiskLook()
    delivered: list[str] = []
    ran = threading.Event()

    def broken() -> str:
        ran.set()
        raise OSError("the share went away")

    assert look.start(broken, delivered.append) is True
    assert ran.wait(5)
    for _ in range(500):
        if not look.in_flight:
            break
        threading.Event().wait(0.01)
    assert look.in_flight is False
    assert delivered == []


def test_adopting_a_look_taken_elsewhere_reports_the_change_once(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    path.write_bytes(b"one")
    os.utime(path, ns=(1_000_000_000, 1_000_000_000))
    watcher = ExternalChangeWatcher(path)
    path.write_bytes(b"two!")
    os.utime(path, ns=(2_000_000_000, 2_000_000_000))

    result = poll_disk(watcher.path, watcher.last)  # what the worker does
    assert watcher.adopt(result) == CHANGE_MODIFIED
    assert watcher.poll() == CHANGE_NONE
