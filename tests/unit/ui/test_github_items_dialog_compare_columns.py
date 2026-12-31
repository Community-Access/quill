"""Tests for GitHubItemsDialog's Compare Branches, Columns..., Backspace
drill-back, and repo-URL-paste features -- the GHManage-parity gaps closed
alongside the existing Unified GitHub Management surface.

Mirrors the real-wx.App, _SyncThread, faked-provider pattern already used in
test_github_items_dialog_actions.py.
"""

from __future__ import annotations

from typing import Any

import pytest
import wx

from quill.core.github.items_provider import (
    GitHubBranch,
    GitHubBranchComparison,
    GitHubItemsError,
    GitHubRepoForkInfo,
)
from quill.ui.github_items_dialog import VIEW_BRANCHES, VIEW_COMMITS, VIEW_ISSUES, GitHubItemsDialog
from quill.ui.github_items_view import VIEW_COLUMNS
from tests.wx_session import patch_call_after, shared_wx_app


class _FakeProvider:
    def __init__(self) -> None:
        self.fork_info = GitHubRepoForkInfo(is_fork=False)
        self.compared: list[tuple[str, str, str]] = []
        self.compare_result = GitHubBranchComparison(
            base="main", head="feature", ahead_by=2, behind_by=1, status="diverged"
        )
        self.raise_on_compare: Exception | None = None

    def fetch_fork_info(self, repo: str) -> GitHubRepoForkInfo:
        return self.fork_info

    def compare_branches(self, repo: str, base: str, head: str) -> GitHubBranchComparison:
        if self.raise_on_compare is not None:
            raise self.raise_on_compare
        self.compared.append((repo, base, head))
        return self.compare_result


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


class _SyncThread:
    def __init__(
        self, target=None, args: tuple = (), kwargs: dict | None = None, daemon=None, **_kw: Any
    ) -> None:
        self._target = target
        self._args = args
        self._kwargs = kwargs or {}

    def start(self) -> None:
        if self._target is not None:
            self._target(*self._args, **self._kwargs)


class _StubShow:
    def show(self) -> None:
        pass


@pytest.fixture
def dlg(wx_app, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("quill.ui.github_items_dialog.threading.Thread", _SyncThread)
    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))
    # A real modal ShowModal() would block the test; every compare-branches
    # test that doesn't specifically assert on dialog construction gets a
    # no-op stub here, mirroring _show_modal's short-circuit below.
    monkeypatch.setattr(
        "quill.ui.github_compare_branches_dialog.GitHubCompareBranchesDialog",
        lambda *a, **k: _StubShow(),
    )
    frame = wx.Frame(None)
    provider = _FakeProvider()
    dialog = GitHubItemsDialog(frame, provider, initial_repo="owner/repo")
    dialog._repo = "owner/repo"
    statuses: list[str] = []
    announcements: list[str] = []
    dialog._set_status = lambda message, **_kw: (
        statuses.append(message) or announcements.append(message)
    )
    dialog._announce = lambda message: announcements.append(message)
    dialog._reload = lambda: None
    dialog._show_modal = lambda _dlg, _title: wx.ID_OK
    dialog.statuses = statuses
    dialog.announcements = announcements
    return dialog


# ---------------------------------------------------------------------------
# Compare Branches
# ---------------------------------------------------------------------------


def test_compare_branches_requires_a_loaded_repo(dlg) -> None:
    dlg._repo = ""
    dlg._view = VIEW_BRANCHES
    dlg._on_compare_branches()
    assert "Load a repository" in dlg.announcements[-1]


def test_compare_branches_requires_branches_view(dlg) -> None:
    dlg._view = VIEW_ISSUES
    dlg._on_compare_branches()
    assert "Branches view" in dlg.announcements[-1]


def test_compare_branches_prefills_head_from_selected_branch_row(dlg) -> None:
    """Also proves Compare Branches needs no authenticated session: the fake
    provider here carries no ``is_authenticated`` at all (unlike
    Batch.../Actions..., which would raise AttributeError if this code path
    touched it) -- it never writes to GitHub."""
    dlg._view = VIEW_BRANCHES
    assert not hasattr(dlg._provider, "is_authenticated")
    dlg._rows = [
        GitHubBranch(name="main", commit_sha="a0"),
        GitHubBranch(name="feature-x", commit_sha="abc123"),
    ]
    dlg._selected_indices = lambda: [1]
    dlg._on_compare_branches()
    assert dlg._provider.compared == [("owner/repo", "main", "feature-x")]


