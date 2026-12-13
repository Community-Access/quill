"""Cross-process ownership of the shared read/modify/write lock (#3040)."""

from __future__ import annotations

import multiprocessing
import os
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest

from quill.core.file_lock import guarded_write
from quill.core.podcasts import stats
from quill.core.radio import wake_timer


def _die_holding(path: Path) -> None:
    # A separate, spawned worker exits without running the context manager's
    # finally. Its lock must be recoverable without trusting wall-clock time.
    with guarded_write(path, require_lock=True):
        os._exit(0)


def test_crashed_owner_recovers_immediately_even_for_default_callers(tmp_path: Path, caplog):
    target = tmp_path / "state"
    child = multiprocessing.get_context("spawn").Process(target=_die_holding, args=(target,))
    child.start()
    child.join(timeout=15)
    assert child.exitcode == 0
    marker = tmp_path / "state.lock"
    assert marker.exists()
    with guarded_write(target, timeout_s=0):
        assert marker.exists()
    assert not marker.exists()
    assert "writing anyway" not in caplog.text


def _try_write_in_child(target: Path) -> bool:
    try:
        with guarded_write(target, timeout_s=0, stale_after_s=1, require_lock=True):
            target.write_bytes(b"new")
            return True
    except TimeoutError:
        return False


def test_another_process_cannot_bypass_the_owner_even_if_marker_disappears(tmp_path: Path):
    target = tmp_path / "state"
    target.write_bytes(b"old")
    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=1, mp_context=context) as pool:
        with guarded_write(target, require_lock=True):
            (tmp_path / "state.lock").unlink()
            assert not pool.submit(_try_write_in_child, target).result(timeout=15)
            assert target.read_bytes() == b"old"
        assert pool.submit(_try_write_in_child, target).result(timeout=15)
        assert target.read_bytes() == b"new"


def test_legacy_orphan_recovers_without_explicit_stale_age(tmp_path: Path, caplog):
    marker = tmp_path / "state.lock"
    marker.touch()
    os.utime(marker, (10, 10))
    with guarded_write(tmp_path / "state", timeout_s=0, clock=lambda: 100):
        assert marker.exists()
    assert not marker.exists()
    assert "writing anyway" not in caplog.text


def test_release_leaves_another_owners_marker_in_place(tmp_path: Path):
    marker = tmp_path / "state.lock"
    with guarded_write(tmp_path / "state", require_lock=True):
        marker.unlink()
        marker.write_bytes(b"replacement")
    assert marker.read_bytes() == b"replacement"


def test_strict_waiters_never_take_an_aged_live_owners_lock(tmp_path: Path):
    target = tmp_path / "state"
    marker = tmp_path / "old.lock"
    marker.touch()
    os.utime(marker, (10, 10))
    start = Barrier(3)

    def contender():
        start.wait(timeout=5)
        with pytest.raises(TimeoutError):
            with guarded_write(
                target, lock_path=marker, timeout_s=0, stale_after_s=1, require_lock=True
            ):
                pytest.fail("another writer entered while an owner was active")

    with ThreadPoolExecutor(max_workers=2) as pool:
        with guarded_write(target, lock_path=marker, require_lock=True, stale_after_s=1):
            os.utime(marker, (10, 10))
            contenders = [pool.submit(contender) for _ in range(2)]
            start.wait(timeout=5)
            for job in contenders:
                job.result(timeout=5)
        with guarded_write(target, lock_path=marker, timeout_s=0, require_lock=True):
            assert marker.exists()
    assert not marker.exists()


def test_fresh_legacy_marker_retains_strict_and_best_effort_modes(tmp_path: Path, caplog):
    marker = tmp_path / "state.lock"
    marker.write_bytes(b"older build")
    with pytest.raises(TimeoutError):
        with guarded_write(tmp_path / "state", require_lock=True, timeout_s=0):
            pytest.fail("a live legacy writer must not be bypassed")
    with guarded_write(tmp_path / "state", timeout_s=0):
        pass
    assert "writing anyway" in caplog.text
    assert marker.read_bytes() == b"older build"


def test_cast_history_and_radio_alarm_respect_old_live_marker(tmp_path: Path):
    cast_path = stats._store_path(tmp_path)
    alarm_path = wake_timer._store_path(tmp_path)
    stats.append_session(tmp_path, stats.ListeningSession("s", "before", seconds=30))
    wake_timer.save_wake_setting(tmp_path, wake_timer.WakeUpSetting(time_of_day="07:00"))
    before = (cast_path.read_bytes(), alarm_path.read_bytes())
    with guarded_write(cast_path, require_lock=True), guarded_write(alarm_path, require_lock=True):
        old = time.time() - 120
        for target in (cast_path, alarm_path):
            os.utime(target.with_name(target.name + ".lock"), (old, old))
        with pytest.raises(TimeoutError):
            stats.append_session(tmp_path, stats.ListeningSession("s", "after", seconds=30))
        with pytest.raises(TimeoutError):
            wake_timer.save_wake_setting(tmp_path, wake_timer.WakeUpSetting(time_of_day="08:00"))
        assert (cast_path.read_bytes(), alarm_path.read_bytes()) == before
    stats.append_session(tmp_path, stats.ListeningSession("s", "after", seconds=30))
    assert len(stats.load_sessions(tmp_path)) == 2
    assert wake_timer.save_wake_setting(tmp_path, wake_timer.WakeUpSetting(time_of_day="08:00"))
    assert wake_timer.load_wake_setting(tmp_path).time_of_day == "08:00"


def test_waiters_reclaim_an_orphan_then_each_see_the_previous_write(tmp_path: Path):
    target = tmp_path / "value"
    target.write_text("0", encoding="ascii")
    marker = tmp_path / "value.lock"
    marker.touch()
    os.utime(marker, (10, 10))
    start = Barrier(2)

    def increment() -> int:
        start.wait(timeout=5)
        with guarded_write(target, require_lock=True, stale_after_s=1, clock=lambda: 100):
            value = int(target.read_text(encoding="ascii"))
            # Simulate a write lasting longer than the old age threshold.
            os.utime(marker, (10, 10))
            time.sleep(0.05)
            target.write_text(str(value + 1), encoding="ascii")
            return value

    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(increment) for _ in range(2)]
        assert sorted(job.result(timeout=5) for job in jobs) == [0, 1]
    assert target.read_text(encoding="ascii") == "2"
    assert not marker.exists()
