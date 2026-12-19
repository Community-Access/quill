"""Level-specific rows and the prompts that protect a plan."""

from dataclasses import replace

from quill.core.github.context_confirm import choice_for
from quill.core.github.context_menu import Confirm, Context, NodeKind, resolve
from quill.core.github.permissions import ViewerContext

V = ViewerContext(repo_role="admin", viewer={"viewerCanClose": True, "viewerCanReopen": True})
BASE = Context(NodeKind.ISSUE, repo="o/r", number=5, node_id="five", viewer=V)


def verbs(ctx):
    return [entry.action.command_id.split(".")[-1] for entry in resolve(ctx).rows]


def test_levels_have_distinct_menus():
    category = replace(BASE, kind=NodeKind.ISSUES_CATEGORY)
    repo = replace(BASE, kind=NodeKind.REPOSITORY)
    org = replace(BASE, kind=NodeKind.ORGANIZATION)
    assert "as_tree" in verbs(category) and "as_tree" not in verbs(repo)
    assert "new_issue" in verbs(category) and "new_issue" in verbs(repo)
    assert "new_issue" not in verbs(org)
    assert "copy_reference" in verbs(BASE)
    assert "load_all_children" in verbs(replace(BASE, kind=NodeKind.LOAD_MORE))
    assert "close_reopen" in verbs(replace(BASE, kind=NodeKind.PULL_REQUEST))
    assert "add_sub_issue" not in verbs(replace(BASE, kind=NodeKind.PULL_REQUEST))


def test_choice_is_narrowest_first_and_cancel_never_expands_the_write():
    ctx = replace(BASE, children_total=4, children_open=3, linked_prs=1)
    command = "github.workbench.close_reopen"
    choice = choice_for(ctx, command)
    assert choice.confirm == Confirm.ASK
    assert choice.choices == (
        "Close #5 only",
        "Preview closing #5 and its 3 open sub-issues",
        "Cancel",
    )
    assert choice.selection(-1) == choice.selection(2) == ()
    assert choice.selection(0) == (5,)
    assert choice.selection(1) == ()
    assert choice.preview_required(1)
    assert not choice.preview_required(-1)
    assert "pull request" in choice.detail


def test_reopen_and_transfer_name_the_parent():
    ctx = replace(BASE, parent_closed=True, parent_number=7, depth=1, state="closed")
    choice = choice_for(ctx, "github.workbench.close_reopen")
    assert choice.choices[0] == "Reopen #5 only" and "#7" in choice.choices[1]
    assert "#7" in choice_for(ctx, "github.workbench.transfer").detail
    assert not choice_for(replace(ctx, children_total=1), "github.workbench.delete_issue").enabled


def test_one_reason_per_barrier_and_no_raw_field_names():
    for ctx in (
        replace(BASE, busy=True),
        replace(BASE, stale=True),
        replace(BASE, repo_archived=True),
        replace(BASE, locked=True),
        replace(BASE, viewer=ViewerContext(repo_role="read")),
    ):
        for row in resolve(ctx).rows:
            reason = row.verdict.reason
            if not row.verdict.enabled:
                assert reason.endswith(".") and len(reason.split()) <= 28
                assert all(token not in reason for token in ("403", "GraphQL", "viewerCan"))
