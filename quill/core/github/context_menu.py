"""Resolve a tree menu from one snapshot. Call again before dispatching a command."""

from dataclasses import replace

from quill.core.github.context_reasons import REASONS
from quill.core.github.context_rules import CHILD_ONLY, HIERARCHY, PARENT_ONLY, RULES
from quill.core.github.context_types import (
    Confirm,
    Context,
    Entry,
    MoveSet,
    NodeKind,
    ResolvedMenu,
    TreeFacts,
    Verdict,
)
from quill.core.github.item_action_tree_rows import PREFIX
from quill.core.github.item_actions import TREE_ACTIONS
from quill.core.github.permissions import check, level_refusal, missing_scopes
from quill.core.github.write_requirements import requirement_for
from quill.core.workbench.actions import ActionRow, ActionTable

__all__ = [
    "Confirm",
    "Context",
    "MoveSet",
    "NodeKind",
    "ResolvedMenu",
    "TreeFacts",
    "Verdict",
    "resolve",
]


def _permission(ctx: Context, verb: str, command: str) -> str:
    need = requirement_for(command)
    if need is None:
        return ""
    requirement, tier = need
    viewer = ctx.viewer
    if ctx.safe_mode:
        return REASONS["safe"]
    if requirement != "local" and not viewer.signed_in:
        return check("sign_in", viewer)
    if reason := level_refusal(viewer.level, tier):
        return reason
    if requirement == "local":
        return ""
    for part in requirement.split("+"):
        key, _, value = part.partition(":")
        if key == "scope" and missing_scopes(viewer.scopes, [value]):
            return REASONS["scope"].format(scope=value)
        if key == "viewer":
            if verb == "close_reopen" and ctx.state == "closed":
                value = "viewerCanReopen"
            if not viewer.viewer.get(value, False):
                return REASONS["permission"]
        elif check(part, viewer):
            if verb in HIERARCHY and viewer.repo_role:
                return REASONS["role"].format(role=viewer.repo_role, repo=ctx.repo)
            return REASONS["permission"]
    if (
        ctx.cross_repo
        and verb in HIERARCHY
        and (not ctx.other_viewer or check("repo:triage", ctx.other_viewer, tier))
    ):
        return REASONS["cross"]
    return ""


def _reason(ctx: Context, verb: str, row: ActionRow) -> str:
    if reason := _permission(ctx, verb, row.command_id):
        return reason
    write = requirement_for(row.command_id)
    if write and ctx.marks:
        if verb not in {"close_reopen", "labels", "assignees", "milestone", "projects"}:
            return REASONS["single"]
        if any(mark.kind != ctx.kind for mark in ctx.marks):
            return REASONS["mixed"]
        for mark in ctx.marks:
            if reason := _reason(replace(mark, marks=()), verb, row):
                return reason
    if write and verb in HIERARCHY and ctx.stale:
        return REASONS["stale"]
    if ctx.loading and verb in {"expand_below", "paste_sub_issue", "indent_sub_issue"}:
        return REASONS["loading"]
    target = ctx if verb == "paste_sub_issue" or ctx.cut is None else replace(ctx, cut=None)
    if verb == "indent_sub_issue":
        if ctx.above_children >= ctx.tree.max_children:
            return REASONS["above_full"].format(limit=ctx.tree.max_children)
        if ctx.depth + ctx.subtree_height > ctx.tree.max_depth:
            return REASONS["depth"].format(
                depth=ctx.depth + ctx.subtree_height, limit=ctx.tree.max_depth
            )
    for rule in RULES[verb]:
        if key := rule(target):
            return REASONS[key].format(
                n=ctx.number,
                count=ctx.siblings if key in {"first", "last"} else ctx.children_total,
                limit=ctx.tree.max_depth if key == "depth" else ctx.tree.max_children,
                depth=ctx.depth + (target.cut.height if target.cut else 1),
            )
    if write and write[0] != "local":
        if ctx.repo_archived:
            return REASONS["archive"].format(repo=ctx.repo)
        if ctx.busy:
            return REASONS["busy"].format(n=ctx.number)
    return ""


def _confirm(ctx: Context, verb: str, row: ActionRow) -> Confirm:
    if verb == "load_all_children" and ctx.children_total > 500:
        return Confirm.PREVIEW
    if verb == "delete_issue":
        return Confirm.TYPED
    if (
        (ctx.marks and requirement_for(row.command_id))
        or (verb == "expand_below" and ctx.children_total > 50)
        or (verb == "paste_sub_issue" and ctx.cut and len(ctx.cut.ids) > 1)
    ):
        return Confirm.PREVIEW
    if verb in {"close_reopen", "transfer"}:
        return Confirm.ASK
    return Confirm.NONE


def resolve(ctx: Context, table: ActionTable = TREE_ACTIONS) -> ResolvedMenu:
    result = []
    for action in table.rows_for(ctx.kind):
        verb = action.command_id.removeprefix(PREFIX)
        if ctx.kind == NodeKind.ISSUE:
            if verb in CHILD_ONLY and not ctx.depth or verb == "plan_root" and ctx.depth:
                continue
            if verb in PARENT_ONLY and not ctx.children_total:
                continue
            if verb == "comment" and ctx.children_total:
                action = replace(action, group="Details")
            if verb == "plan_root" and ctx.is_plan_root:
                action = replace(action, label="Clear Plan Root")
            if verb == "expand_issue" and ctx.expanded:
                action = replace(action, label="Collapse")
        if verb == "close_reopen":
            action = replace(action, label="Reopen..." if ctx.state == "closed" else "Close...")
        reason = _reason(ctx, verb, action)
        confirm = Confirm.NONE if reason else _confirm(ctx, verb, action)
        scope = "marked" if ctx.marks and requirement_for(action.command_id) else "one"
        result.append(
            Entry(action, Verdict(True, not reason, reason, confirm, action.label, scope))
        )
    return ResolvedMenu(tuple(result))
