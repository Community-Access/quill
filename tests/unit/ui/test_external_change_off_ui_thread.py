"""QUILL's watcher tick looks at the disk off the UI thread (#4713 row 9).

The tick used to stat (and, on a change, read) the file on the UI thread once a
second. On a share that has gone away that froze the window, which a screen
reader reports as nothing at all. The tick now starts the look on a worker and
returns; the result comes back through ``wx.CallAfter`` and is dropped when the
document moved on while the look was out.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

import pytest

from quill.core.document import Document
from quill.core.external_change import DiskPoll, ExternalChangeWatcher, FileSnapshot
from quill.core.settings import Settings
from quill.ui.main_frame_external_change import ExternalChangeMixin


class _Queue:
    """A stand-in ``wx``: ``CallAfter`` queues, and the test runs the queue."""

    def __init__(self) -> None:
        self.calls: list[tuple[Any, tuple[Any, ...]]] = []
        self.arrived = threading.Event()

    def CallAfter(self, fn: Any, *args: Any) -> None:  # noqa: N802 - wx's name
        self.calls.append((fn, args))
        self.arrived.set()

    def run(self) -> None:
        calls, self.calls = self.calls, []
        for fn, args in calls:
            fn(*args)


class _Gate:
    """A ``poll_disk`` that blocks like a dead share until the test lets go."""

    def __init__(self, result: DiskPoll) -> None:
        self.result = result
        self.release = threading.Event()
        self.entered = threading.Event()
        self.threads: list[int] = []

    def __call__(self, *_args: Any) -> DiskPoll:
        self.threads.append(threading.get_ident())
        self.entered.set()
        self.release.wait(5)
        return self.result


class _Host(ExternalChangeMixin):
    def __init__(self, path: Path) -> None:
        self.settings = Settings()
        self.settings.external_change_always_reload = [path.suffix]
        self.document = Document(text="mine", path=path)
        self.document.modified = False
        self.frame = None
        self._wx = _Queue()
        self._external_change_watcher = ExternalChangeWatcher(path)
        self.done: list[str] = []
        self.said: list[str] = []

    def _reload_from_disk_preserving_cursor(self) -> bool:
        self.done.append("reload")
        return True

    def _announce(self, text: str) -> None:
        self.said.append(text)


@pytest.fixture
def modal(monkeypatch: pytest.MonkeyPatch) -> dict[str, bool]:
    state = {"open": False}
    monkeypatch.setattr(
        "quill.ui.external_change_timer.modal_window_open", lambda _w: state["open"]
    )
    return state


def _changed(path: Path) -> DiskPoll:
    path.write_bytes(b"theirs, longer")
    os.utime(path, ns=(2_000_000_000, 2_000_000_000))
    return DiskPoll("modified", FileSnapshot.of(path))


@pytest.fixture
def host(tmp_path: Path) -> _Host:
    path = tmp_path / "build.md"
    path.write_bytes(b"mine")
    os.utime(path, ns=(1_000_000_000, 1_000_000_000))
    return _Host(path)


@pytest.fixture
def gate(host: _Host, monkeypatch: pytest.MonkeyPatch) -> _Gate:
    gate = _Gate(_changed(host.document.path))
    monkeypatch.setattr("quill.ui.main_frame_external_change.poll_disk", gate)
    return gate


def test_the_tick_returns_while_the_disk_is_still_answering(
    host: _Host, gate: _Gate, modal: dict[str, bool]
) -> None:
    host._tick_external_change()  # returns although the look is blocked
    assert gate.entered.wait(5)
    assert gate.threads != [threading.get_ident()]
    assert host.done == []

    host._tick_external_change()  # a second tick starts no second look
    gate.release.set()
    assert host._wx.arrived.wait(5)
    assert len(gate.threads) == 1

    host._wx.run()
    assert host.done == ["reload"]
    assert len(host.said) == 1


def test_a_look_that_comes_back_after_a_save_is_dropped(
    host: _Host, gate: _Gate, modal: dict[str, bool]
) -> None:
    host._tick_external_change()
    assert gate.entered.wait(5)
    # The editor saved while the look was out: the baseline is now that save.
    host._external_change_watcher.prime(FileSnapshot.of(host.document.path))
    gate.release.set()
    assert host._wx.arrived.wait(5)
    host._wx.run()

    assert host.done == []
    assert host.said == []


def test_a_look_that_comes_back_under_a_dialog_waits_for_the_next_tick(
    host: _Host, gate: _Gate, modal: dict[str, bool]
) -> None:
    baseline = host._external_change_watcher.last

    host._tick_external_change()
    assert gate.entered.wait(5)
    modal["open"] = True
    gate.release.set()
    assert host._wx.arrived.wait(5)
    host._wx.run()

    assert host.done == []
    # Nothing was adopted, so the change is still there to be found.
    assert host._external_change_watcher.last is baseline


def test_a_look_that_comes_back_after_the_tab_closed_touches_nothing(
    host: _Host, gate: _Gate, modal: dict[str, bool]
) -> None:
    host._tick_external_change()
    assert gate.entered.wait(5)
    host._external_change_watcher = None
    gate.release.set()
    assert host._wx.arrived.wait(5)
    host._wx.run()

    assert host.done == []
