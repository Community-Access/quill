"""Tests for the durable watch processing queue (WATCH-3)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from quill.core.watch_queue import (
    STATE_DONE,
    STATE_FAILED,
    STATE_PROCESSING,
    STATE_QUEUED,
    STATE_SKIPPED,
    QueueItem,
    WatchQueue,
)


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_enqueue_assigns_state_and_returns_item(tmp_path: Path) -> None:
    queue = WatchQueue()
    item = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    assert item is not None
    assert item.state == STATE_QUEUED
    assert queue.pending_count() == 1


def test_prime_counts_unique_files_and_suppresses_enqueue(tmp_path: Path) -> None:
    queue = WatchQueue()
    a, b = tmp_path / "a.txt", tmp_path / "b.txt"
    queue.prime(a)
    queue.prime(b)
    queue.prime(a)  # a repeat is not double-counted
    assert queue.primed_count() == 2
    # A primed file is treated as already-known, so enqueue is a no-op.
    assert queue.enqueue(a, "p1", "open") is None
    assert queue.pending_count() == 0


def test_enqueue_deduplicates_same_source(tmp_path: Path) -> None:
    queue = WatchQueue()
    source = tmp_path / "a.txt"
    first = queue.enqueue(source, "p1", "open")
    second = queue.enqueue(source, "p2", "move")
    assert first is not None
    assert second is None
    assert len(queue.items()) == 1


def test_claim_next_transitions_to_processing(tmp_path: Path) -> None:
    queue = WatchQueue()
    queue.enqueue(tmp_path / "a.txt", "p1", "open")
    claimed = queue.claim_next()
    assert claimed is not None
    assert claimed.state == STATE_PROCESSING
    assert claimed.attempts == 1
    # Nothing else is runnable now.
    assert queue.claim_next() is None


def test_claim_next_respects_global_pause(tmp_path: Path) -> None:
    queue = WatchQueue()
    queue.enqueue(tmp_path / "a.txt", "p1", "open")
    queue.pause()
    assert queue.claim_next() is None
    queue.resume()
    assert queue.claim_next() is not None


def test_claim_next_respects_profile_pause(tmp_path: Path) -> None:
    queue = WatchQueue()
    queue.enqueue(tmp_path / "a.txt", "p1", "open")
    queue.enqueue(tmp_path / "b.txt", "p2", "open")
    queue.pause_profile("p1")
    claimed = queue.claim_next()
    assert claimed is not None
    assert claimed.profile_id == "p2"


def test_mark_done_is_terminal(tmp_path: Path) -> None:
    queue = WatchQueue()
    item = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    assert item is not None
    queue.claim_next()
    queue.mark_done(item.item_id, "ok")
    assert queue.get(item.item_id).state == STATE_DONE


def test_mark_failed_retries_with_backoff_then_fails() -> None:
    clock = _Clock()
    queue = WatchQueue(max_attempts=2, base_backoff_seconds=10.0, clock=clock)
    item = queue.enqueue(Path("a.txt"), "p1", "open")
    assert item is not None

    first = queue.claim_next()
    assert first is not None and first.attempts == 1
    queue.mark_failed(item.item_id, "boom")
    requeued = queue.get(item.item_id)
    assert requeued.state == STATE_QUEUED
    # Backoff window not elapsed -> not yet claimable.
    assert queue.claim_next() is None

    clock.advance(11.0)
    second = queue.claim_next()
    assert second is not None and second.attempts == 2
    queue.mark_failed(item.item_id, "boom again")
    assert queue.get(item.item_id).state == STATE_FAILED


def test_manual_retry_requeues_failed_item() -> None:
    queue = WatchQueue(max_attempts=1)
    item = queue.enqueue(Path("a.txt"), "p1", "open")
    assert item is not None
    queue.claim_next()
    queue.mark_failed(item.item_id, "boom")
    assert queue.get(item.item_id).state == STATE_FAILED
    assert queue.retry(item.item_id) is True
    assert queue.get(item.item_id).state == STATE_QUEUED


def test_retry_rejects_non_failed_item(tmp_path: Path) -> None:
    queue = WatchQueue()
    item = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    assert item is not None
    assert queue.retry(item.item_id) is False


def test_clear_finished_removes_only_terminal(tmp_path: Path) -> None:
    queue = WatchQueue()
    a = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    b = queue.enqueue(tmp_path / "b.txt", "p1", "open")
    assert a is not None and b is not None
    queue.claim_next()
    queue.mark_done(a.item_id)
    removed = queue.clear_finished()
    assert removed == 1
    remaining = {item.item_id for item in queue.items()}
    assert remaining == {b.item_id}


def _process(queue: WatchQueue, source: Path) -> None:
    item = queue.enqueue(source, "p1", "open")
    assert item is not None
    claimed = queue.claim_next()
    assert claimed is not None and claimed.item_id == item.item_id
    queue.mark_done(item.item_id)


def _rewrite(source: Path, text: str) -> None:
    """Change *source* so its size and modification time both differ."""
    import os

    before = source.stat().st_mtime_ns
    source.write_text(text, encoding="utf-8")
    os.utime(source, ns=(before + 5_000_000_000, before + 5_000_000_000))


def test_clear_finished_does_not_forget_processed_files(tmp_path: Path) -> None:
    """#3116: Clear Finished tidies the list; it must not re-run every action."""
    queue = WatchQueue()
    source = tmp_path / "a.txt"
    source.write_text("one", encoding="utf-8")
    _process(queue, source)
    assert queue.clear_finished() == 1
    assert queue.enqueue(source, "p1", "open") is None
    assert queue.items() == []


