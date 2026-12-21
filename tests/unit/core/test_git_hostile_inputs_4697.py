"""Issue #4697 rows 7 and 8: hostile remote URLs and runners that raise.

Row 7: Sync Folder with GitHub passed the typed URL straight to
``git remote add origin <url>``, so ``--upload-pack=...`` was read as an
option. The URL is now checked (https, ssh or git@host:path only) and the
command ends its options with ``--``; the window says why it refused.

Row 8: ``run_subprocess_safely`` re-raises ``TimeoutExpired`` and raises
``ValueError`` for a vanished folder, and both modules only caught
``OSError``. Each now maps them into its own contract: a failed
``SyncResult`` for git_sync, ``WorktreeError`` for git_worktree.

Git and settings are faked; nothing here runs git.
"""

from __future__ import annotations

import subprocess
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.git_sync import (
    GitRepoStatus,
    init_repo_with_remote,
    remote_url_problem,
    sync_folder_via_git,
)
from quill.core.git_worktree import WorktreeError, add_worktree, list_worktrees
from quill.ui.main_frame_git_sync import GitSyncMixin


class _Recorder:
    """A git runner that answers every probe like a repo with no remote."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str], **_kw: Any) -> object:
        self.calls.append(list(args))
        if "rev-parse" in args and "--is-inside-work-tree" in args:
            return SimpleNamespace(returncode=0, stdout="true\n", stderr="")
        if "get-url" in args:
            return SimpleNamespace(returncode=2, stdout="", stderr="no such remote")
        return SimpleNamespace(returncode=0, stdout="", stderr="")


@pytest.mark.parametrize(
    "url",
    [
        "--upload-pack=calc.exe",
        "-oProxyCommand=calc",
        "ext::sh -c calc",
        "file:///C:/secret",
        "C:/Users/me/repo",
        "http://github.com/o/r.git",
        "https://github.com/o/r.git --upload-pack=x",
        "ssh://-oProxyCommand=calc/x",
        "",
    ],
)
def test_hostile_remote_url_is_refused_before_git_runs(url: str) -> None:
    runner = _Recorder()
    result = init_repo_with_remote("/folder", url, runner=runner)
    assert result.ok is False
    assert result.message == remote_url_problem(url) != ""
    assert runner.calls == []


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/o/r.git",
        "ssh://git@github.com/o/r.git",
        "git@github.com:o/r.git",
        "  https://github.com/o/r.git  ",
    ],
)
def test_supported_remote_url_is_added_after_double_dash(url: str) -> None:
    runner = _Recorder()
    result = init_repo_with_remote("/folder", url, runner=runner)
    assert result.ok is True
    add = next(call for call in runner.calls if "add" in call)
    assert add[-4:] == ["add", "--", "origin", url.strip()]


class _Host(GitSyncMixin):
    def __init__(self) -> None:
        self.statuses: list[str] = []
        self.background_tasks: list[str] = []

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _git_sync_confirm(self, _message: str, _title: str) -> bool:
        return True

    def _git_sync_prompt_single(self, _title: str, _label: str) -> str:
        return "--upload-pack=calc.exe"

    def _run_background_task(self, label: str, *_a: Any, **_kw: Any) -> None:
        self.background_tasks.append(label)


def test_window_says_why_a_url_is_refused_without_starting_work() -> None:
    host = _Host()
    host._prepare_git_sync_folder("/folder", GitRepoStatus(True, False))
    assert host.statuses == [remote_url_problem("--upload-pack=calc.exe")]
    assert "not a repository URL" in host.statuses[0]
    assert host.background_tasks == []


def _raising(exc: BaseException) -> Any:
    def runner(*_a: Any, **_kw: Any) -> object:
        raise exc

    return runner


_RAISED = [
    subprocess.TimeoutExpired(["git"], 30),
    ValueError("cwd must be an existing directory: '/gone'"),
    OSError("Could not run 'git'"),
]


@pytest.mark.parametrize("exc", _RAISED)
def test_git_sync_maps_runner_failures_into_sync_results(exc: BaseException) -> None:
    runner = _raising(exc)
    # A status probe that could not run reports "not a repo" rather than raising.
    assert sync_folder_via_git("/folder", runner=runner).ok is False
    assert init_repo_with_remote("/folder", "https://github.com/o/r.git", runner=runner).ok is False


@pytest.mark.parametrize("exc", _RAISED[:2])
def test_git_sync_maps_failures_inside_the_vault_sync_engine(
    exc: BaseException, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "quill.core.git_sync.check_repo_status",
        lambda *_a, **_k: GitRepoStatus(True, True, "https://x", "main"),
    )

    def boom(*_a: Any, **_k: Any) -> object:
        raise exc

    monkeypatch.setattr("quill.core.git_sync.run_vault_sync", boom)
    result = sync_folder_via_git("/folder", runner=_Recorder())
    assert result.ok is False
    assert "git" in result.message


@pytest.mark.parametrize("exc", _RAISED)
def test_git_worktree_maps_runner_failures_to_worktree_error(exc: BaseException) -> None:
    runner = _raising(exc)
    with pytest.raises(WorktreeError):
        list_worktrees(runner, "/repo")
    with pytest.raises(WorktreeError):
        add_worktree(runner, "/repo", "/repo-wt", "topic")


def test_worktree_timeout_message_names_the_limit() -> None:
    with pytest.raises(WorktreeError, match="did not finish within 7 seconds"):
        list_worktrees(_raising(subprocess.TimeoutExpired(["git"], 7)), "/repo", timeout_seconds=7)
