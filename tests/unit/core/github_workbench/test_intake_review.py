"""Keyboard routes with synthetic GitHub replies."""

from types import SimpleNamespace as NS

import pytest

from quill.core.github.items_provider import GitHubPullDiff, GitHubPullFile

FILE = GitHubPullFile("news.md", "modified", patch="@@ -2 +2 @@\n-old\n+new")
DIFF = GitHubPullDiff(7, "Notes", "main", "base", "notes", "head", (FILE,))


@pytest.mark.parametrize("task", ["pr_description", "reviewer_brief"])
def test_grounded_drafts_cite_lines_and_bound_evidence(task):
    from quill.core.github.ai_context import build_pull_request_draft_request

    result = build_pull_request_draft_request("a/b", DIFF, [FILE], task=task)
    assert "news.md#L2" in result.prompt and "head" in result.prompt
    short = build_pull_request_draft_request("a/b", DIFF, [FILE], task=task, context_limit=12)
    assert len(short.evidence) == 12 and short.omitted and "truncated" in short.prompt


def test_explain_uses_selected_file_and_thread_comments_keep_ids(monkeypatch):
    from quill.core.github.thread_summary import compose_thread_text
    from quill.ui import github_pr_diff_dialog as ui

    prompts = []

    def explain(text):
        prompts.append(text)
        return "Draft"

    monkeypatch.setattr(ui.threading, "Thread", lambda target, daemon: NS(start=target))
    frame = NS(
        _ai_in_flight=False,
        _current_file=FILE,
        _last_diff_text="Line 2",
        _repo="a/b",
        _diff=DIFF,
        _ai_acquire=lambda: explain,
        _load_token=1,
        _explain_btn=NS(Enable=lambda x: None),
        _detail=NS(SetValue=lambda x: None),
        _wx=NS(CallAfter=lambda *a: None),
        _explanation_ready=None,
    )
    ui.GitHubPullDiffDialog._explain_selected_change(frame, None)
    assert "news.md#L2" in prompts[0]
    assert "issuecomment-41" in compose_thread_text("News", "Jo", "", [{"id": "41", "body": "Yes"}])


def test_workbench_checks_before_creating_and_cancel_keeps_the_draft():
    from quill.ui.github_workbench_items import GitHubWorkbenchItemsMixin

    prompts = []

    def search(repo, query, limit):
        assert repo == "a/b" and "in:title" in query
        return [NS(number=22, title="News update")]

    frame = NS(
        items=NS(search_items=search),
        _background=lambda label, work, done: done(work()),
        _confirm=lambda title, text: True if title.startswith("Check") else prompts.append(text),
    )
    GitHubWorkbenchItemsMixin._preview_and_create(
        frame, "a/b", "News update", "", (), (), "Preview"
    )
    assert "#22" in prompts[0] and "News update" in prompts[0]


def test_local_reply_inserts_only(tmp_path, monkeypatch):
    from quill.ui.github_comment_composer import CommentComposer

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    inserted = []
    frame = NS(
        api=NS(local_key="first"),
        repository="a/b",
        text=lambda: "Thanks",
        _ask=lambda *a: "Greeting",
        _say=lambda text: None,
        _pick=lambda *a: 0,
        insert=lambda text, msg: inserted.append(text),
    )
    CommentComposer.save_local_reply(frame)
    CommentComposer.insert_local_reply(frame)
    assert inserted == ["Thanks"]
    frame.api.local_key = "other"
    CommentComposer.insert_local_reply(frame)
    assert inserted == ["Thanks"]


def test_suggestion_exact_preview_and_stale_source():
    from quill.core.github.suggestion_apply import prepare

    comment = NS(
        body="```suggestion\nBetter\n```",
        line=2,
        start_line=2,
        side="RIGHT",
        path="news.md",
        outdated=False,
        commit_id="head",
    )
    plan = prepare(comment, "head", "notes", b"Title\r\nold\r\n")
    assert "-old" in plan.preview and "+Better" in plan.preview
    assert plan.after == b"Title\r\nBetter\r\n"
    assert not plan.current("other", "notes", plan.before)
    assert not plan.current("head", "notes", b"Changed")
    with pytest.raises(ValueError):
        prepare(comment, "other", "notes", plan.before)


