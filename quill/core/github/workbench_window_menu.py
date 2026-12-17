"""The GitHub Workbench window's own menu bar, as a table (GitHub PRD section 4, Part C).

The whole bar: File, Edit, View, Go, Item, Repository, Account, Tools, Window and Help.
:func:`quill.core.workbench.menus.problems` keeps it inside the accelerator and access-key rules (a
test fails on any breach), and :data:`WORKBENCH_KEYS` is the window's ``keymap.APP_KEYMAPS`` entry
(decision 7), so the keyboard reference and the Key Describer are generated from the same rows.

How the keys were chosen (Part C, C1):

- **Ctrl+number goes** to a top-level place, **Ctrl+Shift+number** to a part of the current
  repository, and **Alt+number says** something without moving.
- **F-keys keep their Windows meanings:** F1 help, F5 refresh, F6 pane.
- **Plain letters are always type-ahead** in the tree and the lists, so no row is ever a bare
  letter, and there is no option to make one (decision 11).
- **No key sets a single property:** Alt+Enter opens Properties and the sheet does the rest
  (decisions 10 and 11).
- **Nothing a screen reader or the family owns system-wide**: no Insert or Caps Lock, no
  Ctrl+Alt+arrows, nothing with the Windows key, and no Ctrl+Alt+letter on anything pressed while a
  text box has focus, except the Filter Builder, which a text box never needs (C1.7). The family's
  free-chord gate (``tests/unit/ui/test_global_hotkeys.py``) holds the table against every
  system-wide key, because this entry is part of ``APP_KEYMAPS``.

The Item menu holds the actions that have a key; every other action of the selected row is on its
context menu and in What Can I Do Here? (Shift+F1), which lists all of them from the same action
table, so none is reachable only by right-clicking. Keys the focused control owns (Enter, Delete,
Backspace, Escape) are not menu rows; the window handles them, listed in :data:`CONTROL_KEYS`.
"""

from __future__ import annotations

from quill.core.github.item_actions import PROPERTIES_COMMAND
from quill.core.github.workbench_my_github_menu import GO_MY_GITHUB_ROW, MY_GITHUB_OPTIONS_ROW
from quill.core.github.workbench_view_menu import (
    ACCOUNT_ROWS,
    COLUMNS_ROW,
    FILTER_SUB,
    GO_NODES,
    GO_ROWS,
    GROUP_SUB,
    LOAD_ALL_ROW,
    SHOW_SUB,
    SORT_SUB,
    STATE_SUB,
)
from quill.core.workbench.menus import MenuRow, MenuSpec, command_key_rows, rows

__all__ = [
    "ALIAS_KEYS",
    "CONTROL_KEYS",
    "GO_NODES",
    "PLACEHOLDER_COMMANDS",
    "WINDOW_MENU",
    "WORKBENCH_KEYMAP_ID",
    "WORKBENCH_KEYS",
]

#: The window's section of ``keymap.APP_KEYMAPS``.
WORKBENCH_KEYMAP_ID = "github_workbench"

_P = "github.workbench."


def _row(verb: str, label: str, key: str, help: str) -> MenuRow:  # noqa: A002 - field name
    return MenuRow(f"{_P}{verb}", label, key, help)


