"""#4706 row 15: no git is asked on the UI thread before a worktree dialog opens.

New Worktree listed the local branches and the worktrees in the menu handler
(and again in the list dialog's New button) before its dialog appeared.
Simulated git only: the engine functions are fakes, no repository is touched.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.git_worktree import WorktreeEntry
from quill.ui.main_frame_local_git import LocalGitMixin
from quill.ui.main_frame_worktrees import WorktreesMixin

ROOT = "C:/simulated-repo"
MAIN = WorktreeEntry(path=ROOT, branch="main", head="1111111", is_main=True)
LINKED = WorktreeEntry(path="C:/simulated-feature", branch="feature/x", head="2222222")


class _Tasks:
    """A task manager that runs nothing until the test says so."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, func: Any, *, on_success=None, on_failure=None, **_kw: Any):
        self.jobs.append((name, func, on_success, on_failure))

    def finish(self) -> None:
        name, func, on_success, on_failure = self.jobs.pop(0)
        try:
            result = func(cancellation_token=None, operation_id=name, progress_callback=None)
        except Exception as error:  # noqa: BLE001 - delivered as the manager does
            on_failure(name, error)
            return
        on_success(name, result)


class _Busy:
    def __enter__(self) -> _Busy:
        return self

    def __exit__(self, *_a: Any) -> None:
        return None


class _Host(WorktreesMixin, LocalGitMixin):
    def __init__(self) -> None:
        self._wx = SimpleNamespace(ICON_INFORMATION=1, OK=1, BusyCursor=_Busy)
        self.frame = object()
        self.document = SimpleNamespace(path=None)
        self._task_manager = _Tasks()
        self.statuses: list[str] = []
        self.announcements: list[str] = []
        self.background: list[tuple[str, Any, Any]] = []

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _announce(self, message: str) -> None:
        self.announcements.append(message)

    def _local_git_ready(self) -> bool:
        return True

    def _local_git_repo_root(self) -> str:
        return ROOT

    def _local_git_runner(self) -> Any:
        return lambda *_a, **_k: SimpleNamespace(returncode=0, stdout="", stderr="")

    def _run_background_task(self, label: str, work: Any, on_success: Any, **_kw: Any) -> None:
        self.background.append((label, work, on_success))

    def finish_background(self) -> None:
        _label, work, on_success = self.background.pop(0)
        on_success(work(lambda *_a: None))


class _Git:
    """Counts every simulated git read and add."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.calls: list[str] = []
        self.worktrees: tuple[WorktreeEntry, ...] = (MAIN, LINKED)
        self.branches = ["main", "feature/x", "spike"]
        self.fail_branches = False
        monkeypatch.setattr("quill.core.git_worktree.list_worktrees", self._list)
        monkeypatch.setattr("quill.core.local_git.list_local_branches", self._branches)
        monkeypatch.setattr("quill.core.git_worktree.add_worktree", self._add)

    def _list(self, *_a: Any, **_k: Any) -> Any:
        self.calls.append("list_worktrees")
        return SimpleNamespace(ok=True, message="ok", worktrees=self.worktrees)

    def _branches(self, *_a: Any, **_k: Any) -> Any:
        self.calls.append("list_local_branches")
        if self.fail_branches:
            raise RuntimeError("simulated git failure")
        return [SimpleNamespace(name=name) for name in self.branches]

    def _add(self, _runner: Any, _root: str, path: str, branch: str, **_k: Any) -> Any:
        self.calls.append(f"add_worktree {branch}")
        self.worktrees = (*self.worktrees, WorktreeEntry(path=path, branch=branch, head="3"))
        return SimpleNamespace(ok=True, message=f"Created a worktree at {path}.")


@pytest.fixture
def git(monkeypatch: pytest.MonkeyPatch) -> _Git:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    return _Git(monkeypatch)


@pytest.fixture
def new_dialogs(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Every New Worktree dialog shown: its branches, and the git reads made so far."""
    shown: list[dict[str, Any]] = []

    class _Dialog:
        answer: Any = None

        def __init__(self, _parent: Any, branches: Any, **_k: Any) -> None:
            shown.append({"branches": list(branches)})

        def show(self) -> Any:
            return _Dialog.answer

    monkeypatch.setattr("quill.ui.git_worktree_dialogs.NewWorktreeDialog", _Dialog)
    shown_cls = _Dialog
    shown.append({"cls": shown_cls})
    return shown