def test_checklist_keeps_independent_pr_heads():
    from quill.core.github.review_checklist import Checklist

    checks = Checklist()
    checks.toggle("head", 0)
    assert checks.rows("head")[0].startswith("Done")
    assert not checks.rows("new")[0].startswith("Done")


@pytest.mark.parametrize("field", ["labels", "milestone", "assignees"])
def test_item_triage_reaches_one_sheet_for_the_whole_selection(field):
    from quill.core.github.items_provider import GitHubItem
    from quill.ui.github_workbench_properties import GitHubWorkbenchPropertiesMixin as Mixin

    received = []

    class Panel(Mixin):
        def _open_many(self, targets, page, focus):
            received.append(([t.ident["number"] for t in targets], page, focus))

        def account_name(self):
            return "reviewer"

    panel = Panel()
    rows = [GitHubItem(i, "News", "open", "", False) for i in (11, 12)]
    panel.frame = NS(selected_indices=lambda: [0, 1], rows=rows)
    assert panel.open_sheet_at(field, NS(instance="a/b"), rows[0])
    assert received == [(["11", "12"], "organize", field)]


def test_commit_rechecks_head_content_and_role(monkeypatch, tmp_path):
    import base64

    from quill.core.github import accounts
    from quill.core.github import suggestion_apply as sa

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(accounts, "active_github_account", lambda: None)
    comment = NS(
        body="```suggestion\nHello\n```",
        line=1,
        start_line=1,
        side="RIGHT",
        path="news.md",
        outdated=False,
        commit_id="head",
    )
    plan = sa.prepare(comment, "head", "notes", b"News\n")
    replies = {
        "/user": {"login": "reviewer"},
        "/repos/a/b": {"permissions": {"push": True}, "default_branch": "main"},
        "/repos/a/b/pulls/7": {
            "state": "open",
            "base": {"ref": "main"},
            "head": {"repo": {"full_name": "a/b"}, "ref": "notes", "sha": "head"},
        },
        "/repos/a/b/contents/news.md": {
            "type": "file",
            "encoding": "base64",
            "path": "news.md",
            "content": base64.b64encode(b"Changed"),
        },
    }
    writes = []

    def graphql(query, data):
        writes.append(data["input"])
        return {"createCommitOnBranch": {"commit": {"oid": "confirmed"}}}

    api = NS(rest=lambda verb, path, **kwargs: NS(data=replies[path]), graphql=graphql)
    with pytest.raises(ValueError):
        sa.commit(api, "a/b", 7, plan)
    replies["/repos/a/b/contents/news.md"]["content"] = base64.b64encode(plan.before)
    assert not writes
    sa.commit(api, "a/b", 7, plan)
    assert writes[0]["expectedHeadOid"] == "head"
    assert base64.b64decode(writes[0]["fileChanges"]["additions"][0]["contents"]) == plan.after
    replies["/repos/a/b"]["permissions"] = {"pull": True}
    with pytest.raises(ValueError):
        sa.commit(api, "a/b", 7, plan)
    assert len(writes) == 1


@pytest.mark.parametrize("why", ["binary", "too large"])
def test_diff_discloses_content_it_cannot_display(monkeypatch, why):
    from quill.ui import github_pr_diff_dialog as ui

    shown = []

    def get(*args):
        raise ui.GitHubItemsError(why)

    monkeypatch.setattr(ui.threading, "Thread", lambda target, daemon: NS(start=target))
    frame = NS(
        _files=NS(GetSelection=lambda: 0),
        _diff=DIFF,
        _load_token=1,
        _cancel_pending_fetch=lambda: None,
        _closed=False,
        _explain_btn=NS(Enable=lambda x: None),
        _fill_patch_lines=lambda f: None,
        _initial_line=0,
        _hunk=NS(SetValue=lambda x: None),
        _detail=NS(SetValue=lambda x: None),
        _provider=NS(fetch_file_text=get),
        _repo="a/b",
        _wx=NS(CallAfter=lambda fn, *args: fn(*args)),
        _on_diff_ready=lambda token, text: shown.append(text),
    )
    ui.GitHubPullDiffDialog._on_select(frame, None)
    assert why in shown[0] and FILE.patch in shown[0]