_FILE = MenuSpec(
    "&File",
    (
        _row(
            "new_here",
            "&New Here...",
            "Ctrl+N",
            "Something new where you are: an issue in Issues, a saved search in Saved Searches.",
        ),
        _row("new_any", "Ne&w...", "Ctrl+Shift+N", "Choose what to create, wherever you are."),
        None,
        _row(
            "open_address",
            "&Open GitHub Address...",
            "Ctrl+L",
            "Open a repository by owner/name or link; a compare link opens the comparison, "
            "and #42 opens that issue or pull request in this repository.",
        ),
        _row(
            "find_account",
            "Find a &Person or Organization...",
            "Ctrl+Alt+E",
            "Search GitHub for people and organizations as you type, then look at their "
            "repositories, keep them in Tracked Accounts, or follow a person.",
        ),
        _row(
            "go_to_number",
            "&Go to Number...",
            "Ctrl+G",
            "Go to an issue or pull request in this repository by its number.",
        ),
        None,
        _row(
            "open_on_github",
            "Open on Git&Hub",
            "Shift+Enter",
            "Open the selected row, or the node, in your browser.",
        ),
        _row(
            "open_in_editor",
            "Open in &Editor",
            "Ctrl+Enter",
            "Open the selected file in the editor that opened this window.",
        ),
        _row(
            "export_list",
            "E&xport List...",
            "Ctrl+Shift+X",
            "This list as it is shown, its columns, filter and rows, as Excel, CSV or a "
            "Markdown table the editor reads as a table. The same as the WordPress Workbench's.",
        ),
        _row(
            "import_issues",
            "&Import Issues from a Spreadsheet...",
            "Ctrl+Alt+I",
            "Make issues in this repository from a CSV file or an Excel workbook: columns "
            "matched by name, a preview with a line per row, then a sentence per row.",
        ),
        _row(
            "issues_from_lines",
            "New Issues from &Lines...",
            "Ctrl+Alt+L",
            "One issue per line of the editor's selection, which you can change first, "
            "optionally each a sub-issue of an issue you name. Previewed before anything is made.",
        ),
        None,
        _row("close", "&Close Workbench", "Alt+F4", "Close this window. The editor stays."),
    ),
)

_EDIT = MenuSpec(
    "&Edit",
    (
        _row(
            "undo_change",
            "&Undo GitHub Change",
            "Ctrl+Z",
            "Reverse your last change on GitHub, where GitHub allows it. In a text box, "
            "Ctrl+Z undoes your typing instead.",
        ),
        _row(
            "redo_change",
            "&Redo GitHub Change",
            "Ctrl+Y",
            "Make the change you just undid again.",
        ),
        None,
        _row(
            "copy",
            "&Copy",
            "Ctrl+C",
            "Copy the selected rows as text; in a text box, its own selection.",
        ),
        _row("copy_link", "Copy &Link", "Ctrl+Shift+C", "Copy the selected row's address."),
        None,
        _row("filter", "&Filter...", "Ctrl+E", "Move to the filter box. Ctrl+Shift+F too."),
        _row(
            "filter_builder",
            "Filter &Builder...",
            "Ctrl+Alt+F",
            "Build a filter one condition at a time: every attribute, an operator and a "
            "value from the repository, written into the filter box as GitHub's syntax.",
        ),
        None,
        _row(
            "select_all",
            "Select &All",
            "Ctrl+A",
            "Select every row in the list; in a text box, all its text.",
        ),
    ),
)

_VIEW = MenuSpec(
    "&View",
    (
        _row("refresh", "R&efresh", "F5", "Load this view again from GitHub."),
        _row(
            "refresh_uncached",
            "Refresh &Ignoring Cache",
            "Ctrl+F5",
            "Load this view again, asking GitHub for everything afresh.",
        ),
        _row(
            "load_more",
            "Load &More",
            "Alt+PageDown",
            "Load the next page of rows, if GitHub has more.",
        ),
        LOAD_ALL_ROW,
        None,
        SHOW_SUB,
        STATE_SUB,
        SORT_SUB,
        FILTER_SUB,
        GROUP_SUB,
        COLUMNS_ROW,
        MY_GITHUB_OPTIONS_ROW,
        None,
        _row("back", "&Back", "Alt+Left", "The view you were on before. Backspace too."),
        _row("forward", "&Forward", "Alt+Right", "The view you went back from."),
        None,
        _row("next_pane", "&Next Pane", "F6", "Tree, filter, list, details, status bar."),
        _row("previous_pane", "&Previous Pane", "Shift+F6", "The same panes, backwards."),
        None,
        _row("where_am_i", "&Where Am I", "Alt+1", "Say the node and the filter in effect."),
        _row("say_selection", "Say &Selection", "Alt+2", "Say how many rows are selected."),
        _row("say_item", "Say I&tem State", "Alt+3", "Say the selected item's state in one line."),
        _row("say_counts", "Say &Counts", "Alt+4", "Say how many rows this view holds."),
        _row("say_access", "Say Your &Access", "Alt+5", "Say what you can do here."),
        _row("say_rate", "Say Rate &Limit", "Alt+6", "Say how much of the GitHub API is left."),
        _row("say_filter", "Say Filte&r", "Alt+7", "Say the filter in effect, in words."),
        _row("say_loading", "Say L&oading", "Alt+8", "Say what is loading, or when it loaded."),
        _row(
            "say_account",
            "Say Acco&unt",
            "Alt+9",
            "Say the account, and whether you are signed in.",
        ),
    ),
)

