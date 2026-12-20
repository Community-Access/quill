"""The Workbench bar's submenus and later rows: View, Go, Filter and Account (GitHub PRD 4, 17, 18).

Split out of :mod:`quill.core.github.workbench_window_menu` (GATE-11), which
puts these into the bar. Every row here follows the accelerator rule through
:func:`quill.core.workbench.menus.problems`: a submenu row has an access
letter (decision 11: no chord per toggle), a top-level row a key.

- **View:** Show (issues, pull requests or both), Open or Closed, Sort By,
  Quick Filters (the Filter menu of section 17.1), Group By (17.4), Columns...
  and Load All (17.3). Sort By and Group By end in By Column..., for every
  list other than Issues.
- **Go:** Next and Previous Unread (Ctrl+Period, Ctrl+Shift+Period), and the
  person's own Pinned, Favorites and saved searches as dynamic submenus.
- **Account:** GitHub Permissions (18.1), Change History (18.5), and the
  roles and access tools of 18.3 and 22.10.

wx-free and strict-typed.
"""

from __future__ import annotations

from quill.core.github.filter_menu import GROUP_FIELDS, TOGGLES
from quill.core.github.workbench_prefs import CHOICES
from quill.core.workbench.menus import MenuRow, MenuSub

__all__ = [
    "ACCOUNT_ROWS",
    "COLUMNS_ROW",
    "FILTER_SUB",
    "GO_NODES",
    "GO_ROWS",
    "GROUP_COLUMN_ROW",
    "GROUP_SUB",
    "LOAD_ALL_ROW",
    "NAVIGATION_ROWS",
    "ROLES_SUB",
    "SHOW_CHOICES",
    "SHOW_SUB",
    "SORT_COLUMN_ROW",
    "SORT_SUB",
    "STATE_SUB",
]

_P = "github.workbench."

#: View > Show: what an Issues list holds.
SHOW_CHOICES: tuple[tuple[str, str], ...] = (
    ("issues", "&Issues"),
    ("prs", "&Pull Requests"),
    ("both", "&Both"),
)
SHOW_SUB = MenuSub(
    "S&how",
    tuple(
        MenuRow(
            f"{_P}show_{key}",
            label,
            help=f"Show {label.replace('&', '').lower()} here.",
            radio="show",
        )
        for key, label in SHOW_CHOICES
    )
    + (
        None,
        MenuRow(
            f"{_P}as_tree",
            "As &Tree",
            help="Browse issues by parent and sub-issue.",
            radio="layout",
        ),
        MenuRow(
            f"{_P}as_list", "As &List", help="Show the original issue columns.", radio="layout"
        ),
        None,
        MenuRow(
            f"{_P}children_open_only",
            "&Open Sub-issues Only",
            help="Hide closed children while keeping true progress counts.",
            check=True,
        ),
    ),
    help="Issues, pull requests or both, in the Issues lists.",
)
STATE_SUB = MenuSub(
    "Open or Close&d",
    tuple(
        MenuRow(f"{_P}state_{key}", label, help=f"Show {key} items.", radio="state")
        for key, label in (("open", "&Open"), ("closed", "&Closed"), ("all", "&All"))
    ),
    help="Open items, closed ones, or both.",
)
_SORT_LABELS = {
    "number_desc": "&Newest First",
    "number_asc": "&Oldest First",
    "title_asc": "&Title, A to Z",
    "title_desc": "Title, &Z to A",
    "updated_desc": "&Recently Updated",
    "updated_asc": "&Least Recently Updated",
    "comments_desc": "&Most Comments",
}
#: Sort By and Group By on every list other than the Issues lists (17.4).
SORT_COLUMN_ROW = MenuRow(
    f"{_P}column_sort",
    "By &Column...",
    help="Order this list by one of its columns, first to last or last to first; "
    "remembered for this list. For lists other than Issues, which GitHub orders.",
)
GROUP_COLUMN_ROW = MenuRow(
    f"{_P}column_group",
    "By &Column...",
    help="Group this list by one of its columns, the groups as tree nodes; remembered "
    "for this list. For lists other than Issues, which group by the rows above.",
)
SORT_SUB = MenuSub(
    "Sort B&y",
    (
        *(
            MenuRow(
                f"{_P}sort_{key}", _SORT_LABELS[key], help="Order the list this way.", radio="sort"
            )
            for key in CHOICES["default_sort"]
        ),
        None,
        SORT_COLUMN_ROW,
    ),
    help="How the list is ordered.",
)
FILTER_SUB = MenuSub(
    "&Quick Filters",
    (
        *(
            MenuRow(
                f"{_P}filter_{item.key}",
                item.label,
                help=(
                    f"Show only items {item.words.replace('{value}', 'someone you name')}. "
                    "Checked when it is on; it combines with the others and with what you "
                    "type in the filter box."
                    + (" Filtered over the loaded rows: Load All to be sure." if item.local else "")
                ),
                check=True,
            )
            for item in TOGGLES
        ),
        None,
        MenuRow(f"{_P}filter_clear", "Cl&ear These Filters", help="Turn every quick filter off."),
    ),
    help="The everyday filters, each a checked row (section 17.1).",
)
_GROUP_LABELS = {
    "label": "&Label",
    "milestone": "&Milestone",
    "assignee": "&Assignee",
    "author": "A&uthor",
    "type": "&Type",
    "state": "&State",
    "repository": "&Repository",
    "review": "Re&view State",
}
GROUP_SUB = MenuSub(
    "&Group By",
    (
        MenuRow(f"{_P}group_none", "&No Grouping", help="A flat list again.", radio="group"),
        *(
            MenuRow(
                f"{_P}group_{key}",
                _GROUP_LABELS[key],
                help=f"Put the list's groups in the tree, one node per {label.lower()}.",
                radio="group",
            )
            for key, label in GROUP_FIELDS
        ),
        None,
        GROUP_COLUMN_ROW,
    ),
    help="Groups as tree nodes, which a screen reader reads better than rows (17.4).",
)
COLUMNS_ROW = MenuRow(
    f"{_P}columns",
    "Columns...",
    "Ctrl+Shift+U",
    "Choose which columns this list shows, and their order.",
)
LOAD_ALL_ROW = MenuRow(
    f"{_P}load_all",
    "Load All",
    "Ctrl+Shift+PageDown",
    "Load every page, so a filter over the loaded rows is sure to see everything.",
)

