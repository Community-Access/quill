"""Named rules for cached tree state. No network access and no UI."""

from collections.abc import Callable

from quill.core.ai import agent_release_scope
from quill.core.github.context_types import Context
from quill.core.github.permissions import check

CHILD_ONLY = {
    "move_sub_issue",
    "move_sub_issue_down",
    "indent_sub_issue",
    "outdent_sub_issue",
    "remove_sub_issue",
}
PARENT_ONLY = {"sub_issues", "expand_issue", "expand_below", "collapse_below", "copy_outline"}
LINKS = {"add_sub_issue", "create_sub_issue", "paste_sub_issue", "indent_sub_issue"}
HIERARCHY = CHILD_ONLY | LINKS | {"sub_issues", "relationships", "convert_tasks"}


def nothing_cut(ctx: Context) -> str:
    if not ctx.cut or not ctx.cut.ids:
        return "empty_cut"
    return "stale" if ctx.cut.stale else ""


def not_under_own_descendant(ctx: Context) -> str:
    if ctx.cut and set(ctx.cut.ids).intersection((*ctx.ancestors, ctx.node_id)):
        return "cycle"
    if ctx.cut and ctx.cut.parents and set(ctx.cut.parents) == {ctx.node_id}:
        return "same"
    return ""


def children_below_cap(ctx: Context) -> str:
    size = len(ctx.cut.ids) if ctx.cut else 1
    return "cap" if ctx.children_total + size > ctx.tree.max_children else ""


def depth_fits(ctx: Context) -> str:
    return "depth" if ctx.depth + (ctx.cut.height if ctx.cut else 1) > ctx.tree.max_depth else ""


def has_sibling_above(ctx: Context) -> str:
    return "first" if ctx.position <= 1 else ""


def has_sibling_below(ctx: Context) -> str:
    return "last" if ctx.position >= ctx.siblings else ""


def has_children(ctx: Context) -> str:
    return "few" if ctx.children_total < 2 else ""


def lock_blocks_comment(ctx: Context) -> str:
    return "locked" if ctx.locked and check("repo:write", ctx.viewer) else ""


def delete_has_children(ctx: Context) -> str:
    return "parent" if ctx.children_total else ""


def transfer_has_children(ctx: Context) -> str:
    return "transfer" if ctx.children_total else ""


def convert_has_tasks(ctx: Context) -> str:
    return "tasks" if ctx.has_tasks is False else ""


def open_issue(ctx: Context) -> str:
    return "closed" if ctx.state == "closed" else ""


def retry_error(ctx: Context) -> str:
    return "" if ctx.state == "error" else "hold"


def always(ctx: Context) -> str:
    return ""


Rule = Callable[[Context], str]
RULES: dict[str, tuple[Rule, ...]] = {
    "add_sub_issue": (children_below_cap, depth_fits),
    "create_sub_issue": (children_below_cap, depth_fits),
    "paste_sub_issue": (nothing_cut, not_under_own_descendant, children_below_cap, depth_fits),
    "indent_sub_issue": (has_sibling_above, depth_fits),
    "move_sub_issue": (has_sibling_above,),
    "move_sub_issue_down": (has_sibling_below,),
    "sub_issues": (has_children,),
    "comment": (lock_blocks_comment,),
    "react": (lock_blocks_comment,),
    "delete_issue": (delete_has_children,),
    "transfer": (transfer_has_children,),
    "convert_tasks": (convert_has_tasks,),
    "assign_copilot": (open_issue,),
    "retry_children": (retry_error,),
}

# These commands need only the shared permission and state checks.
RULES.update({
    name: (always,)
    for name in [
        "agent_merge",
        "agent_merge_off",
        "agent_merge_on",
        "ai_pr_description",
        "ai_release_notes",
        "ai_reviewer_brief",
        "ai_task_breakdown",
        "assignees",
        "auto_merge",
        "close_reopen",
        "collapse_below",
        "commit_comments",
        "copilot_code_review",
        "copy_link",
        "copy_outline",
        "create_branch",
        "cut_sub_issue",
        "dependabot_command",
        "dependency_review",
        "diff",
        "edit_tasks",
        "edit_title",
        "expand_below",
        "expand_issue",
        "favorite",
        "help_view",
        "issue_fields",
        "issue_type",
        "labels",
        "link_closing_pull",
        "load_children",
        "lock",
        "manage_reviews",
        "merge",
        "merge_queue",
        "merge_selected",
        "milestone",
        "not_duplicate",
        "open",
        "open_codespaces",
        "open_github_dev",
        "open_on_github",
        "open_patch",
        "outdent_sub_issue",
        "pin",
        "plan_root",
        "projects",
        "properties",
        "pull_codespace",
        "pull_for_issue",
        "react_comment",
        "read_as_document",
        "refresh",
        "related",
        "relationships",
        "remove_sub_issue",
        "rerequest_review",
        "resolve_conflicts",
        "revert_pull",
        "review",
        "start_worktree",
        "subscribe",
        "summarize",
        "timeline",
        "unlink_branch",
        "unlink_closing_pull",
        "watch_pull_request",
        "unwatch_pull_request",
        "review_watched_failures",
        "inspect_watched_failure_log",
        "watch_readiness",
        "why",
        "why_cant_merge",
    ]
})

if agent_release_scope.released(agent_release_scope.PreviewFeature.PR_REPAIR):
    RULES["review_local_repair_setup"] = (always,)

RULES.update({
    verb: (always,)
    for verb in (
        "new_issue",
        "master_plan",
        "open_plan",
        "as_tree",
        "as_list",
        "copy_reference",
        "load_all_children",
        "why_load_failed",
    )
})