#: Ctrl+1 to Ctrl+0 are this window's Go row (PRD). Ctrl+3, Ctrl+4 and Ctrl+8 are the family's AI
#: chords elsewhere (codex.md 10A.9); with no AI menu here the row keeps all ten digits (decided
#: 2026-11-13; tests/unit/ui/test_main_frame_hosted_ai.py names the exemption).
_GO = MenuSpec(
    "&Go",
    (
        GO_MY_GITHUB_ROW,
        _row("go_inbox", "I&nbox", "Ctrl+1", "What needs you, across GitHub. Alt+Home too."),
        _row(
            "go_repository",
            "Current &Repository",
            "Ctrl+2",
            "The repository this window opened on.",
        ),
        _row("go_search", "Search", "Ctrl+3", "Search GitHub."),
        _row("go_people", "Peop&le", "Ctrl+4", "People you follow and who follow you."),
        _row("go_gists", "Gis&ts", "Ctrl+5", "Your gists."),
        _row("go_projects", "Pro&jects", "Ctrl+6", "Projects."),
        _row(
            "go_watches",
            "&Watches",
            "Ctrl+7",
            "Watches: tell me when a run finishes, a review arrives, a release or a comment.",
        ),
        _row("go_saved_searches", "Saved Searches", "Ctrl+8", "Searches you saved."),
        _row("go_start", "Start Her&e", "Ctrl+9", "What this window is and how it works."),
        _row(
            "go_across",
            "Across Repositories",
            "Ctrl+0",
            "One kind of thing from the repositories you chose, in one list.",
        ),
        None,
        _row("go_issues", "Iss&ues", "Ctrl+Shift+1", "This repository's issues."),
        _row("go_pulls", "Pull Re&quests", "Ctrl+Shift+2", "This repository's pull requests."),
        _row("go_discussions", "&Discussions", "Ctrl+Shift+3", "This repository's discussions."),
        _row("go_runs", "&Actions Runs", "Ctrl+Shift+4", "This repository's workflow runs."),
        _row("go_files", "&Files", "Ctrl+Shift+5", "This repository's files."),
        _row("go_releases", "Relea&ses", "Ctrl+Shift+6", "This repository's releases."),
        _row("go_repo_projects", "Repositor&y Projects", "Ctrl+Shift+7", "Its Projects."),
        _row("go_security", "Se&curity", "Ctrl+Shift+8", "Its security alerts."),
        _row("go_settings", "Settin&gs", "Ctrl+Shift+9", "Its settings."),
        _row("go_insights", "Ins&ights", "Ctrl+Shift+0", "Its traffic and community profile."),
        None,
        _row("go_parent", "Parent N&ode", "Alt+Up", "The node above this one in the tree."),
        None,
        *GO_ROWS,
    ),
)

_ITEM = MenuSpec(
    "&Item",
    (
        MenuRow(
            PROPERTIES_COMMAND,
            "&Properties...",
            "Alt+Enter",
            "Everything about the selected row on one sheet.",
        ),
        None,
        _row("comment", "&Comment...", "Ctrl+Shift+M", "Write a comment on the selected item."),
        _row(
            "diff",
            "File &Differences...",
            "Ctrl+Shift+D",
            "The selected pull request's changed files.",
        ),
        _row("merge", "&Merge...", "Ctrl+Shift+Enter", "Merge the selected pull request."),
        _row(
            "assign_copilot",
            "Assign to C&opilot...",
            "Ctrl+Shift+A",
            "Ask Copilot to work on the selected issue.",
        ),
        _row(
            "start_worktree",
            "Start in Local &Worktree...",
            "Ctrl+Shift+T",
            "A branch and a folder on this computer for the selected item.",
        ),
        _row(
            "read_as_document",
            "Read as Doc&ument...",
            "Ctrl+Shift+I",
            "The selected issue, pull request or discussion as one document, a heading per "
            "post: open it in the editor or save it as Markdown or HTML.",
        ),
        None,
        _row(
            "what_failed",
            "What &Failed...",
            "Ctrl+Shift+W",
            "The failing steps of the selected run, and their log lines.",
        ),
        _row(
            "rerun_failed",
            "&Re-run Failed Jobs",
            "Ctrl+Shift+F5",
            "Run only what failed in the selected run again.",
        ),
        None,
        _row("mark_read", "Mark Re&ad", "Ctrl+Q", "Mark the selected notification read."),
        _row(
            "mark_all_read",
            "Mark All Read in &View",
            "Ctrl+Shift+Q",
            "Mark every notification in this view read. Asks first when there are many.",
        ),
        _row(
            "inbox_rules",
            "In&box Rules...",
            "Ctrl+Alt+N",
            "Rules that mark notifications done or read, or move them to the top, as they "
            "arrive. Each is tried on today's notifications before it is saved.",
        ),
        None,
        _row(
            "favorite",
            "Add to or Remove from Favor&ites",
            "Ctrl+D",
            "Keep the selected row under Repositories, Favorites.",
        ),
    ),
)

