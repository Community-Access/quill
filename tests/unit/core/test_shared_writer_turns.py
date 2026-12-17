"""Contention between local callers must not degrade to polling or unlocked writes."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event, current_thread

import pytest

from quill.core import app_features, diagnostics, file_lock, storage
from quill.core.lineups import ops
from quill.core.lineups.store import LineupStore


@pytest.mark.parametrize("store", ["lineups", "settings", "diagnostics"])
def test_waiting_writer_gets_the_next_edit_before_a_repeat_save(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, store: str
) -> None:
    writing, queued = Event(), Event()
    writes: list[str] = []
    owner = current_thread()
    original = storage.write_json_atomic
    history = tmp_path / "events.json"
    monkeypatch.setattr(diagnostics, "diagnostic_events_path", lambda: history)

    class Ticket(Event):
        def wait(self, timeout: float | None = None) -> bool:
            if not self.is_set():
                queued.set()
            return super().wait(timeout)

    def write(path, data):
        writes.append("cast" if current_thread() is owner else "radio")
        if len(writes) == 1:
            writing.set()
            assert queued.wait(5)
        original(path, data)

    def save(app: str, name: str) -> None:
        if store == "lineups":
            LineupStore(tmp_path).update(ops.create_lineup(name))
        elif store == "settings":
            app_features.save_app_features(
                tmp_path, app_features.AppFeatureSettings(app, {"tools"})
            )
        else:
            diagnostics.record_diagnostic_event("command", name)

    def other_app() -> None:
        assert writing.wait(5)
        save("radio", "Second")

    # Observe an actual waiter, without relying on which thread the OS schedules first.
    monkeypatch.setattr(file_lock, "Event", Ticket)
    monkeypatch.setattr(storage, "write_json_atomic", write)
    monkeypatch.setattr(diagnostics, "write_json_atomic", write)
    with ThreadPoolExecutor(max_workers=1) as pool:
        second = pool.submit(other_app)
        save("cast", "First")
        save("cast", "Third")
        second.result(timeout=5)

    assert writes == ["cast", "radio", "cast"]
    if store == "lineups":
        assert {item.name for item in LineupStore(tmp_path).load().lineups} == {
            "First",
            "Second",
            "Third",
        }
    elif store == "settings":
        for app in ("cast", "radio"):
            assert "tools" in app_features.load_app_features(tmp_path, app).disabled
    else:
        assert [e.name for e in diagnostics.load_diagnostic_events()] == [
            "First",
            "Second",
            "Third",
        ]


def test_expired_waiter_and_failed_edit_release_their_turns(tmp_path: Path) -> None:
    path = tmp_path / "one"
    with pytest.raises(ValueError, match="edit refused"):
        with file_lock.local_write_turn(path, timeout_s=0):
            with pytest.raises(TimeoutError):
                with file_lock.local_write_turn(tmp_path / "folder" / ".." / "one", timeout_s=0):
                    pytest.fail("an alternate spelling bypassed the queue")
            with file_lock.local_write_turn(tmp_path / "two", timeout_s=0):
                raise ValueError("edit refused")
    with file_lock.local_write_turn(path, timeout_s=0) as remaining:
        assert remaining == 0
    assert path not in file_lock._turns


def test_busy_diagnostic_log_never_replaces_another_writers_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    history = tmp_path / "events.json"
    monkeypatch.setattr(diagnostics, "diagnostic_events_path", lambda: history)
    diagnostics.record_diagnostic_event("command", "before")
    before = history.read_bytes()
    with file_lock.guarded_write(history, require_lock=True):
        diagnostics.record_diagnostic_event("command", "busy")
        assert history.read_bytes() == before
    assert "could not be locked" in caplog.text
    diagnostics.record_diagnostic_event("command", "after")
    assert [e.name for e in diagnostics.load_diagnostic_events()] == ["before", "after"]


def test_the_local_queue_and_file_lock_share_one_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from contextlib import nullcontext
    from types import SimpleNamespace
    from unittest.mock import Mock

    # Spend three quarters of a second locally before the cross-process attempt.
    ticks = iter([2.0, 2.0, 2.75])
    lock = Mock(return_value=nullcontext())
    monkeypatch.setattr(file_lock, "time", SimpleNamespace(monotonic=lambda: next(ticks)))
    monkeypatch.setattr(file_lock, "guarded_write", lock)
    path = tmp_path / "shared.json"
    with file_lock.serialized_write(path, timeout_s=1.0, stale_after_s=60):
        lock.assert_called_once_with(path, timeout_s=0.25, stale_after_s=60, require_lock=True)


def test_refused_diagnostic_lock_preserves_history_and_allows_the_next_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    history = tmp_path / "events.json"
    monkeypatch.setattr(diagnostics, "diagnostic_events_path", lambda: history)
    diagnostics.record_diagnostic_event("command", "before")
    before = history.read_bytes()

    def refuse(_handle):
        raise PermissionError("busy")

    with monkeypatch.context() as patch:
        patch.setattr(file_lock, "_try_lock", refuse)
        diagnostics.record_diagnostic_event("command", "refused")
        assert history.read_bytes() == before
    diagnostics.record_diagnostic_event("command", "after")
    assert [e.name for e in diagnostics.load_diagnostic_events()] == ["before", "after"]
