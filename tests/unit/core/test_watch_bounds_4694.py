"""#4694 row 15: the watch queue bounds its persistence, a scan lists each
folder once, and stopping the pollers never holds the caller."""

from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest

from quill.core import watch_queue as wq
from quill.core import watch_queue_bounds
from quill.core.watch_profiles import WatchManager, WatchProfile, iter_matching_files
from quill.core.watch_queue import STATE_DONE, WatchQueue


def _count_writes(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    writes: list[object] = []
    real = wq.write_json_atomic

    def counting(path: Path, payload: object) -> None:
        writes.append(payload)
        real(path, payload)

    monkeypatch.setattr(wq, "write_json_atomic", counting)
    return writes


def test_claiming_an_item_does_not_rewrite_the_queue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    queue = WatchQueue(storage_path=tmp_path / "q.json")
    queue.enqueue(tmp_path / "a.txt", "p1", "open")
    writes = _count_writes(monkeypatch)
    assert queue.claim_next() is not None
    assert writes == []


def test_a_scan_of_many_new_files_writes_the_queue_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = tmp_path / "q.json"
    queue = WatchQueue(storage_path=store)
    writes = _count_writes(monkeypatch)
    with queue.deferred_saves():
        for index in range(40):
            queue.enqueue(tmp_path / f"{index}.txt", "p1", "open")
        assert writes == []
    assert len(writes) == 1
    assert len(WatchQueue(storage_path=store).items()) == 40


def test_another_threads_write_is_not_held_back_by_a_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    queue = WatchQueue(storage_path=tmp_path / "q.json")
    item = queue.enqueue(tmp_path / "a.txt", "p1", "open")
    assert item is not None and queue.claim_next() is not None
    writes = _count_writes(monkeypatch)
    with queue.deferred_saves():
        worker = threading.Thread(target=queue.mark_done, args=(item.item_id,))
        worker.start()
        worker.join(5)
        assert len(writes) == 1  # the worker's finish was written at once


def test_finished_items_are_pruned_and_still_never_rerun(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(watch_queue_bounds, "MAX_FINISHED_ITEMS", 3)
    store = tmp_path / "q.json"
    queue = WatchQueue(storage_path=store)
    paths = []
    for index in range(6):
        path = tmp_path / f"{index}.txt"
        path.write_text("x", encoding="utf-8")
        paths.append(path)
        item = queue.enqueue(path, "p1", "open")
        assert item is not None and queue.claim_next() is not None
        queue.mark_done(item.item_id)
    kept = WatchQueue(storage_path=store).items()
    assert [Path(i.source_path).name for i in kept] == ["3.txt", "4.txt", "5.txt"]
    assert all(i.state == STATE_DONE for i in kept)
    # The pruned files are remembered by the processed record, not the list.
    assert WatchQueue(storage_path=store).enqueue(paths[0], "p1", "open") is None


def test_a_scan_does_not_stat_each_file_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "sub").mkdir()
    for name in ("a.txt", "sub/b.txt", "c.bin"):
        (tmp_path / name).write_text("x", encoding="utf-8")
    calls: list[Path] = []
    real_stat = Path.stat

    def counting(self: Path, *args: object, **kwargs: object) -> object:
        calls.append(self)
        return real_stat(self, *args, **kwargs)  # type: ignore[arg-type]

    profile = WatchProfile(
        profile_id="p1",
        folder_path=str(tmp_path),
        suffixes=(".txt",),
        min_age_seconds=0.0,
        include_subfolders=True,
    )
    monkeypatch.setattr(Path, "stat", counting)
    found = sorted(p.name for p in iter_matching_files(profile, now=time.time() + 60))
    assert found == ["a.txt", "b.txt"]
    assert not [p for p in calls if p.suffix in (".txt", ".bin")]


def test_stop_returns_while_a_poller_is_mid_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entered = threading.Event()
    release = threading.Event()

    def slow_scan(_profile: WatchProfile) -> list[Path]:
        entered.set()
        release.wait(10)
        return []

    monkeypatch.setattr("quill.core.watch_profiles.iter_matching_files", slow_scan)
    manager = WatchManager(WatchQueue())
    profile = WatchProfile(
        profile_id="p1",
        enabled=True,
        folder_path=str(tmp_path),
        suffixes=(".txt",),
        process_existing=True,
        poll_interval_seconds=2,
    )
    manager.start([profile])
    try:
        assert entered.wait(5)
        started = time.monotonic()
        manager.stop()
        assert time.monotonic() - started < 1.0
        assert manager.is_running is False
    finally:
        release.set()