def test_processed_record_survives_a_restart(tmp_path: Path) -> None:
    """#3116: a done file is not re-queued after the app restarts."""
    store = tmp_path / "queue.json"
    source = tmp_path / "a.txt"
    source.write_text("one", encoding="utf-8")
    _process(WatchQueue(storage_path=store), source)

    reloaded = WatchQueue(storage_path=store)
    assert reloaded.enqueue(source, "p1", "open") is None
    reloaded.clear_finished()
    again = WatchQueue(storage_path=store)
    assert again.enqueue(source, "p1", "open") is None


def test_a_changed_file_is_processed_again(tmp_path: Path) -> None:
    """#3116: the record is path + size + mtime, so a replaced file is new work."""
    store = tmp_path / "queue.json"
    queue = WatchQueue(storage_path=store)
    source = tmp_path / "scan.pdf"
    source.write_text("one", encoding="utf-8")
    _process(queue, source)
    _rewrite(source, "a different scan")
    assert queue.enqueue(source, "p1", "open") is not None
    # And across a restart too.
    queue2 = WatchQueue(storage_path=tmp_path / "q2.json")
    _process(queue2, source)
    _rewrite(source, "a third, longer scan")
    assert WatchQueue(storage_path=tmp_path / "q2.json").enqueue(source, "p1", "open") is not None


def test_prime_ignores_a_file_until_it_changes(tmp_path: Path) -> None:
    queue = WatchQueue()
    source = tmp_path / "a.txt"
    source.write_text("one", encoding="utf-8")
    queue.prime(source)
    assert queue.enqueue(source, "p1", "open") is None
    _rewrite(source, "changed")
    assert queue.enqueue(source, "p1", "open") is not None


def test_version_one_file_done_items_are_not_rerun(tmp_path: Path) -> None:
    """A queue written before the processed record existed still remembers its done files."""
    import json

    source = tmp_path / "a.txt"
    source.write_text("one", encoding="utf-8")
    store = tmp_path / "queue.json"
    store.write_text(
        json.dumps({
            "schema_version": 1,
            "items": [
                {
                    "item_id": "x",
                    "source_path": str(source.resolve()),
                    "profile_id": "p1",
                    "action_id": "open",
                    "state": "done",
                }
            ],
        }),
        encoding="utf-8",
    )
    queue = WatchQueue(storage_path=store)
    queue.clear_finished()
    assert queue.enqueue(source, "p1", "open") is None


def test_counts_reports_each_state(tmp_path: Path) -> None:
    queue = WatchQueue()
    a = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    queue.enqueue(tmp_path / "b.txt", "p1", "open")
    assert a is not None
    queue.claim_next()
    queue.mark_done(a.item_id)
    counts = queue.counts()
    assert counts[STATE_DONE] == 1
    assert counts[STATE_QUEUED] == 1


def test_listener_receives_events(tmp_path: Path) -> None:
    events: list[str] = []
    queue = WatchQueue(listener=lambda name, _item: events.append(name))
    item = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    assert item is not None
    queue.claim_next()
    queue.mark_done(item.item_id)
    assert "enqueued" in events
    assert "claimed" in events
    assert STATE_DONE in events


def test_bad_listener_does_not_break_queue(tmp_path: Path) -> None:
    def boom(_name: str, _item: QueueItem | None) -> None:
        raise RuntimeError("listener boom")

    queue = WatchQueue(listener=boom)
    item = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    assert item is not None  # enqueue succeeded despite listener crash


def test_persistence_round_trip(tmp_path: Path) -> None:
    store = tmp_path / "queue.json"
    queue = WatchQueue(storage_path=store)
    a = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    b = queue.enqueue(tmp_path / "b.txt", "p1", "open")
    assert a is not None and b is not None
    queue.claim_next()
    queue.mark_done(a.item_id)

    reloaded = WatchQueue(storage_path=store)
    states = {item.source_path: item.state for item in reloaded.items()}
    assert states[str((tmp_path / "a.txt").resolve())] == STATE_DONE
    assert states[str((tmp_path / "b.txt").resolve())] == STATE_QUEUED