def _answer(new_dialogs: list[dict[str, Any]], request: Any) -> None:
    new_dialogs[0]["cls"].answer = request


def test_new_worktree_command_asks_git_nothing_on_the_ui_thread(
    git: _Git, new_dialogs: list[dict[str, Any]]
) -> None:
    host = _Host()

    host.local_git_new_worktree()

    assert git.calls == []  # the handler returned without running git
    assert len(new_dialogs) == 1  # and no dialog yet
    assert host.statuses == ["Reading the repository's branches..."]
    assert [job[0] for job in host._task_manager.jobs] == ["worktree-branches"]

    host._task_manager.finish()

    assert git.calls == ["list_worktrees", "list_local_branches"]
    assert new_dialogs[1]["branches"] == ["spike"]  # checked-out branches are not offered
    assert host.statuses[-1] == "New worktree cancelled."


def test_new_worktree_command_creates_what_the_dialog_asked_for(
    git: _Git, new_dialogs: list[dict[str, Any]]
) -> None:
    from quill.ui.git_worktree_dialogs import NewWorktreeRequest

    host = _Host()
    _answer(new_dialogs, NewWorktreeRequest(path="C:/simulated-spike", branch="spike"))

    host.local_git_new_worktree()
    host._task_manager.finish()

    assert git.calls[-1] == "add_worktree spike"
    assert host.announcements == [
        "Creating the worktree. This can take a moment for a large repository."
    ]
    assert host.statuses[-1] == "Created a worktree at C:/simulated-spike."


def test_a_second_new_worktree_while_reading_starts_nothing(
    git: _Git, new_dialogs: list[dict[str, Any]]
) -> None:
    host = _Host()

    host.local_git_new_worktree()
    host.local_git_new_worktree()

    assert len(host._task_manager.jobs) == 1
    assert host.statuses[-1] == "Still reading the repository's branches."
    host._task_manager.finish()
    assert len(new_dialogs) == 2  # one dialog, not two

    host.local_git_new_worktree()  # and it can be asked again
    assert len(host._task_manager.jobs) == 1


def test_a_failed_branch_read_still_opens_the_dialog_with_an_empty_chooser(
    git: _Git, new_dialogs: list[dict[str, Any]]
) -> None:
    git.fail_branches = True
    host = _Host()

    host.local_git_new_worktree()
    host._task_manager.finish()

    assert new_dialogs[1]["branches"] == []


def test_new_from_the_worktree_list_uses_what_the_listing_read(
    git: _Git, new_dialogs: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.git_worktree_dialogs import NewWorktreeRequest

    host = _Host()
    seen: dict[str, Any] = {}

    class _List:
        def __init__(self, _parent: Any, entries: Any, **callbacks: Any) -> None:
            seen["entries"] = list(entries)
            seen["callbacks"] = callbacks

        def show(self) -> None:
            # The user presses New Worktree twice while the list is up.
            on_new = seen["callbacks"]["on_new"]
            refresh = seen["callbacks"]["refresh_provider"]
            before = list(git.calls)
            _answer(new_dialogs, None)
            seen["first"] = on_new()
            seen["git_before_first_dialog"] = git.calls[len(before) :]
            _answer(
                new_dialogs,
                NewWorktreeRequest(path="C:/simulated-new", branch="idea", create_branch=True),
            )
            seen["second"] = on_new()
            refresh()  # the dialog rereads the list after an action
            _answer(new_dialogs, None)
            on_new()

    monkeypatch.setattr("quill.ui.git_worktree_dialogs.WorktreesDialog", _List)

    host.local_git_worktrees()
    assert git.calls == []  # listing is on the background task
    host.finish_background()

    assert seen["entries"] == [MAIN, LINKED]
    assert seen["git_before_first_dialog"] == []  # New asked git nothing
    assert seen["first"] == "New worktree cancelled."
    assert new_dialogs[1]["branches"] == ["spike"]
    assert seen["second"] == "Created a worktree at C:/simulated-new."
    # After the add and the reread, the new branch is known and taken.
    assert new_dialogs[3]["branches"] == ["spike"]
    assert git.calls.count("list_local_branches") == 1
    assert host._worktree_known is None  # nothing kept once the list has closed
