"""#4689 Workbench UI rows: 58, 67, 69, 70, 71, 72 and 74.

Each test drives the real window or mixin through its fake provider and fails
on the code before the fix; the row number is in each docstring.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.github.change_log import ChangeLog  # noqa: E402
from quill.core.github.models import RemoteNode, RemoteRepository  # noqa: E402
from quill.core.github.permissions import AccessLevel  # noqa: E402
from quill.ui.github_workbench_window import GitHubWorkbenchProvider  # noqa: E402
from tests.unit.ui import test_github_wave2_review_ui as wave2  # noqa: E402
from tests.unit.ui import test_github_wave3_dialogs as wave3  # noqa: E402
from tests.unit.ui import test_github_workbench_phase13 as phase13  # noqa: E402
from tests.wx_session import patch_call_after  # noqa: E402

# The same fixtures and fakes those files use, over the same windows.
bench, review, data_dir, wx_app, frame = (
    phase13.bench,
    wave2.review,
    wave2.data_dir,
    wave2.wx_app,
    wave3.frame,
)
REPO, _diff, _state = phase13.REPO, wave2._diff, wave2._state
_child, _files_dialog, _Provider = wave3._child, wave3._files_dialog, wave3._Provider

# -- row 58: API Console -----------------------------------------------------


def test_a_console_write_is_recorded_even_if_the_window_is_gone(bench, monkeypatch) -> None:
    """Row 58: done() rebuilt the answer tree first, so a console closed while
    a write was out raised before Change History was written."""
    from quill.ui.github_api_console import GitHubApiConsole

    monkeypatch.setattr(GitHubWorkbenchProvider, "access_level", lambda _s: AccessLevel.FULL)
    monkeypatch.setattr(GitHubWorkbenchProvider, "account_name", lambda _s: "alice")

    def typed(dialog: Any, _label: str, **_kw: Any) -> int:
        dialog.SetValue("post")
        return wx.ID_OK

    monkeypatch.setattr("quill.ui.github_api_console.show_modal_dialog", typed)
    console = GitHubApiConsole(bench.provider, REPO)

    def gone(_answer: Any) -> None:
        raise RuntimeError("wrapped C/C++ object of type TreeCtrl has been deleted")

    try:
        console.method.SetSelection(1)  # POST
        console.path.ChangeValue("/repos/owner/repo/issues")
        console.body.ChangeValue("title=From the console")
        bench.provider.api.answers["/repos/owner/repo/issues"] = {"number": 12}
        console.show_answer = gone
        console.send()
        assert ChangeLog.load().entries[-1].target == "POST /repos/owner/repo/issues"
        assert "after the console closed" in bench.said[-1]
    finally:
        console.dialog.Destroy()


# -- row 67: Check Merge Policy ------------------------------------------------


def test_check_merge_policy_keeps_the_summary_and_says_one_thing(review) -> None:
    """Row 67: the policy result re-rendered without the summary (wiping the
    one-line sentence) and said "Review loaded" a second time."""
    from quill.core.github.merge_policy import GitHubMergePolicy
    from quill.core.github.pr_summary import PullSummary

    summary = PullSummary(
        "owner/repo", 7, state="OPEN", review_decision="APPROVED", base_ref="main", behind_by=3
    )
    state = _state()
    review._refresh_ready(state, (), _diff(), summary)
    line = review._one_line.GetLabel()
    assert line.startswith("Approved")
    review.spoken.clear()
    review._policy_loading = True
    policy = GitHubMergePolicy("main", True, True, required_approvals=1)
    review._merge_policy_loaded(state.head_sha, policy, None)
    assert review._one_line.GetLabel() == line
    assert not [s for s in review.spoken if s.startswith("Review loaded")]
    assert review.spoken == [
        "Merge policy and merge-queue status loaded for the current pull request head."
    ]


# -- row 69: Repository Files ---------------------------------------------------


def test_a_folder_that_fails_to_load_can_be_opened_again(frame) -> None:
    """Row 69: the error branch deleted the folder's placeholder, so the
    folder looked empty and expanding it never tried again."""
    provider = _Provider()
    dialog = _files_dialog(frame, provider, [])
    real = provider.fetch_repo_folder
    try:
        folder = _child(dialog, "docs")

        def broken(repo: str, ref: str, path: str = "") -> list[Any]:
            raise RuntimeError("Server Error")

        provider.fetch_repo_folder = broken
        dialog._load_folder(folder, "docs", dialog._token)
        assert "Expand it again to retry." in dialog.spoken[-1]
        first = dialog._tree.GetFirstChild(folder)[0]
        assert first.IsOk() and dialog._tree.GetItemText(first) == "Loading..."
        provider.fetch_repo_folder = real
        dialog._load_folder(folder, "docs", dialog._token)
        first = dialog._tree.GetFirstChild(folder)[0]
        assert dialog._tree.GetItemText(first) == "guide.md, 3 bytes"
    finally:
        dialog.dialog.Destroy()


# -- rows 70 and 71: Repository Browser -------------------------------------------


class _Remote:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def list_directory(self, _repo: Any, path: str, ref: str) -> list[RemoteNode]:
        self.calls.append((path, ref))
        return [RemoteNode(f"in-{path or 'top'}", f"{path}/x".lstrip("/"), "file", 10)]


@pytest.fixture
def browser(wx_app, monkeypatch):
    from quill.ui.github_repository_browser_dialog import GitHubRepositoryBrowserDialog

    started: list[Any] = []

    class _Held:
        def __init__(self, target=None, args=(), daemon=None, **_kw) -> None:
            self.run = lambda: target(*args)

        def start(self) -> None:
            started.append(self)

    monkeypatch.setattr("quill.ui.github_repository_browser_dialog.threading.Thread", _Held)
    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))
    dialog = GitHubRepositoryBrowserDialog(None, _Remote(), "alice")
    dialog._provider = _Remote()
    dialog._repository = RemoteRepository("github", "owner/repo", html_url="https://x")
    dialog._current_ref = "main"
    dialog.started = started
    yield dialog
    dialog.dialog.Destroy()


def test_a_late_folder_answer_cannot_replace_the_current_one(browser) -> None:
    """Row 70: no request token, so whichever listing answered last won, even
    for a folder or branch the user had already left."""
    browser._load_directory("old")
    browser._current_ref = "dev"
    browser._load_directory("new")
    late, current = browser.started
    current.run()
    late.run()  # the slow answer for the folder already left
    assert [n.name for n in browser._nodes] == ["in-new"]
    assert browser._provider.calls == [("new", "dev"), ("old", "main")]


def test_copy_url_uses_tree_for_a_folder_and_blob_for_a_file(browser, monkeypatch) -> None:
    """Row 71: a folder's Copy URL said /blob/, which GitHub answers with a 404."""
    copied: list[str] = []
    monkeypatch.setattr(browser, "_set_status", lambda text: copied.append(text))
    monkeypatch.setattr(wx.TheClipboard, "Open", lambda: False)
    browser._on_dir_loaded(
        [RemoteNode("docs", "docs", "dir"), RemoteNode("a.py", "a.py", "file", 3)], ""
    )
    browser._list.Select(0)
    browser._on_copy_url(None)
    browser._list.Select(0, False)
    browser._list.Select(1)
    browser._on_copy_url(None)
    urls = [text.split(": ", 1)[1] for text in copied if text.startswith("URL copied")]
    assert urls == [
        "https://github.com/owner/repo/tree/main/docs",
        "https://github.com/owner/repo/blob/main/a.py",
    ]


