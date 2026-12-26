"""GitHub item actions (PRD section 5). Enter reads first and Properties stays last.

The Item menu mirrors the grouped issue commands as a flat list.
"""

from __future__ import annotations

from quill.core.github.across_actions import ACROSS_ROWS
from quill.core.github.item_action_parts import (
    _ACCOUNT_ACTIONS,
    _ASSIGNEES,
    _COMMENT,
    _COPY_LINK,
    _D,
    _LABELS,
    _O,
    _OPEN_WEB,
    _PROPERTIES,
    _PROTECT_BRANCH,
    _R,
    _REACT,
    _READ_DOC,
    _REMOVE_PROTECTION,
    _W,
    _WORKTREE,
    ACCOUNT_ROWS,
    AUTHORING_ROWS,
    COLLAB_ROWS,
    PROJECT_ROWS,
    PROPERTIES_COMMAND,
    _a,
    _default,
)
from quill.core.github.item_action_tree_rows import tree_table
from quill.core.github.item_shortcuts import DELETE_COMMANDS, NEW_HERE
from quill.core.github.quick_tables import QUICK_ROWS
from quill.core.workbench.actions import ActionRow, ActionTable

__all__ = [
    "CODESPACES_COMMAND",
    "CODESPACES_ROW_TYPES",
    "DELETE_COMMANDS",
    "GITHUB_ACTIONS",
    "NEW_HERE",
    "PROPERTIES_COMMAND",
    "RATE_LIMIT_COMMAND",
]

CODESPACES_COMMAND = "github.workbench.open_codespaces"
RATE_LIMIT_COMMAND = "github.workbench.rate_limit"
CODESPACES_ROW_TYPES = frozenset({"repository", "branch", "pull_request"})

_CODESPACES = ActionRow(
    CODESPACES_COMMAND,
    "Open in Codespaces...",
    _W,
    "sign_in",
    "Open GitHub's Codespaces page for this. Starting a Codespace can cost money, "
    "so QUILL asks first.",
)
# One row per field (decision 11: no key of its own; each opens the sheet with
# focus on its field, and Alt+Enter remembers the page for next time).
_EDIT_TITLE = _a("edit_title", "Edit Title...", _W, "sign_in", "Open its sheet at the title.")
_MILESTONE = _a("milestone", "Milestone...", _W, "triage", "Set or clear its milestone.")
_PROJECTS = _a(
    "projects", "Projects...", _W, "sign_in", "Add it to Projects, take it out, or make one."
)
_TIMELINE = _a("timeline", "View Timeline...", help="Everything that happened to it, in order.")
_SUMMARIZE = _a("summarize", "Summarize Discussion", _R, "ai", "An AI summary of the thread.")
_FAVORITE = _a("favorite", "Add to or Remove from Favorites", _O, "", "Keep it in Favorites.")
_COMMIT_COMMENTS = _a(
    "commit_comments", "Commit Comments...", help="Comments on the commit and its lines."
)
_COMPARE_DEFAULT = _a(
    "compare_default",
    "Compare With Default",
    help="Compare it with the default branch: commits each way, files, any open pull request.",
)
_COMPARE_PREVIOUS = _a(
    "compare_previous",
    "Compare With Previous",
    help="Compare it with the one before: the previous tag or release, or a commit's parent.",
)