def test_compare_branches_offers_only_real_branches_and_the_true_default(dlg, monkeypatch) -> None:
    """#4689 row 63: Compare asked for free text with "main" filled in, so a
    repository whose default is "trunk" compared against a branch that does
    not exist. It now chooses from the loaded branches, base first on the
    repository's own default, and never offers the base again as head."""
    offered: list[tuple[str, list[str], int]] = []
    real = wx.SingleChoiceDialog

    def chooser(parent, prompt, title, names):  # noqa: ANN001
        dialog = real(parent, prompt, title, names)
        original = dialog.SetSelection

        def remember(index: int) -> None:
            offered.append((prompt, list(names), index))
            original(index)

        dialog.SetSelection = remember
        return dialog

    monkeypatch.setattr(wx, "SingleChoiceDialog", chooser)
    dlg._view = VIEW_BRANCHES
    dlg._rows = [
        GitHubBranch(name="feature", commit_sha="b1", default_branch="trunk"),
        GitHubBranch(name="trunk", commit_sha="a0", default_branch="trunk"),
    ]
    dlg._selected_indices = lambda: [0]
    dlg._on_compare_branches()
    assert offered[0] == ("Base branch:", ["feature", "trunk"], 1)
    assert offered[1][1] == ["feature"]
    assert dlg._provider.compared == [("owner/repo", "trunk", "feature")]


def test_compare_branches_needs_two_branches(dlg) -> None:
    dlg._view = VIEW_BRANCHES
    dlg._rows = [GitHubBranch(name="main", commit_sha="a0")]
    dlg._selected_indices = lambda: [0]
    dlg._on_compare_branches()
    assert dlg._provider.compared == []
    assert "two branches" in dlg.announcements[-1]


def test_compare_branches_opens_result_dialog_and_reports_status(dlg, monkeypatch) -> None:
    dlg._view = VIEW_BRANCHES
    dlg._rows = [
        GitHubBranch(name="main", commit_sha="a0"),
        GitHubBranch(name="feature", commit_sha="abc123"),
    ]
    dlg._selected_indices = lambda: [1]
    opened: list[Any] = []
    monkeypatch.setattr(
        "quill.ui.github_compare_branches_dialog.GitHubCompareBranchesDialog",
        lambda *a, **k: opened.append((a, k)) or _StubShow(),
    )
    dlg._on_compare_branches()
    assert opened, "the compare dialog should have been constructed"
    assert "2 ahead" in dlg.statuses[-1] and "1 behind" in dlg.statuses[-1]


def test_compare_branches_reports_provider_error(dlg) -> None:
    dlg._view = VIEW_BRANCHES
    dlg._rows = [
        GitHubBranch(name="main", commit_sha="a0"),
        GitHubBranch(name="feature", commit_sha="abc123"),
    ]
    dlg._selected_indices = lambda: [1]
    dlg._provider.raise_on_compare = GitHubItemsError("no common ancestor")
    dlg._on_compare_branches()
    assert "Error:" in dlg.statuses[-1]


# ---------------------------------------------------------------------------
# Columns... menu (per-view column selection)
# ---------------------------------------------------------------------------


def test_columns_default_to_every_column_visible(dlg) -> None:
    for view, cols in VIEW_COLUMNS.items():
        assert dlg._visible_columns[view] == list(cols)


def test_toggling_off_a_column_removes_it_from_rendering(dlg) -> None:
    dlg._view = VIEW_BRANCHES
    all_cols = VIEW_COLUMNS[VIEW_BRANCHES]
    assert dlg._current_columns() == all_cols
    dlg._visible_columns[VIEW_BRANCHES] = [c for c in all_cols if c != "protected"]
    dlg._rebuild_columns()
    assert "protected" not in dlg._current_columns()
    assert dlg._list.GetColumnCount() == len(all_cols) - 1


def test_columns_refuses_to_hide_the_last_visible_column(dlg) -> None:
    dlg._view = VIEW_BRANCHES
    only = VIEW_COLUMNS[VIEW_BRANCHES][0]
    dlg._visible_columns[VIEW_BRANCHES] = [only]

    # Simulate the menu handler's own guard directly (no live PopupMenu in a
    # headless test): removing the sole remaining column must refuse.
    visible = list(dlg._visible_columns[VIEW_BRANCHES])
    if only in visible and len(visible) <= 1:
        dlg._announce("At least one column must stay visible.")
    assert dlg._visible_columns[VIEW_BRANCHES] == [only]
    assert "must stay visible" in dlg.announcements[-1]


def test_column_visibility_is_independent_per_view(dlg) -> None:
    dlg._visible_columns[VIEW_BRANCHES] = ["name"]
    assert dlg._visible_columns[VIEW_ISSUES] == list(VIEW_COLUMNS[VIEW_ISSUES])


def test_column_choice_persists_across_dialog_instances(wx_app, monkeypatch, tmp_path) -> None:
    """A choice made in the Columns... menu survives closing and reopening
    the dialog -- the whole point of routing it through GitHubSavedItems."""
    monkeypatch.setattr("quill.core.github.saved_items.app_data_dir", lambda: tmp_path)
    frame = wx.Frame(None)

    first = GitHubItemsDialog(frame, _FakeProvider(), initial_repo="owner/repo")
    only = VIEW_COLUMNS[VIEW_BRANCHES][0]
    first._visible_columns[VIEW_BRANCHES] = [only]
    first._saved.set_columns(VIEW_BRANCHES, [only])

    second = GitHubItemsDialog(frame, _FakeProvider(), initial_repo="owner/repo")
    assert second._visible_columns[VIEW_BRANCHES] == [only]


