"""Grouped actions for issue trees. Reuse the provider's labels and F1 words."""

from dataclasses import replace

from quill.core.github.context_types import NodeKind
from quill.core.github.item_action_parts import PROPERTIES_COMMAND
from quill.core.github.permissions import WriteTier
from quill.core.github.write_requirements import requirement_for
from quill.core.workbench.actions import ActionRow, ActionTable, Tier

PREFIX = "github.workbench."
LEVELS = {
    WriteTier.ORGANIZING: Tier.ORGANIZE,
    WriteTier.VISIBLE: Tier.WRITE,
    WriteTier.ACCESS: Tier.WRITE,
    WriteTier.DESTRUCTIVE: Tier.DESTRUCTIVE,
}


def action(
    verb: str, label: str, help_text: str, group: str = "", *, default: bool = False
) -> ActionRow:
    command = PREFIX + verb
    need = requirement_for(command)
    return ActionRow(
        command,
        label,
        LEVELS[need[1]] if need else Tier.READ,
        need[0] if need else "",
        help_text,
        default,
        group=group,
    )


def existing(table: ActionTable, kind: str, group: str = "") -> list[ActionRow]:
    rows = []
    for original in table.rows_for(kind):
        if kind == "node" and original.command_id.removeprefix(PREFIX) not in {
            "refresh",
            "open_on_github",
            "help_view",
            "why",
            "properties",
        }:
            continue
        need = requirement_for(original.command_id)
        rows.append(
            replace(
                original,
                group=group,
                requirement=need[0] if need else original.requirement,
                tier=LEVELS[need[1]] if need else original.tier,
            )
        )
    return rows


def issue_rows(table: ActionTable) -> list[ActionRow]:
    base = existing(table, "issue")
    first, *rest, properties = base
    top = {"comment", "close_reopen"}
    hierarchy = {"sub_issues"}
    details = {
        "labels",
        "assignees",
        "milestone",
        "issue_type",
        "projects",
        "edit_title",
        "relationships",
        "lock",
        "pin",
        "edit_tasks",
        "convert_tasks",
        "issue_fields",
        "react",
    }
    return [
        first,
        action("expand_issue", "Expand", "Show or hide the sub-issues."),
        next(r for r in rest if r.command_id == PREFIX + "comment"),
        action("add_sub_issue", "Add Sub-issue...", "Choose an existing issue to link here."),
        next(r for r in rest if r.command_id == PREFIX + "close_reopen"),
        *(
            action(verb, label, help_text, "Hierarchy")
            for verb, label, help_text in (
                ("cut_sub_issue", "Cut", "Choose a new parent with Paste as Sub-issue."),
                ("paste_sub_issue", "Paste as Sub-issue", "Move the cut issue under this one."),
                ("move_sub_issue", "Move Up", "Move before the preceding sibling."),
                ("move_sub_issue_down", "Move Down", "Move after the following sibling."),
                ("indent_sub_issue", "Indent", "Make this a child of the issue above."),
                ("outdent_sub_issue", "Outdent", "Move to the level of its parent."),
                (
                    "remove_sub_issue",
                    "Remove from Parent",
                    "Keep the issue and remove its parent link.",
                ),
                ("create_sub_issue", "Create Sub-issue...", "Create and link a new issue here."),
                ("plan_root", "Set Plan Root", "Remember where this plan starts on this device."),
                ("expand_below", "Expand All Below", "Show the issues under this one."),
                ("collapse_below", "Collapse All Below", "Hide the issues under this one."),
                ("copy_outline", "Copy Outline", "Copy the loaded plan as an outline."),
            )
        ),
        *(
            replace(r, group=group)
            for group, verbs in (("Hierarchy", hierarchy), ("Details", details))
            for r in rest
            if r.command_id.removeprefix(PREFIX) in verbs
        ),
        action(
            "copy_reference",
            "Copy Reference",
            "Copy this issue's number with a number sign.",
            "More",
        ),
        *(
            replace(r, group="More")
            for r in rest
            if r.command_id.removeprefix(PREFIX)
            not in top | hierarchy | details | {"transfer", "delete_issue"}
        ),
        *(
            replace(r, group="More")
            for r in rest
            if r.command_id.removeprefix(PREFIX) in {"transfer", "delete_issue"}
        ),
        properties,
    ]


def navigation(table: ActionTable, category: bool) -> list[ActionRow]:
    first, *rest, props = existing(table, "node")
    options = [
        action("new_issue", "New Issue...", "Open the form for a new issue."),
        action("master_plan", "Go to Master Plan", "Open the configured master plan."),
        action("open_plan", "Open the Plan", "Follow this repository's plan root."),
        action("copy_link", "Copy Link", "Copy the web address for this view."),
    ]
    if category:
        options.extend([
            action("as_tree", "As Tree", "Show the parent and child issue hierarchy.", "View"),
            action("as_list", "As List", "Show the original issue columns.", "View"),
            action(
                "plan_root",
                "Set Plan Root...",
                "Choose a top-level issue as this plan's root.",
                "View",
            ),
        ])
    return [first, *options, *(replace(r, group="More") for r in rest), props]


def pull_rows(table: ActionTable) -> list[ActionRow]:
    first, *rest, props = existing(table, "pull_request")
    issue = existing(table, "issue")
    extra = {"close_reopen", "lock", "pin", "issue_type", "create_branch", "assign_copilot"}
    commands = {r.command_id for r in rest}
    details = {
        "copy_link",
        "open_on_github",
        "timeline",
        "read_as_document",
        "summarize",
        "react",
        "labels",
        "assignees",
        "milestone",
        "projects",
        "edit_title",
        "favorite",
        "subscribe",
        "related",
        "lock",
        "pin",
        "issue_type",
    }
    additions = [
        r
        for r in issue
        if r.command_id.removeprefix(PREFIX) in extra and r.command_id not in commands
    ]
    return [
        first,
        *(
            replace(
                r,
                group=""
                if r.command_id.removeprefix(PREFIX) in {"comment", "close_reopen", "diff"}
                else "Details"
                if r.command_id.removeprefix(PREFIX) in details
                else "More",
            )
            for r in rest + additions
        ),
        props,
    ]


def tree_table(table: ActionTable) -> ActionTable:
    return ActionTable(
        {
            NodeKind.ISSUE: issue_rows(table),
            NodeKind.PULL_REQUEST: pull_rows(table),
            NodeKind.ORGANIZATION: existing(table, "node"),
            NodeKind.REPOSITORY: navigation(table, False),
            NodeKind.ISSUES_CATEGORY: navigation(table, True),
            NodeKind.LOAD_MORE: [
                action(
                    "load_children", "Load More", "Get the next page of sub-issues.", default=True
                ),
                action(
                    "load_all_children", "Load All...", "Read all remaining pages for this parent."
                ),
            ],
            NodeKind.PLACEHOLDER: [
                action(
                    "retry_children", "Retry", "Try loading the sub-issues again.", default=True
                ),
                action("why_load_failed", "Why Did This Fail?", "Read the last loading error."),
            ],
        },
        properties_command=PROPERTIES_COMMAND,
    )