# -- row 72: the default branch ----------------------------------------------------


@pytest.mark.parametrize("command", ["sarif", "codespace"])
def test_branch_questions_start_from_the_repositorys_default(bench, monkeypatch, command) -> None:
    """Row 72: Upload SARIF and New Codespace offered "main" whatever the
    repository's default branch was."""
    provider = bench.provider
    provider.items.fetch_default_branch = lambda _repo: "trunk"
    offered: list[str] = []
    monkeypatch.setattr(
        type(provider), "_ask_text", lambda _s, _t, _p, **k: offered.append(k["value"]) or ""
    )
    monkeypatch.setattr(type(provider), "_pick_sarif", lambda _s: Path("results.sarif"))
    ref = SimpleNamespace(instance=REPO)
    if command == "sarif":
        provider._do_upload_sarif(ref, None)
    else:
        provider._do_codespace_new(ref, None)
    assert offered == ["trunk"]


def test_an_unreadable_default_branch_still_asks(bench, monkeypatch) -> None:
    def broken(_repo: str) -> str:
        raise RuntimeError("offline")

    bench.provider.items.fetch_default_branch = broken
    offered: list[str] = []
    monkeypatch.setattr(
        type(bench.provider),
        "_ask_text",
        lambda _s, _t, _p, **k: offered.append(k["value"]) or "",
    )
    bench.provider._do_codespace_new(SimpleNamespace(instance=REPO), None)
    assert offered == ["main"]


# -- row 74: Remove Favorite ---------------------------------------------------------


def test_remove_favorite_removes_only_the_chosen_one_of_two_alike(
    wx_session_app, quill_data_dir, monkeypatch
) -> None:
    """Row 74: favorites were kept by title, so removing one of two items
    titled "README" removed both (or neither)."""
    from quill.core.github.saved_items import FavoriteItem
    from quill.core.github.workbench_prefs import WorkbenchPrefs
    from quill.ui.github_workbench_options import WorkbenchOptionsDialog

    one = FavoriteItem("a/one", "issue", "https://github.com/a/one/issues/1", "README")
    two = FavoriteItem("b/two", "issue", "https://github.com/b/two/issues/1", "README")
    saved = SimpleNamespace(pinned=[], favorites=[one, two], saves=0)
    saved.save = lambda: setattr(saved, "saves", saved.saves + 1)
    monkeypatch.setattr(WorkbenchOptionsDialog, "_load_saved", staticmethod(lambda: saved))
    dialog = WorkbenchOptionsDialog(None, WorkbenchPrefs())
    try:
        labels = list(dialog.favorites.GetStrings())
        assert labels == ["README (a/one issue)", "README (b/two issue)"]
        dialog.favorites.SetSelection(0)
        dialog._drop(dialog.favorites)
        dialog.save_lists()
        assert saved.favorites == [two]
        assert saved.saves == 1
    finally:
        dialog.dialog.Destroy()
