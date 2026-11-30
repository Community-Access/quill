"""#2722: a reader capture that ended on its own is restarted, with backoff."""

from __future__ import annotations

import threading
from types import SimpleNamespace

from quill.platform.windows import process_loopback as pl


def _dead_thread() -> threading.Thread:
    thread = threading.Thread(target=lambda: None)
    thread.start()
    thread.join()
    return thread


def _spawner(made: list[tuple[int, str]], *, dead: bool):  # type: ignore[no-untyped-def]
    def spawn(pid: int, name: str, stop: threading.Event) -> threading.Thread:
        made.append((pid, name))
        if dead:
            return _dead_thread()
        thread = threading.Thread(target=stop.wait, daemon=True)
        thread.start()
        return thread

    return spawn


def test_dead_capture_thread_is_restarted_after_backoff() -> None:
    running: dict = {}
    backoff: dict = {}
    made: list[tuple[int, str]] = []
    spawn = _spawner(made, dead=True)
    pl._scan_step(running, backoff, {7: "jfw.exe"}, spawn, 100.0)
    assert made == [(7, "jfw.exe")]
    # The thread ended by itself: the next scan notices and waits out a backoff.
    pl._scan_step(running, backoff, {7: "jfw.exe"}, spawn, 105.0)
    assert len(made) == 1
    # Once the backoff has passed it is started again.
    pl._scan_step(running, backoff, {7: "jfw.exe"}, spawn, 105.0 + pl._MAX_BACKOFF_S + 1)
    assert len(made) == 2


def test_live_capture_is_not_restarted_and_a_departed_reader_is_stopped() -> None:
    running: dict = {}
    backoff: dict = {}
    made: list[tuple[int, str]] = []
    spawn = _spawner(made, dead=False)
    pl._scan_step(running, backoff, {7: "nvda.exe"}, spawn, 0.0)
    pl._scan_step(running, backoff, {7: "nvda.exe"}, spawn, 10.0)
    assert len(made) == 1
    stop = running[7][0]
    pl._scan_step(running, backoff, {}, spawn, 20.0)
    assert stop.is_set()
    assert running == {}


def test_gate_active_follows_live_captures() -> None:
    gate = SimpleNamespace(active=False)
    pl._live_changed(gate, +1)
    pl._live_changed(gate, +1)
    assert gate.active is True
    pl._live_changed(gate, -1)
    assert gate.active is True
    pl._live_changed(gate, -1)
    assert gate.active is False
