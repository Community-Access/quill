"""Engine folders: each request has its own, and no sweep reaches another's (#4711 B07)."""

from __future__ import annotations

import os
import threading
from pathlib import Path

import pytest

import quill.core.ai.agent_workdir as workdir
from quill.core.ai.agent_workdir import AgentFolders, agent_folders


def _request(tmp_path: Path, *, retain_home: bool = False) -> AgentFolders:
    return agent_folders("copilot", "QUILL", base=tmp_path / "ai", retain_home=retain_home)


def test_a_second_request_starting_does_not_sweep_the_first(tmp_path: Path) -> None:
    task = _request(tmp_path).prepare()
    state = task.home / "session-state" / "task" / "events.jsonl"
    state.parent.mkdir(parents=True)
    state.write_text("{}", encoding="utf-8")
    # A question in Ask starts while the task is still working.
    ask = _request(tmp_path).prepare()
    assert state.read_text(encoding="utf-8") == "{}"
    assert task.work.is_dir() and ask.work.is_dir()
    assert ask.home != task.home and ask.work != task.work
    assert list(ask.home.iterdir()) == [] and list(ask.work.iterdir()) == []


def test_one_request_ending_does_not_clear_another_still_running(tmp_path: Path) -> None:
    task = _request(tmp_path).prepare()
    ask = _request(tmp_path).prepare()
    (task.home / "thread.jsonl").write_text("task", encoding="utf-8")
    (ask.home / "thread.jsonl").write_text("ask", encoding="utf-8")
    ask.clear()
    assert not ask.own.exists()
    assert (task.home / "thread.jsonl").read_text(encoding="utf-8") == "task"
    assert task.work.is_dir()
    task.clear()
    # The last one out leaves nothing at all.
    assert not task.root.exists()


def test_a_retained_home_survives_other_requests_while_it_is_in_use(tmp_path: Path) -> None:
    kept = _request(tmp_path, retain_home=True).prepare()
    saved = kept.home / "session-state" / "saved" / "events.jsonl"
    saved.parent.mkdir(parents=True)
    saved.write_text("{}", encoding="utf-8")
    other = _request(tmp_path).prepare()  # one that keeps nothing
    assert saved.exists() and other.home != kept.home
    other.clear()
    assert saved.exists() and kept.work.is_dir()
    kept.clear()
    assert saved.exists() and not kept.work.exists()


def test_two_requests_that_retain_share_the_kept_sessions_only(tmp_path: Path) -> None:
    first = _request(tmp_path, retain_home=True).prepare()
    second = _request(tmp_path, retain_home=True).prepare()
    assert first.home == second.home and first.work != second.work
    (first.home / "kept.json").write_text("{}", encoding="utf-8")
    first.clear()
    assert (second.home / "kept.json").exists() and second.work.is_dir()
    second.clear()
    assert (second.home / "kept.json").exists()


def test_what_a_dead_process_left_is_swept_and_a_live_one_is_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _request(tmp_path).root
    alive, dead = os.getpid() + 100_001, os.getpid() + 100_002
    for pid in (alive, dead):
        left = root / "runs" / f"{pid}-abcdef012345" / "home"
        left.mkdir(parents=True)
        (left / "thread.jsonl").write_text("{}", encoding="utf-8")
    crashed_here = root / "runs" / f"{os.getpid()}-000000000000" / "home"
    crashed_here.mkdir(parents=True)
    monkeypatch.setattr(workdir, "_process_alive", lambda pid: pid == alive)
    mine = _request(tmp_path).prepare()
    assert (root / "runs" / f"{alive}-abcdef012345" / "home" / "thread.jsonl").exists()
    assert not (root / "runs" / f"{dead}-abcdef012345").exists()
    assert not crashed_here.exists()  # ours, and nothing holds it
    mine.clear()
    # Another QUILL is still using the root, so it stays for that one.
    assert (root / "runs" / f"{alive}-abcdef012345" / "home" / "thread.jsonl").exists()


def test_the_old_shared_folders_are_swept_at_the_next_start(tmp_path: Path) -> None:
    root = _request(tmp_path).root
    for name in ("work", "home"):
        (root / name).mkdir(parents=True)
        (root / name / "left.txt").write_text("from an older build", encoding="utf-8")
    current = _request(tmp_path).prepare()
    assert not (root / "work").exists() and not (root / "home").exists()
    current.clear()


def test_folders_built_on_a_root_do_not_sweep_a_running_request(tmp_path: Path) -> None:
    running = _request(tmp_path).prepare()
    (running.home / "thread.jsonl").write_text("{}", encoding="utf-8")
    direct = AgentFolders(root=running.root).prepare()
    assert (running.home / "thread.jsonl").exists()
    direct.clear()
    assert (running.home / "thread.jsonl").exists()
    running.clear()


def test_many_requests_at_once_each_keep_their_own_state(tmp_path: Path) -> None:
    count = 8
    started = threading.Barrier(count)
    written = threading.Barrier(count)
    problems: list[str] = []

    def request(index: int) -> None:
        try:
            started.wait(timeout=30)
            folders = _request(tmp_path).prepare()
            mine = folders.home / "state.txt"
            mine.write_text(str(index), encoding="utf-8")
            written.wait(timeout=30)
            for _ in range(3):  # others start and end around this one
                extra = _request(tmp_path).prepare()
                extra.clear()
            if mine.read_text(encoding="utf-8") != str(index):
                problems.append(f"request {index} read another's state")
            folders.clear()
        except Exception as error:  # noqa: BLE001 - reported by the assertion below
            problems.append(f"request {index}: {error!r}")

    threads = [threading.Thread(target=request, args=(n,)) for n in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert problems == []
    assert not _request(tmp_path).root.exists()
