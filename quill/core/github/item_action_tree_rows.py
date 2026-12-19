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
        action("add_sub_issue", "Add Sub-issue...", "Choose an existing issue to link here."),
        *(r for r in rest if r.command_id.removeprefix(PREFIX) in top),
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


def tree_table(table: ActionTable) -> ActionTable:
    return ActionTable(
        {
            NodeKind.ISSUE: issue_rows(table),
            NodeKind.PULL_REQUEST: existing(table, "pull_request"),
            NodeKind.ORGANIZATION: existing(table, "node"),
            NodeKind.REPOSITORY: existing(table, "node"),
            NodeKind.ISSUES_CATEGORY: existing(table, "node"),
            NodeKind.LOAD_MORE: [
                action(
                    "load_children", "Load More", "Get the next page of sub-issues.", default=True
                )
            ],
            NodeKind.PLACEHOLDER: [
                action("retry_children", "Retry", "Try loading the sub-issues again.", default=True)
            ],
        },
        properties_command=PROPERTIES_COMMAND,
    )
