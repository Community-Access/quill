"""Slow actions may outlive Stop's timeout but can never claim another item."""

import threading
from unittest.mock import Mock

import pytest

from quill.core.watch_worker import WatchWorker


@pytest.mark.parametrize("cancel_restart", [False, True])
def test_restart_waits_for_an_inflight_action(monkeypatch, cancel_restart):
    worker = WatchWorker(queue=Mock(), registry=Mock(), profile_lookup=Mock())
    entered = threading.Event()
    release = threading.Event()
    resumed = threading.Event()
    callers = []

    def drain():
        callers.append(threading.current_thread())
        if len(callers) == 1:
            entered.set()
            release.wait(5)
        else:
            resumed.set()
        return False

    monkeypatch.setattr(worker, "drain_once", drain)
    assert worker.start()
    first = worker._thread
    try:
        assert entered.wait(3)
        with monkeypatch.context() as mp:
            mp.setattr(first, "join", lambda timeout: None)
            worker.stop()
            assert worker.start()
            assert not worker.start()
            assert worker._thread is first
            if cancel_restart:
                worker.stop()
        release.set()
        first.join(timeout=3)
        assert not first.is_alive()
        if cancel_restart:
            assert not worker.is_running
            assert len(callers) == 1
        else:
            assert resumed.wait(3)
            assert first not in callers[1:]
            assert all(thread is worker._thread for thread in callers[1:])
    finally:
        release.set()
        worker.stop()
        first.join(timeout=3)
