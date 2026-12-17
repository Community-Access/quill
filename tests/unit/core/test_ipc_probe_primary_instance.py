"""``ipc.probe_primary_instance``: tell whether a slot is held, without claiming it."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from quill.core.ipc import probe_primary_instance

_HOLDER = r"""
import os, sys, msvcrt
fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT, 0o644)
handle = os.fdopen(fd, "r+", encoding="utf-8")
handle.seek(0)
msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
handle.seek(0); handle.write('{"pid": 1}'); handle.truncate(); handle.flush()
print("held", flush=True)
sys.stdin.read()
"""


def test_no_lock_file_is_not_running(tmp_path: Path) -> None:
    assert probe_primary_instance("radio", lock_dir=tmp_path) is False


@pytest.mark.skipif(os.name != "nt", reason="the Windows lock is the one that can be read")
def test_a_held_lock_reads_as_running_and_is_not_taken(tmp_path: Path) -> None:
    lock = tmp_path / "instance-radio.lock"
    holder = subprocess.Popen(
        [sys.executable, "-c", _HOLDER, str(lock)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert holder.stdout is not None
        assert holder.stdout.readline().strip() == "held"
        assert probe_primary_instance("radio", lock_dir=tmp_path) is True
        assert probe_primary_instance("radio", lock_dir=tmp_path) is True  # still not ours
    finally:
        assert holder.stdin is not None
        holder.stdin.close()
        holder.wait(timeout=10)
    assert probe_primary_instance("radio", lock_dir=tmp_path) is False


@pytest.mark.skipif(os.name != "nt", reason="Windows lock semantics")
def test_a_stale_lock_file_is_not_running(tmp_path: Path) -> None:
    (tmp_path / "instance.lock").write_text('{"pid": 99999}', encoding="utf-8")
    assert probe_primary_instance("", lock_dir=tmp_path) is False


@pytest.mark.skipif(os.name != "nt", reason="Windows lock semantics")
def test_an_empty_lock_file_cannot_be_told(tmp_path: Path) -> None:
    (tmp_path / "instance-x.lock").write_text("", encoding="utf-8")
    assert probe_primary_instance("x", lock_dir=tmp_path) is None


@pytest.mark.skipif(os.name != "nt", reason="the probe must leave the slot claimable")
def test_after_a_probe_the_slot_can_still_be_claimed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core import ipc

    (tmp_path / "ipc").mkdir()
    monkeypatch.setattr(ipc, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(ipc, "_lock_handle", None)
    probe_primary_instance("probe-test")
    try:
        assert ipc.try_claim_primary_instance("probe-test")
        assert probe_primary_instance("probe-test") is True
    finally:
        ipc.release_primary_instance("probe-test")
