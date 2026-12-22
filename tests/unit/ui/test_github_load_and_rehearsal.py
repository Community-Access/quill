"""Rehearsal, cache and dialog outcomes with no live GitHub access."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from quill.core.github import conditional_requests as cache
from quill.core.github import template_save as templates
from quill.core.github.dry_run import DRY_RUN, DryRunStop
from quill.core.github.pr_review import PullReviewClient
from quill.ui import github_items_dialog as items
from quill.ui.github_release_notes_dialog import GitHubReleaseNotesDialog


@pytest.fixture
def rehearsal():
    previous = DRY_RUN.on
    DRY_RUN.set(True)
    try:
        yield
    finally:
        DRY_RUN.set(previous)


@pytest.mark.parametrize(
    "call",
    [
        lambda c: c.submit_review("a/b", 1, "approve"),
        lambda c: c.reply_to_thread("a/b", 1, 2, "Reply"),
        lambda c: c.request_reviewers("a/b", 1, ["reader"]),
        lambda c: c.set_draft("a/b", 1, True),
        lambda c: c.update_branch("a/b", 1),
    ],
)
def test_review_rehearsal_never_reaches_provider(rehearsal, call):
    provider = Mock(is_authenticated=True)
    with pytest.raises(DryRunStop):
        call(PullReviewClient(provider))
    provider._repo.assert_not_called()


@pytest.mark.parametrize(
    "call",
    [
        lambda r, p: templates.save_template(r, p, "text", expected_sha=""),
        lambda r, p: templates.rename_templates(r, p, "docs", [("old", "new")]),
        lambda r, p: templates.files_pull_request(
            r, "a/b", "main", [("a", "new", "")], title="T", body="", branch_stem="b"
        ),
    ],
)
def test_template_rehearsal_stops_before_writes(rehearsal, call):
    plan = templates.SavePlan("a/b", "a", "main", False, True, "")
    repo = Mock()
    with pytest.raises(DryRunStop):
        call(repo, plan)
    assert not repo.mock_calls


def test_alternating_accounts_and_burst(tmp_path, monkeypatch):
    path = tmp_path / "cache.json"
    write = Mock(wraps=cache.write_json_atomic)
    monkeypatch.setattr(cache, "write_json_atomic", write)
    # Hold the asynchronous flush until the explicit save, even on a slow runner.
    monkeypatch.setattr(cache.threading, "Timer", Mock())
    # Slow runners must not age out the coalescing window during the burst.
    monkeypatch.setattr(cache, "time", Mock(wraps=cache.time, monotonic=lambda: 0.0))
    a, b = [cache.EtagCache.load(token, path=path) for token in ("one", "two")]
    a.put("a", "1", 1)
    b.put("b", "2", 2)
    for i in range(10):
        a.put("a", str(i), i)
    a.save()
    assert cache.EtagCache.load("two", path=path).get("b") == ("2", 2)
    assert cache.EtagCache.load("one", path=path).get("a") == ("9", 9)
    assert write.call_count <= 3


@pytest.mark.parametrize("mode", ["missing", "same", "empty", "busy", "refused"])
def test_release_errors_spoken_once(mode):
    dlg = object.__new__(GitHubReleaseNotesDialog)
    dlg._status = Mock()
    dlg._announce = Mock()
    dlg._wx = Mock()
    dlg._wx.TheClipboard.Open.return_value = mode != "busy"
    dlg._wx.TheClipboard.SetData.return_value = False

    def field(text):
        return NS(GetValue=lambda: text)

    if mode in ("same", "missing"):
        dlg._target = dlg._target_commitish = field("v1")
        dlg._previous = field("v1" if mode == "same" else "")
        dlg._on_generate(None)
    else:
        dlg._name = field("")
        dlg._body = field("" if mode == "empty" else "notes")
        dlg._on_copy(None)
    dlg._announce.assert_called_once_with(dlg._status.SetLabel.call_args.args[0])


@pytest.mark.parametrize("outcome", ["old", "closed", "failed", "moved"])
def test_latest_load_owns_rows_and_focus(monkeypatch, outcome):
    dlg = object.__new__(items.GitHubItemsDialog)
    dlg._page = 1
    dlg._repo = "a/b"
    dlg._view = "issues"
    dlg._show = "both"
    dlg._state = "open"
    dlg._list = Mock()
    dlg._refresh_btn = Mock()
    dlg._load_btn = Mock()
    dlg._more_btn = Mock()
    dlg._repo_ctrl = Mock()
    focused = [dlg._refresh_btn]
    for control in (dlg._list, dlg._refresh_btn):
        control.SetFocus.side_effect = lambda c=control: focused.__setitem__(0, c)
    dlg._wx = NS(Window=NS(FindFocus=lambda: focused[0]), CallAfter=lambda f, *a: f(*a))
    dlg._clear_list = Mock()
    dlg._set_status = Mock()
    dlg._on_rows_loaded = Mock()
    dlg._fetch = Mock(return_value=["item"])
    dlg._load_reference_rows = lambda r, v, rows: rows
    jobs = []

    def thread(*, target, args, daemon):
        return NS(start=lambda: jobs.append(lambda: target(*args)))

    monkeypatch.setattr(items.threading, "Thread", thread)
    dlg._reload()
    if outcome == "old":
        dlg._repo = "a/c"
        dlg._reload()
        jobs[1]()
        jobs[0]()
        dlg._on_rows_loaded.assert_called_once()
    elif outcome == "closed":
        dlg._closed = True
        jobs[0]()
        dlg._on_rows_loaded.assert_not_called()
    else:
        assert focused[0] is dlg._list
        if outcome == "moved":
            focused[0] = other = Mock()
        dlg._fetch.side_effect = ValueError("offline")
        jobs[0]()
        assert focused[0] is (other if outcome == "moved" else dlg._refresh_btn)
        assert "offline" in dlg._set_status.call_args.args[0]