_REPOSITORY = MenuSpec(
    "&Repository",
    (
        _row(
            "compare",
            "&Compare Branches...",
            "Ctrl+Shift+B",
            "Commits ahead and behind between two branches, and the changed files.",
        ),
        _row(
            "compare_default",
            "Compare With &Default",
            "Ctrl+B",
            "The selected branch, tag, release or commit against the default branch.",
        ),
        _row(
            "compare_previous",
            "Compare With &Previous",
            "Alt+Shift+B",
            "The selected tag or release against the one before it, or a commit against its "
            "parent.",
        ),
        _row(
            "run_workflow",
            "&Run Workflow on Branch...",
            "Ctrl+Shift+R",
            "Start a workflow that can be started by hand, on a branch.",
        ),
        _row(
            "repository_actions",
            "Repository &Actions...",
            "Ctrl+Shift+G",
            "Everything else for this repository: star, watch, fork, clone, Codespaces, "
            "settings and administration, as a list you can run from.",
        ),
        _row(
            "export_sbom",
            "Export Software &Bill of Materials...",
            "Ctrl+Alt+B",
            "Save the repository's dependency graph as an SPDX file: every package it uses.",
        ),
        _row(
            "transfer_repository",
            "&Transfer Repository...",
            "Ctrl+Alt+T",
            "Move the repository to another person or organization; asks for its name first.",
        ),
        _row(
            "clone_wiki",
            "Clone &Wiki...",
            "Ctrl+Alt+W",
            "Copy the repository's wiki pages to a folder, to edit them as Markdown.",
        ),
    ),
)

_ACCOUNT = MenuSpec(
    "&Account",
    (
        _row(
            "manage_accounts",
            "&Manage GitHub Accounts...",
            "Ctrl+Shift+K",
            "Add, switch, sign in again or remove GitHub accounts.",
        ),
        _row(
            "rate_limit",
            "GitHub API &Rate Limit",
            "Ctrl+Shift+L",
            "How much of the GitHub API is left, and when it resets.",
        ),
        *ACCOUNT_ROWS,
    ),
)

_TOOLS = MenuSpec(
    "&Tools",
    (
        _row(
            "options",
            "Workbench &Options...",
            "Ctrl+,",  # the family's settings key; Ctrl+Shift+O until 2026-12-14
            "Where the Workbench opens, how notifications check, lists and privacy.",
        ),
        _row(
            "list_speech",
            "List Speech &Templates...",
            "Ctrl+Alt+Shift+V",
            "How rows are spoken: choose and order the fields, a separator and labels.",
        ),
        _row(
            "dry_run",
            "&Dry Run",
            "Ctrl+Alt+D",
            "Turn Dry Run on or off. While it is on, every write asks and previews as usual, "
            "then stops before sending and says what it would have sent.",
        ),
        _row(
            "plain_batch",
            "Plain-&Language Batch...",
            "Ctrl+Shift+S",
            "Say a change to many issues or pull requests in words, such as close every "
            "issue labelled duplicate older than 90 days; check the exact items it found, "
            "then send them. No AI: the same words always mean the same thing.",
        ),
        _row(
            "api_console",
            "GitHub &API Console...",
            "Ctrl+Shift+J",
            "Send any GitHub REST request or GraphQL query: completion from GitHub's API "
            "description, what it does and needs said first, the answer as a tree.",
        ),
    ),
)