_ROWS: dict[str, tuple[ActionRow, ...]] = {
    "issue": (
        _default("open", "Open", "Read the issue and its comments in the details pane."),
        _COMMENT,
        _a(
            "close_reopen",
            "Close or Reopen...",
            _W,
            "triage",
            "Close it with a reason, or reopen it.",
        ),
        _LABELS,
        _ASSIGNEES,
        _COPY_LINK,
        _OPEN_WEB,
        _MILESTONE,
        _PROJECTS,
        _EDIT_TITLE,
        _REACT,
        _TIMELINE,
        _READ_DOC,
        _SUMMARIZE,
        _WORKTREE,
        _a("assign_copilot", "Assign to Copilot...", _W, "push", "Ask Copilot to work on it."),
        _a("lock", "Lock or Unlock Conversation...", _W, "triage", "Stop or allow new comments."),
        _a("pin", "Pin or Unpin Issue", _O, "triage", "Pin it to the top of the issues list."),
        _a("transfer", "Transfer Issue...", _W, "push", "Move it to another repository."),
        _a(
            "edit_tasks",
            "Check or Uncheck a Task...",
            _W,
            "triage",
            "Turn over one item of its task list.",
        ),
        _a(
            "convert_tasks",
            "Convert Tasks to Sub-issues...",
            _W,
            "triage",
            "Make each plain task an issue of its own, linked in place.",
        ),
        _a(
            "create_branch",
            "Create Branch for This Issue...",
            _W,
            "push",
            "Make a branch from the default branch, linked to it as its Development.",
        ),
        _a("unlink_branch", "Unlink Branch...", _W, "push", "Unlink a branch; the branch stays."),
        _a("not_duplicate", "Not a Duplicate...", _W, "triage", "Take back 'duplicate of #n'."),
        _a("issue_type", "Set Issue Type...", _W, "triage", "Bug, feature, task and so on."),
        _a("sub_issues", "Reorder Sub-issues...", _W, "triage", "Change the order of sub-issues."),
        _a(
            "relationships",
            "Relationships...",
            _W,
            "triage",
            "Parent, sub-issues, and blocked by: read, add and remove.",
        ),
        _a("issue_fields", "Issue Fields...", _W, "triage", "Set or clear the owner's fields."),
        _a("delete_issue", "Delete Issue...", _D, "admin", "Delete it for good; asks first."),
        _FAVORITE,
        _PROPERTIES,
    ),
    "pull_request": (
        _default("review", "Review...", "Read the review threads and checks, and review it."),
        _a("diff", "File Differences...", help="The changed files, one comparison per file."),
        _COMMENT,
        _a("merge", "Merge...", _W, "push", "Merge it, with the methods the repository allows."),
        _a(
            "why_cant_merge",
            "Why Can't I Merge?",
            help="Whether it can merge, or each rule that blocks it, for the commit it is at.",
        ),
        _a(
            "watch_pull_request",
            "Watch This Pull Request...",
            _O,
            "",
            "Check this pull request about every two minutes while this window is open.",
        ),
        _a(
            "unwatch_pull_request",
            "Stop Watching This Pull Request",
            _O,
            "",
            "Stop this window's pull request watch.",
        ),
        _a(
            "review_watched_failures",
            "Review Watched Failures...",
            help="Verify the same commit and failed checks, then read their names.",
        ),
        _a(
            "inspect_watched_failure_log",
            "Inspect Watched Failure Log...",
            help="Choose one verified failed Actions job and confirm a bounded local log review.",
        ),
        _a("watch_readiness", "Watch Readiness", _O, "", "Say when it can merge, or stops."),
        _a(
            "merge_selected",
            "Merge Selected...",
            _W,
            "push",
            "Merge the selected pull requests one at a time, each checked on its own, "
            "after a preview of which will merge and which will not.",
        ),
        _a(
            "auto_merge",
            "Auto-Merge...",
            _W,
            "push",
            "Have it merge itself when it can, or turn that off.",
        ),
        _a(
            "manage_reviews",
            "Reviews...",
            _W,
            "push",
            "Read, change, dismiss, submit or delete a review.",
        ),
        _a(
            "pull_codespace",
            "Open in a Codespace",
            _W,
            "sign_in",
            "Make a codespace on its branch.",
        ),
        _a(
            "merge_queue",
            "Add to or Remove from Merge Queue...",
            _W,
            "push",
            "Queue it to merge after the pull requests ahead of it, or take it out.",
        ),
        _a(
            "open_patch",
            "Open Patch in Editor",
            help="Its whole change as one unified diff, every file, to read, save or apply.",
        ),
        _a(
            "revert_pull",
            "Revert Pull Request...",
            _W,
            "push",
            "Open a pull request that undoes this merged one, as the web's Revert does.",
        ),
        _a(
            "resolve_conflicts",
            "Resolve Conflicts in a Worktree...",
            _O,
            "",
            "Merge its base into its branch in a folder of its own, and resolve each conflict.",
        ),
        _COPY_LINK,
        _OPEN_WEB,
        _WORKTREE,
        _CODESPACES,
        _COMMIT_COMMENTS,
        _TIMELINE,
        _READ_DOC,
        _SUMMARIZE,
        _REACT,
        _LABELS,
        _ASSIGNEES,
        _MILESTONE,
        _PROJECTS,
        _EDIT_TITLE,
        _FAVORITE,
        _PROPERTIES,
    ),
    "run": (
        _default("jobs", "Jobs and Logs", "The run's jobs, steps and logs."),
        _a("what_failed", "What Failed...", help="The failing steps and their log lines."),
        _a("rerun_failed", "Re-run Failed Jobs Only", _W, "push", "Run only what failed again."),
        _a("rerun", "Re-run Workflow", _W, "push", "Run the whole workflow again."),
        _a("cancel_run", "Cancel Run...", _W, "push", "Stop the run. QUILL asks first."),
        _a(
            "rerun_job", "Re-run One Job...", _W, "push", "One job again, with debug logs if asked."
        ),
        _a("force_cancel_run", "Force Cancel...", _W, "push", "When Cancel has not stopped it."),
        _a("download_run_logs", "Download Logs...", help="Every log of the run, as a zip file."),
        _a("delete_run_logs", "Delete Logs...", _D, "push", "Delete its logs; the run stays."),
        _a("run_approvals", "Approvals", help="Who approved or rejected its deployments."),
        _a("run_attempts", "Earlier Attempts...", help="How an earlier attempt went, or its logs."),
        _a("artifacts", "View Artifacts...", help="Files the run produced, to download."),
        _OPEN_WEB,
        _a("check_status", "Combined Check Status", help="Every check on the commit, at once."),
        _a(
            "pending_deployments",
            "Review Pending Deployments...",
            _W,
            "push",
            "Approve or reject deployments waiting on you.",
        ),
        _a("approve_fork", "Approve Run from a Fork...", _W, "push", "Let a fork's run start."),
        _a("delete_run", "Delete Run...", _D, "push", "Delete the run and its logs."),
        _COPY_LINK,
        _PROPERTIES,
    ),
    "workflow": (
        _default("workflow_runs", "Runs", "This workflow's runs."),
        _a("run_workflow", "Run Workflow on Branch...", _W, "push", "Start it on a branch."),
        _a(
            "workflow_state",
            "Turn Workflow On or Off...",
            _W,
            "push",
            "Turn it off so nothing starts it, or back on.",
        ),
        _OPEN_WEB,
        _COPY_LINK,
        _PROPERTIES,
    ),
    "release": (
        _default("assets", "Assets", "The release's files and their download counts."),
        _a("edit_release", "Edit Release...", _W, "push", "Change its notes, name and flags."),
        _a("release_notes", "Draft Release Notes...", help="Notes drafted from the changes."),
        _a("upload_asset", "Upload Asset...", _W, "push", "Add a file to the release."),
        _a("react_release", "React...", _O, "sign_in", "Add or remove a reaction."),
        _a(
            "release_evidence",
            "Release Evidence...",
            help="Its commit, the checks that passed, where it deployed, whether it is "
            "immutable, and each file's attestations.",
        ),
        _a(
            "verify_download",
            "Verify Downloaded File...",
            help="Use GitHub CLI to verify a local file against this repository without upload.",
        ),
        _a("delete_release", "Delete Release...", _D, "push", "Delete it, and its tag if you say."),
        _COMPARE_PREVIOUS,
        _COMPARE_DEFAULT,
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "branch": (
        _default("branch_commits", "Commits", "The branch's commits."),
        _COMPARE_DEFAULT,
        _a("compare", "Compare Branches...", help="Commits ahead and behind, and changed files."),
        _a("merge_into", "Merge Into...", _W, "push", "Merge it into another branch on GitHub."),
        _a("download_source", "Download Source...", help="Its files, as a zip or tar.gz."),
        _COMPARE_PREVIOUS,
        _CODESPACES,
        _a("copy_name", "Copy Name", help="Copy the branch name."),
        _PROTECT_BRANCH,
        _REMOVE_PROTECTION,
        _a("delete_branch", "Delete Branch...", _D, "push", "Delete the branch on GitHub."),
        _PROPERTIES,
    ),
    "commit": (
        _default("open", "Open", "The commit's message and changed files."),
        _COMMIT_COMMENTS,
        _a(
            "commit_status",
            "Set Status...",
            _W,
            "push",
            "Report a check you ran yourself: passed, failed or still running.",
        ),
        _COMPARE_PREVIOUS,
        _COMPARE_DEFAULT,
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "tag": (
        _default("open", "Open", "The tagged commit."),
        _a("delete_tag", "Delete Tag...", _D, "push", "Remove the tag; the commit stays."),
        _a("tag_message", "Read Tag Message", help="Who made the tag, when, and its message."),
        _a("download_source", "Download Source...", help="Its files, as a zip or tar.gz."),
        _COMMIT_COMMENTS,
        _COMPARE_PREVIOUS,
        _COMPARE_DEFAULT,
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "invitation": (
        _a(
            "accept_invitation",
            "Accept Invitation...",
            _W,
            "sign_in",
            "Join the repository with the access offered.",
            default=True,
        ),
        _a("decline_invitation", "Decline Invitation...", _W, "sign_in", "Say no to it."),
        _OPEN_WEB,
        _COPY_LINK,
        _PROPERTIES,
    ),
    "notification": (
        _default("open", "Open", "Open what the notification is about."),
        _a("mark_read", "Mark Read", _O, "sign_in", "Mark it read on GitHub."),
        _a("mark_done", "Mark Done", _O, "sign_in", "Clear it from your notifications."),
        _a(
            "snooze",
            "Snooze for One Day",
            _O,
            "",
            "Note on this computer that you put it off until tomorrow; GitHub is not told.",
        ),
        _a("unsubscribe", "Unsubscribe from Thread", _O, "sign_in", "Stop notifications for it."),
        _OPEN_WEB,
        _a("unsnooze", "Unsnooze Locally", _O, "", "Take the snooze off again."),
        _a("why", "Why?", help="Why this happened on its own, and what decides it."),
        _PROPERTIES,
    ),
    "repository": (
        _default("open_repository", "Open", "Select the repository's node in the tree."),
        _a("star", "Star or Unstar", _O, "sign_in", "Star it, or take the star away."),
        _a("watch", "Watch or Unwatch", _O, "sign_in", "Choose how much it notifies you."),
        _a("clone", "Clone...", _O, "", "Copy it to a folder on this computer."),
        _a(
            "repository_dispatch",
            "Send Repository Dispatch...",
            _W,
            "push",
            "Start workflows that listen for repository_dispatch.",
        ),
        _a("pin_repository", "Pin", _O, "", "Keep it under Repositories > Pinned."),
        _a(
            "star_lists",
            "Star Lists...",
            _O,
            "sign_in",
            "Choose which of your star lists it is on.",
        ),
        _FAVORITE,
        _a("sponsor_owner", "Sponsor the Owner...", help="Open the owner's Sponsor tiers."),
        _OPEN_WEB,
        _CODESPACES,
        _a(
            "edit_star_list",
            "Rename or Delete Star List...",
            _W,
            "sign_in",
            "In Star Lists: rename the list this row is on, change who sees it, or delete it.",
        ),
        _PROPERTIES,
    ),
    "person": (
        _default("open_person", "Open", "Select the person's node in the tree."),
        _a("follow", "Follow or Unfollow", _O, "sign_in", "Follow them, or stop."),
        _ACCOUNT_ACTIONS,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "label": (
        _default("label_issues", "Find Issues with Label", "Issues and pull requests with it."),
        _a("edit_label", "Edit Label...", _W, "push", "Change its name, color or description."),
        _a("delete_label", "Delete Label...", _D, "push", "Delete the label everywhere."),
        _PROPERTIES,
    ),
    "gist": (
        _default("edit_gist", "Edit Gist...", "Change the gist's files and description."),
        _a("star_gist", "Star or Unstar", _O, "sign_in", "Star it, or take the star away."),
        _a("gist_comments", "Comments...", help="Read its comments; add, change or delete."),
        _a("gist_history", "History...", help="Every saved version, with how much changed."),
        _a("gist_forks", "Forks...", help="Who forked it, and when."),
        _a("fork_gist", "Fork Gist", _O, "sign_in", "Copy it to your own gists."),
        _COPY_LINK,
        _OPEN_WEB,
        _a("delete_gist", "Delete Gist...", _D, "sign_in", "Delete the gist."),
        _PROPERTIES,
    ),
    "discussion": (
        _default("discussion_thread", "Open Discussion Thread", "Read the whole thread."),
        _READ_DOC,
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "security_alert": (
        _default("open", "Open", "The alert's details and where it was found."),
        _a("dismiss_alert", "Dismiss or Reopen Alert...", _W, "push", "Dismiss with a reason."),
        _a("autofix_alert", "Copilot Autofix...", _W, "push", "Ask for a fix, or commit it."),
        _a("alert_instances", "Show Every Place", _R, "", "Each place it was found."),
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "cache": (
        _default("show_details", "Show Details", "The cache's key, size and last use."),
        _a("delete_cache", "Delete Cache...", _D, "push", "Delete this Actions cache."),
        _PROPERTIES,
    ),
    "saved_search": (
        _default("run_search", "Run", "Run the saved search."),
        _a("pin_search", "Pin as Node", _O, "", "A node of its own under Saved Searches."),
        _a("unpin_search", "Unpin Node", _O, "", "Take its node away; the search stays."),
        _a("remove_search", "Remove Saved Search", _O, "", "Forget it on this device."),
        _PROPERTIES,
    ),
    "result": (
        _default("open", "Open", "Read it in the details pane."),
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "file": (
        _default("open_entry", "Open in Editor", "Open the file in the editor, to read or edit."),
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "folder": (
        _default("open_entry", "Open Folder", "List what the folder holds."),
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "milestone": (
        _default("milestone_issues", "Find Issues in Milestone", "Its issues and pull requests."),
        _a("delete_milestone", "Delete Milestone...", _D, "triage", "Its issues stay, without it."),
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    # Repository > Templates (PRD 21.3). Open reads and shows; Save inside it
    # asks before committing, and is the write the requirement below names.
    "template": (
        _default(
            "open_template",
            "Open Template...",
            "Build or edit it, preview it and save it; a missing file starts from a starter.",
        ),
        _a(
            "convert_template",
            "Convert Form or Template...",
            _W,
            "push",
            "A Markdown template to an issue form, or a form to Markdown (it asks first).",
        ),
        _a(
            "copy_template",
            "Copy to Repositories...",
            _W,
            "push",
            "Copy it to other repositories, after a preview of each.",
        ),
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "project": (
        _a(
            "open_on_github", "Open on GitHub", help="Open the board in your browser.", default=True
        ),
        *PROJECT_ROWS,
        _COPY_LINK,
        _PROPERTIES,
    ),
    "team": (
        _default(
            "team_members",
            "Members and Access...",
            "Open the team's sheet at its members: add people, change a role, remove.",
        ),
        _COPY_LINK,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "organization": (
        _default("open_organization", "Open", "Select the organization's node in the tree."),
        _a("org_roles", "Roles...", _W, "sign_in", "Who holds each role; give or take one."),
        _a("org_rulesets", "Rulesets...", _W, "sign_in", "Read, enforce, review or delete."),
        _ACCOUNT_ACTIONS,
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "favorite": (
        _default("open", "Open", "Read it in the details pane."),
        _COPY_LINK,
        _OPEN_WEB,
        _FAVORITE,
        _PROPERTIES,
    ),
    "admin_action": (
        _default("run_admin", "Open", "Open the settings dialog for this; it asks before saving."),
        _PROPERTIES,
    ),
    # Watches (PRD 22.5): rules kept on this device. Pause and Check Now have no
    # key of their own (rule 9: rare); Ctrl+N adds, Enter edits, Delete removes.
    "watch": (
        _default("edit_watch", "Edit Watch...", "Change what the watch looks at."),
        _a(
            "pause_watch",
            "Pause or Resume Watch",
            _O,
            "local",
            "Stop checking it for now, or start again.",
        ),
        _a(
            "check_watches",
            "Check Watches Now",
            help="Check every active watch now, without waiting for the next round.",
        ),
        _a("remove_watch", "Remove Watch", _O, "local", "Stop watching. Delete does the same."),
        _a("why", "Why?", help="Why this happened on its own, and what decides it."),
        _OPEN_WEB,
        _PROPERTIES,
    ),
    "help_topic": (
        _default("open_topic", "Open", "Read the topic, or open the chapter it names."),
        _a("take_me_there", "Take Me There", help="Go to the place the topic is about."),
        _a(
            "walk_me_through",
            "Walk Me Through It",
            help="Go there and say the steps one at a time, each after you do the one before.",
        ),
        _a("do_it", "Do It", help="Run the one command the topic is about, as its key would."),
        _PROPERTIES,
    ),
    "node": (
        _default("refresh", "Refresh", "Load this view again. F5 does the same."),
        _OPEN_WEB,
        _a("help_view", "Help for This View", help="What this view shows. F1 does the same."),
        _a("why", "Why?", help="Why this happened on its own, and what decides it."),
        _PROPERTIES,
    ),
    # Across Repositories (PRD 22.11, GX16): quill/core/github/across_actions.py.
    **ACROSS_ROWS,
}

_ROWS.update(ACCOUNT_ROWS)
# The quick commands (quill/core/github/quick_tables.py): each goes before Properties.
for _type, _extra in (*QUICK_ROWS.items(), *AUTHORING_ROWS.items(), *COLLAB_ROWS.items()):
    _have = _ROWS.get(_type, (_PROPERTIES,))
    _ROWS[_type] = (*_have[:-1], *_extra, _have[-1])

TREE_ACTIONS = tree_table(ActionTable(_ROWS, properties_command=PROPERTIES_COMMAND))
GITHUB_ACTIONS = ActionTable(
    {**_ROWS, "tree_issue": TREE_ACTIONS.rows_for("tree_issue")},
    properties_command=PROPERTIES_COMMAND,
    grouped=False,
)
"""Every GitHub row type's menu, checked against the shared rules on import."""