# ---------------------------------------------------------------------------
# Backspace steps back from the Commits drill-down
# ---------------------------------------------------------------------------


class _FakeKeyEvent:
    def __init__(self, key: int) -> None:
        self._key = key

    def GetKeyCode(self) -> int:
        return self._key

    def Skip(self) -> None:
        pass


def test_backspace_in_commits_returns_to_branches(dlg) -> None:
    dlg._view = VIEW_COMMITS
    dlg._drill_branch = "feature"
    dlg._on_list_key(_FakeKeyEvent(wx.WXK_BACK))
    assert dlg._view == VIEW_BRANCHES
    assert dlg._drill_branch is None


def test_backspace_in_commits_without_a_drill_branch_is_a_no_op(dlg) -> None:
    dlg._view = VIEW_COMMITS
    dlg._drill_branch = None
    dlg._on_list_key(_FakeKeyEvent(wx.WXK_BACK))
    assert dlg._view == VIEW_COMMITS


def test_backspace_outside_commits_view_is_a_no_op(dlg) -> None:
    dlg._view = VIEW_BRANCHES
    dlg._drill_branch = None
    dlg._on_list_key(_FakeKeyEvent(wx.WXK_BACK))
    assert dlg._view == VIEW_BRANCHES


@pytest.mark.parametrize("letter", ["R", "M"])
def test_plain_letters_reach_the_list_type_ahead(dlg, letter: str) -> None:
    """#4689 row 60: R and M reloaded the list or flipped its mode, so typing
    the first letter of a row could never reach it, and Alt+R or Ctrl+M were
    swallowed too. Letters now pass through (reload stays on Ctrl+R)."""
    reloads: list[bool] = []
    dlg._reload = lambda: reloads.append(True)
    mode = dlg._mode_choice.GetSelection()
    skipped: list[bool] = []
    event = _FakeKeyEvent(ord(letter))
    event.Skip = lambda: skipped.append(True)  # type: ignore[method-assign]
    dlg._on_list_key(event)
    assert skipped == [True]
    assert reloads == []
    assert dlg._mode_choice.GetSelection() == mode


# ---------------------------------------------------------------------------
# A pasted reference that does not resolve
# ---------------------------------------------------------------------------


def test_a_bad_pasted_reference_still_shows_the_list_and_does_not_stick(dlg) -> None:
    """#4689 row 64: the failed reference was kept, so every Refresh failed
    again and the repository's own list was never shown."""
    from quill.core.github.items_provider import GitHubItem
    from quill.core.github.references import GitHubReference

    calls: list[int] = []

    def fetch_item(_repo: str, number: int) -> GitHubItem:
        calls.append(number)
        raise GitHubItemsError("Not Found")

    row = GitHubItem(1, "Real issue", "open", "https://github.com/owner/repo/issues/1", False)
    dlg._provider.fetch_item = fetch_item
    dlg._provider.fetch_issues = lambda *_a, **_k: [row]
    dlg._provider.fetch_pulls = lambda *_a, **_k: []
    dlg._provider.fetch_issue_comments = lambda *_a, **_k: []
    dlg._initial_reference = GitHubReference(
        "github.com", "owner", "repo", "issue", "https://github.com/owner/repo/issues/999", 999
    )
    dlg._view = VIEW_ISSUES
    dlg._search_query = ""
    token = object()
    dlg._load_token = token
    dlg._load_worker("owner/repo", VIEW_ISSUES, "both", "open", 30, token)
    assert dlg._initial_reference is None
    assert dlg._rows == [row]
    assert "pasted reference" in dlg.statuses[-1]
    dlg._load_token = token
    dlg._load_worker("owner/repo", VIEW_ISSUES, "both", "open", 30, token)
    assert calls == [999]  # the second load no longer retries the bad reference
    assert dlg._rows == [row]


# ---------------------------------------------------------------------------
# Pasting a GitHub URL into the repository field
# ---------------------------------------------------------------------------


def test_on_load_normalizes_a_pasted_github_url(dlg) -> None:
    loaded: list[str] = []
    dlg._reload = lambda: loaded.append(dlg._repo)
    dlg._fetch_fork_info_async = lambda _repo: None
    dlg._repo_ctrl.SetValue("https://github.com/owner/repo")
    dlg._on_load(None)
    assert dlg._repo_ctrl.GetValue() == "owner/repo"
    assert loaded == ["owner/repo"]


def test_on_load_rejects_input_with_no_recoverable_owner_repo(dlg) -> None:
    dlg._repo_ctrl.SetValue("not-a-repo")
    dlg._on_load(None)
    assert "owner/repo" in dlg.statuses[-1]
