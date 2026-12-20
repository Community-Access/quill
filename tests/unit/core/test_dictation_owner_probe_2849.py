"""#2849: asking who owns dictation never refuses a real claim, and a crashed
taker's ``.taking`` file is swept without touching live ownership.

Real operating-system file locks in a temporary folder: two locks in one
process collide exactly as two programs do.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from quill.core import dictation_owner
from quill.core.dictation_owner import (
    MicrophoneLock,
    OwnerLock,
    current_owner,
    microphone_holder,
    send_request,
    take_requests,
)

_REQUESTS = "dictate-anywhere-requests.jsonl"


@pytest.mark.skipif(os.name != "nt", reason="the byte-0 peek is a Windows lock")
def test_asking_who_owns_it_does_not_take_the_lock_on_windows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcribe = OwnerLock("transcribe", folder=tmp_path)
    assert transcribe.claim()

    def refuse(_handle: object) -> bool:
        raise AssertionError("a read-only probe took the lock")

    monkeypatch.setattr(dictation_owner, "_acquire_os_lock", refuse)
    assert current_owner(folder=tmp_path) == "transcribe"
    monkeypatch.undo()
    transcribe.release()
    monkeypatch.setattr(dictation_owner, "_acquire_os_lock", refuse)
    assert current_owner(folder=tmp_path) == ""


def test_a_claim_made_while_a_probe_holds_the_lock_still_succeeds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fallback probe holds the lock for an instant; a claim in that
    instant is a legitimate one and must not be refused."""
    lock_file = tmp_path / "dictation-microphone.lock"
    prober = open(lock_file, "a+", encoding="utf-8")  # noqa: SIM115 - held across the claim
    waits: list[float] = []

    def probe_lets_go(seconds: float) -> None:
        # The claim's first wait is when the probe lets go, as it does at once.
        waits.append(seconds)
        dictation_owner._release_os_lock(prober)

    try:
        assert dictation_owner._acquire_os_lock(prober)
        monkeypatch.setattr(time, "sleep", probe_lets_go)
        quill = MicrophoneLock("quill", folder=tmp_path)
        assert quill.take() == ""
        monkeypatch.undo()
        assert waits, "the claim met the probe's lock and asked again"
        assert microphone_holder(folder=tmp_path) == "quill"
        quill.release()
    finally:
        prober.close()


def test_a_real_holder_is_still_refused_after_the_retries(tmp_path: Path) -> None:
    lite = MicrophoneLock("lite", folder=tmp_path, key="Ctrl+F11")
    assert lite.take() == ""
    quill = MicrophoneLock("quill", folder=tmp_path)
    assert "QUILL Lite" in quill.take()
    assert not quill.held
    lite.release()


def test_a_crashed_takers_file_is_swept_and_live_ownership_is_untouched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = OwnerLock("transcribe", folder=tmp_path)
    assert owner.claim()
    dead = tmp_path / f"{_REQUESTS}.4242.deadbeef.taking"
    live = tmp_path / f"{_REQUESTS}.5151.cafef00d.taking"
    own = tmp_path / f"{_REQUESTS}.{os.getpid()}.0123abcd.taking"
    for path in (dead, live, own):
        path.write_text('{"command": "toggle", "sender": "inkwell"}\n', encoding="utf-8")
    monkeypatch.setattr(dictation_owner, "_taker_alive", lambda pid: pid == 5151)

    assert send_request("show", sender="inkwell", folder=tmp_path)
    requests = take_requests(folder=tmp_path)

    # The crash's stale toggle is gone and is never replayed.
    assert [(r.command, r.sender) for r in requests] == [("show", "inkwell")]
    assert not dead.exists()
    assert live.exists() and own.exists()
    assert owner.held and current_owner(folder=tmp_path) == "transcribe"
    assert (tmp_path / "dictate-anywhere-owner.json").exists()
    owner.release()


def test_the_sweep_runs_even_when_no_request_is_waiting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dead = tmp_path / f"{_REQUESTS}.4242.deadbeef.taking"
    odd = tmp_path / f"{_REQUESTS}.notapid.deadbeef.taking"
    dead.write_text("", encoding="utf-8")
    odd.write_text("", encoding="utf-8")
    monkeypatch.setattr(dictation_owner, "_taker_alive", lambda pid: False)
    assert take_requests(folder=tmp_path) == []
    assert not dead.exists()
    assert odd.exists()