GO_ROWS: tuple[MenuRow | MenuSub | None, ...] = (
    MenuRow(
        f"{_P}next_unread",
        "Ne&xt Unread",
        "Ctrl+.",
        "Move to the next unread row in this list.",
    ),
    MenuRow(
        f"{_P}previous_unread",
        "Previous Unread",
        "Ctrl+Shift+.",
        "Move to the previous unread row in this list.",
    ),
    None,
    MenuSub("&Pinned", dynamic="pinned", help="Your pinned repositories; Enter goes there."),
    MenuSub("Fa&vorites", dynamic="favorites", help="Your favorite items; Enter opens one."),
    MenuSub(
        "Run a Saved Searc&h",
        dynamic="saved_searches",
        help="Your saved searches; Enter runs one under Search.",
    ),
)

ROLES_SUB = MenuSub(
    "Roles and &Access",
    (
        MenuRow(
            f"{_P}my_access",
            "&My Access Here...",
            help="Your effective role here, and where each part comes from.",
        ),
        MenuRow(
            f"{_P}view_as_role",
            "&View As Role...",
            help="What a role could do here, read-only: nothing you do is sent.",
        ),
        MenuRow(
            f"{_P}compare_roles",
            "&Compare Roles...",
            help="Two roles side by side: what one may do that the other may not.",
        ),
        MenuRow(
            f"{_P}why_cant_they",
            "&Why Can't They?...",
            help="Name a person and an action; hear what stops them and who can fix it.",
        ),
        None,
        MenuRow(
            f"{_P}access_matrix",
            "Access &Review...",
            help="Every person and repository pair in an organization, with role and "
            "source: filterable, exportable as CSV.",
        ),
        MenuRow(
            f"{_P}bulk_access",
            "&Bulk Access Changes...",
            help="One team or person, many repositories: previewed, then a result per change.",
        ),
        MenuRow(
            f"{_P}access_templates",
            "Access &Templates...",
            help="Named sets of access, such as Contributor: write on these repositories "
            "and member of a team. Kept on this computer for this account.",
        ),
        MenuRow(
            f"{_P}apply_access_template",
            "Appl&y Access Template...",
            help="Give one person everything a template holds: previewed, then a result "
            "per change.",
        ),
        None,
        MenuRow(
            f"{_P}compare_accounts",
            "Compare Acc&ounts...",
            help="Two of your signed-in accounts on this repository, side by side: each "
            "one's role and sign-in, as GitHub answered that account.",
        ),
        MenuRow(
            f"{_P}act_as",
            "Act As Anot&her Account...",
            help="One action sent as another signed-in account, such as approving your own "
            "pull request: the account is named before and after, and held to its own level.",
        ),
        None,
        MenuRow(
            f"{_P}account_level",
            "Workbench &Level for This Account...",
            help="Read Only, Organize or Full: what the Workbench may change with this "
            "account, whatever GitHub would allow.",
        ),
        MenuRow(
            f"{_P}least_privilege",
            "Least &Privilege Advice...",
            help="The smallest token scopes, fine-grained permissions and Workbench level "
            "that cover what QUILL saw this account do here, and what it cannot know. "
            "Changes nothing.",
        ),
    ),
    help="Who may do what, and changing it (sections 18.2 to 18.3.2).",
)