def test_processing_item_is_requeued_on_reload(tmp_path: Path) -> None:
    store = tmp_path / "queue.json"
    queue = WatchQueue(storage_path=store)
    item = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    assert item is not None
    claimed = queue.claim_next()
    assert claimed is not None and claimed.state == STATE_PROCESSING

    reloaded = WatchQueue(storage_path=store)
    recovered = reloaded.items()[0]
    assert recovered.state == STATE_QUEUED


def test_from_dict_coerces_unknown_state_to_queued() -> None:
    item = QueueItem.from_dict({"item_id": "x", "state": "bogus", "source_path": "a"})
    assert item.state == STATE_QUEUED


def test_skipped_is_terminal_and_clearable(tmp_path: Path) -> None:
    queue = WatchQueue()
    item = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    assert item is not None
    queue.claim_next()
    queue.mark_skipped(item.item_id, "feature off")
    assert queue.get(item.item_id).state == STATE_SKIPPED
    assert queue.clear_finished() == 1


def test_prime_of_own_output_is_not_counted_as_an_ignored_existing_file(tmp_path: Path) -> None:
    queue = WatchQueue()
    output = tmp_path / "a (2).txt"
    output.write_text("copy", encoding="utf-8")
    queue.prime(output, count=False)
    assert queue.primed_count() == 0
    assert queue.enqueue(output, "p1", "copy") is None


class _RemovingLock:
    """An RLock stand-in that runs a hook after every release: the gap in
    which another worker can change the queue before an event is emitted."""

    def __init__(self) -> None:
        import threading

        self._inner = threading.RLock()
        self.after_release: Callable[[], None] | None = None

    def __enter__(self) -> _RemovingLock:
        self._inner.__enter__()
        return self

    def __exit__(self, *exc: object) -> None:
        self._inner.__exit__(*exc)
        if self.after_release is not None:
            self.after_release()


@pytest.mark.parametrize(
    ("finish", "written_state", "event"),
    [
        (lambda q, i: q.mark_done(i), STATE_DONE, STATE_DONE),
        (lambda q, i: q.mark_skipped(i), STATE_SKIPPED, STATE_SKIPPED),
        (lambda q, i: q.mark_failed(i, "boom"), STATE_FAILED, "failed"),
        (lambda q, i: q.retry(i), STATE_QUEUED, "retry"),
    ],
)
def test_an_item_removed_right_after_it_is_written_does_not_break_the_event(
    finish: Callable[[WatchQueue, str], object], written_state: str, event: str
) -> None:
    # #3123: the finishing calls re-read self._items[item_id] after releasing
    # the lock, so another worker removing the item in that gap raised KeyError.
    events: list[tuple[str, QueueItem | None]] = []
    queue = WatchQueue(max_attempts=1, listener=lambda name, item: events.append((name, item)))
    item = queue.enqueue(Path("a.txt"), "p1", "open")
    assert item is not None
    queue.claim_next()
    if event == "retry":
        queue.mark_failed(item.item_id, "first")
    lock = _RemovingLock()
    queue._lock = lock  # type: ignore[assignment]

    def remove_once_written() -> None:
        current = queue._items.get(item.item_id)
        if current is not None and current.state == written_state:
            queue._items.pop(item.item_id)

    lock.after_release = remove_once_written
    finish(queue, item.item_id)

    name, emitted = events[-1]
    assert name == event
    assert emitted is not None and emitted.state == written_state


@pytest.mark.parametrize("bad", ["inf", "-inf", "nan", float("inf"), float("nan"), "1e400"])
def test_non_finite_times_and_counts_load_as_defaults(bad: object) -> None:
    # #3123: int(inf) raised OverflowError, and an infinite not_before parked
    # an item forever; a corrupt queue file must still load.
    item = QueueItem.from_dict({
        "item_id": "x",
        "attempts": bad,
        "not_before": bad,
        "created_at": bad,
    })
    assert item.attempts == 0
    assert item.not_before == 0.0
    assert item.created_at == 0.0


def test_non_finite_profile_numbers_load_as_defaults() -> None:
    from quill.core.watch_profiles import WatchProfile

    profile = WatchProfile.from_dict({
        "profile_id": "p",
        "min_size_bytes": float("inf"),
        "min_age_seconds": "nan",
    })
    default = WatchProfile.from_dict({"profile_id": "p"})
    assert profile.min_size_bytes == default.min_size_bytes
    assert profile.min_age_seconds == default.min_age_seconds