_WINDOW = MenuSpec(
    "&Window",
    (
        _row(
            "switch_to_editor",
            "Switch to &Editor",
            "Ctrl+Shift+E",
            "Bring forward the editor that opened this window.",
        ),
    ),
)

_HELP = MenuSpec(
    "&Help",
    (
        _row("help_view", "&Help for This View", "F1", "What this view and control do."),
        _row(
            "what_can_i_do",
            "&What Can I Do Here?...",
            "Shift+F1",
            "Every action for the selection, its key, and why any is greyed.",
        ),
        *command_key_rows(_P),  # F11 and Ctrl+Alt+Shift+F1, as in every family app
        _row("glossary", "What &Is This?", "Alt+F1", "The GitHub word for this row, explained."),
        _row(
            "guide_chapter",
            "GitHub Workbench &Guide",
            "Ctrl+F1",
            "The guide, opened at the chapter for where you are.",
        ),
        _row(
            "search_help",
            "&Search Help...",
            "Ctrl+Shift+F1",
            "Type a few words to find a help topic, a command or a GitHub word.",
        ),
        _row(
            "tour",
            "Take the T&our",
            "Alt+Shift+T",
            "A spoken tour of the window: each pane, and one thing to do there. F6 moves "
            "on, Escape stops.",
        ),
        _row(
            "ask_how",
            "&Ask How...",
            "Alt+Shift+A",
            "Ask in your own words how to do something here. The answer comes only from this help, "
            "through the AI you chose. A command it names runs only when you choose it.",
        ),
        _row(
            "help_tutorials",
            "&Tutorials",
            "Ctrl+F2",
            "The GitHub lessons, each on the practice repository, with what you have done.",
        ),
        _row(
            "practice",
            "&Practice on GitHub...",
            "Ctrl+Alt+P",
            "Make, open or delete quill-practice, a private repository with issues, a pull "
            "request and a failing run to learn on.",
        ),
        _row(
            "service_status",
            "GitHub Ser&vice Status...",
            "Ctrl+Alt+F1",
            "Whether GitHub says it is working, which parts are not, and any incident. Reads "
            "www.githubstatus.com, only when you ask.",
        ),
        _row(
            "keys",
            "Workbench &Keys",
            "Alt+Shift+F1",
            "Every key in this window, by family.",
        ),
        _row(
            "key_describer",
            "Key &Describer",
            "Ctrl+Alt+K",
            "Press keys to hear what each does here, without doing it. Escape stops.",
        ),
        None,
        _row("repeat_result", "Say &Last Result Again", "F9", "Say the last result again."),
        _row(
            "explain_result",
            "E&xplain That",
            "Shift+F9",
            "What the last result means and what you might do next.",
        ),
    ),
)

WINDOW_MENU: tuple[MenuSpec, ...] = (
    _FILE,
    _EDIT,
    _VIEW,
    _GO,
    _ITEM,
    _REPOSITORY,
    _ACCOUNT,
    _TOOLS,
    _WINDOW,
    _HELP,
)
"""The bar, in order (GitHub PRD section 4)."""

#: Second keys for a menu row's command, handled by the window itself: a menu
#: label can show one key, so the other is here (and in the keyboard reference).
ALIAS_KEYS: dict[str, str] = {
    f"{_P}filter_alias": "Ctrl+Shift+F",
    f"{_P}inbox_home": "Alt+Home",
    f"{_P}refresh_alias": "Ctrl+R",
}

#: Keys the focused control owns, answered only in the tree or the list (C2, C3): Delete removes
#: safely, Ctrl+Break cancels a run after asking. Enter, Backspace and Escape are in the reference.
CONTROL_KEYS: dict[str, str] = {
    f"{_P}remove": "Delete",
    f"{_P}cancel_run": "Ctrl+Cancel",
}

#: Rows that name a place or tool still to come: they explain and do nothing else.
#: Empty since Watches arrived (2026-11-13); kept for the next one.
PLACEHOLDER_COMMANDS: frozenset[str] = frozenset()

WORKBENCH_KEYS: dict[str, str] = {
    **{row.command_id: row.key for _menu, row in rows(WINDOW_MENU) if row.key},
    **ALIAS_KEYS,
    **CONTROL_KEYS,
}
"""Every default key in the Workbench window: its ``APP_KEYMAPS`` entry."""