ACCOUNT_ROWS: tuple[MenuRow | MenuSub | None, ...] = (
    None,
    MenuRow(
        f"{_P}permissions",
        "GitHub &Permissions...",
        "Ctrl+Shift+P",
        "Every permission the Workbench can use, what it unlocks, whether you have it, and "
        "one step to add the missing ones.",
    ),
    MenuRow(
        f"{_P}change_history",
        "Change &History...",
        "Ctrl+Shift+H",
        "Every change the Workbench made on GitHub: before and after, and Undo where GitHub "
        "allows it.",
    ),
    MenuRow(
        f"{_P}user_status",
        "Set Your &Status...",
        "Ctrl+Alt+S",
        "Your GitHub status: a message, an emoji, busy or not, and when it clears.",
    ),
    ROLES_SUB,
)


GO_NODES: dict[str, tuple[str, str]] = {
    f"{_P}go_start": ("", "start"),
    f"{_P}go_my_github": ("", "my_github"),
    f"{_P}go_inbox": ("", "inbox"),
    f"{_P}go_repository": ("repository", "repository"),
    f"{_P}go_search": ("", "search"),
    f"{_P}go_people": ("", "people"),
    f"{_P}go_gists": ("", "gists"),
    f"{_P}go_projects": ("", "projects"),
    f"{_P}go_watches": ("", "watches"),
    f"{_P}go_saved_searches": ("", "saved_searches"),
    f"{_P}go_across": ("", "across"),
    f"{_P}go_issues": ("repository", "issues"),
    f"{_P}go_pulls": ("repository", "pulls"),
    f"{_P}go_discussions": ("repository", "discussions"),
    f"{_P}go_runs": ("repository", "runs"),
    f"{_P}go_files": ("repository", "files"),
    f"{_P}go_releases": ("repository", "releases"),
    f"{_P}go_repo_projects": ("repository", "repo_projects"),
    f"{_P}go_security": ("repository", "security"),
    f"{_P}go_settings": ("repository", "settings"),
    f"{_P}go_insights": ("repository", "insights"),
    f"{_P}help_tutorials": ("", "help_tutorials"),  # Help > Tutorials (GH-R-105)
}
"""Where each Go row lands: (template, node key); a template node is the current repository's."""

NAVIGATION_ROWS = (
    MenuRow(
        f"{_P}navigation_tools",
        "&Navigation Tools...",
        "Ctrl+Alt+Shift+N",
        "Find actions, recent locations, saved views, local checkouts and handoffs.",
    ),
    MenuRow(f"{_P}filter", "&Filter...", "Ctrl+E", "Move to the filter box. Ctrl+Shift+F too."),
    MenuRow(
        f"{_P}filter_builder",
        "Filter &Builder...",
        "Ctrl+Alt+F",
        "Build a filter one condition at a time: every attribute, an operator and a "
        "value from the repository, written into the filter box as GitHub's syntax.",
    ),
)
