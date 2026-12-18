"""The GitHub provider for the Workbench window, and the one way to open it.

Phases 1 and 2 (GitHub PRD section 11): the window's tree is the whole of
:data:`quill.core.github.workbench_tree.GITHUB_TREE`. GitHub Items' seven views
load in it through the provider calls GitHub Items makes, and Explore GitHub's
views through Explore's own client (:mod:`quill.ui.github_workbench_explore`),
so there is no new network call. Enter on a repository or person row selects
its node; a node with no loader says what it will hold, so nothing vanishes.

Reached through :func:`quill.ui.github_workbench_commands.open_in_workbench_window`
(behind :mod:`quill.core.github.workbench_flag`), which both editors call.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from quill.core.github.explore_models import ExploreRow
from quill.core.github.item_actions import GITHUB_ACTIONS
from quill.core.github.items_provider import (
    GitHubBranch,
    GitHubCommit,
    GitHubItem,
    GitHubRelease,
    GitHubReleaseAsset,
    GitHubTag,
    GitHubWorkflow,
    GitHubWorkflowRun,
)
from quill.core.github.items_provider_constants import DEFAULT_PAGE_LIMIT
from quill.core.github.list_probe import probe_token, rows_or_fetch, view_rows
from quill.core.github.workbench_sheets import sheet_for, sheet_title, values_for
from quill.core.github.workbench_tree import GITHUB_TREE, START_NODE, node_for_items_view
from quill.core.github.workbench_window_menu import (
    GO_NODES,
    WINDOW_MENU,
    WORKBENCH_KEYMAP_ID,
)
from quill.core.workbench.filters import Query, render
from quill.core.workbench.properties import SheetSpec
from quill.core.workbench.tree import Need, NodeSpec, Scope
from quill.ui.github_items_view import (
    model_detail,
    model_url,
    parse_repo_reference,
    sort_items,
    workbench_columns,
)
from quill.ui.github_workbench_across import ACROSS_PREFIX, GitHubWorkbenchAcrossMixin
from quill.ui.github_workbench_actions import GitHubWorkbenchActionsMixin
from quill.ui.github_workbench_explore import (
    EXPLORE_PAGE,
    EXPLORE_PREFIX,
    explore_row_type,
    explore_unavailable,
    load_explore,
)
from quill.ui.github_workbench_help import HELP_PREFIX, GitHubWorkbenchHelpMixin
from quill.ui.github_workbench_import import GitHubWorkbenchImportMixin
from quill.ui.github_workbench_loaders import LOCAL_PREFIXES, load_local, place_key, saved_items_for
from quill.ui.github_workbench_place import GitHubWorkbenchPlaceMixin
from quill.ui.github_workbench_properties import PAGE_FOR_VERB, GitHubWorkbenchPropertiesMixin
from quill.ui.github_workbench_tools import GitHubWorkbenchToolsMixin
from quill.ui.github_workbench_view import GitHubWorkbenchViewMixin
from quill.ui.github_workbench_watches import WATCH_PREFIX
from quill.ui.workbench_frame import NodeRef, WorkbenchFrame
from quill.ui.workbench_status_bar import StatusCell

__all__ = ["START_HERE", "GitHubWorkbenchProvider", "open_github_workbench"]

START_HERE = (
    "Start Here. The GitHub Workbench is one window for GitHub, in three panes: the "
    "tree, where you are now, says where you are; the list says what is there; the "
    "details say what the selected one is.\n\n"
    "Five keys to learn first:\n"
    "F6 moves between the panes, and then to the status bar.\n"
    "Enter does the obvious thing with what is selected.\n"
    "Shift+F1 lists everything you can do with it, with each key.\n"
    "Alt+Enter shows everything about it.\n"
    "Backspace goes back to where you were.\n\n"
    "Ctrl+1 goes to Inbox, what needs you. Ctrl+2 goes to the repository you are working "
    "in. F1 says what any place or control is; Ctrl+F1 opens the GitHub Workbench Guide "
    "at the chapter for where you are; Help and Learning, at the bottom of the tree, has "
    "tasks in plain words, the GitHub words and every key."
)

_ROW_TYPES: tuple[tuple[type, str], ...] = (
    (GitHubBranch, "branch"),
    (GitHubCommit, "commit"),
    (GitHubTag, "tag"),
    (GitHubRelease, "release"),
    (GitHubReleaseAsset, "release_asset"),
    (GitHubWorkflow, "workflow"),
    (GitHubWorkflowRun, "run"),
)

_NEEDS_WORDS = {
    Need.SIGN_IN: "a signed-in GitHub account",
    Need.PUSH: "push access to the repository",
    Need.ADMIN: "admin access to the repository",
    Need.OPT_IN: "your opt-in, because it loads extra data",
    Need.FORK: "a repository that is a fork",
}


class GitHubWorkbenchProvider(
    GitHubWorkbenchImportMixin,
    GitHubWorkbenchToolsMixin,
    GitHubWorkbenchViewMixin,
    GitHubWorkbenchPropertiesMixin,
    GitHubWorkbenchPlaceMixin,
    GitHubWorkbenchActionsMixin,
    GitHubWorkbenchHelpMixin,
    GitHubWorkbenchAcrossMixin,
):
    """GitHub, for :class:`~quill.ui.workbench_frame.WorkbenchFrame`."""

    name = "GitHub Workbench"
    tree = GITHUB_TREE
    actions = GITHUB_ACTIONS
    menu = WINDOW_MENU
    go_nodes = GO_NODES
    keymap_id = WORKBENCH_KEYMAP_ID

    def __init__(
        self,
        items: Any,
        repository: str = "",
        *,
        announce: Callable[[str], None],
        editor_command: Callable[[str], bool] | None = None,
        editor_command_available: Callable[[str], bool] | None = None,
        open_file_url: Callable[[str], None] | None = None,
        guide_product: str = "quill",
        gist_source: Callable[[], tuple[str, str]] | None = None,
        ai_summarizer: Callable[[], Callable[[str], str] | None] | None = None,
        start_worktree: Callable[[object, str, int, str, bool], None] | None = None,
        open_document: Callable[[Path], None] | None = None,
        resolve_conflicts: Callable[[object, str, int, str, str], None] | None = None,
        ai_ask: Callable[[str, Callable[[str], None]], bool] | None = None,
    ) -> None:
        self.items, self.ai_ask = items, ai_ask
        self._open_document = open_document
        self.ai_summarizer = ai_summarizer
        self.start_worktree = start_worktree
        self.resolve_conflicts = resolve_conflicts
        self._guide_product = guide_product
        self._gist_source = gist_source
        self._repositories: list[str] = [repository] if repository else []
        self._people: list[str] = []
        self._organizations: list[str] = []
        self._announce = announce
        self._editor_command = editor_command
        self._editor_command_available = editor_command_available
        self._open_file_url = open_file_url
        self._folders: dict[str, str] = {}
        self.frame: WorkbenchFrame | None = None
        self._explore: Any = None

    # -- the tree -----------------------------------------------------------------

    def window_title(self, instance: str) -> str:
        return f"{self.name} - {instance}" if instance else self.name

    def instances(self, template: str) -> Sequence[str]:
        if template == "pinned_search":
            return tuple(saved_items_for(self.items).pinned_searches or [])
        found = {
            "repository": self._repositories,
            "person": self._people,
            "organization": self._organizations,
        }.get(template, [])
        return tuple(found)

    def add_instance(self, template: str, address: str) -> NodeRef | None:
        """Put a repository (owner/name or a link) or a person (a login) in the tree."""
        if template in ("person", "organization"):
            name = address.strip().lstrip("@")
            store = self._people if template == "person" else self._organizations
        else:
            name = parse_repo_reference(address) or ""
            store = self._repositories
        if template not in ("repository", "person", "organization") or not name:
            return None
        if name in store:
            store.remove(name)
        store.insert(0, name)
        return NodeRef(template, template, name)

    def node_help(self, ref: NodeRef, node: NodeSpec) -> str:
        if ref == NodeRef("", START_NODE):
            signed_in = "You are signed in." if self.signed_in else "You are not signed in."
            return f"{START_HERE}\n\n{signed_in}"
        what = node.label if not ref.instance else f"{node.label}, {ref.instance}"
        needs = ", ".join(_NEEDS_WORDS[need] for need in sorted(node.needs))
        authored = self.catalogue_node_help(ref.template, node.key)
        lines = [authored or what + "."]
        if ref.instance and authored:
            lines.insert(0, f"{ref.instance}.")
        if needs:
            lines.append(f"Needs {needs}.")
        if node.key in _PLACEHOLDERS:
            lines.append(_PLACEHOLDERS[node.key])
        elif not node.loader:
            lines.append("Open it with Right Arrow to see what it holds.")
        return " ".join(lines)

    def unavailable(self, ref: NodeRef, node: NodeSpec) -> str:
        if not node.loader:
            return ""
        if node.loader.startswith(HELP_PREFIX):
            return ""
        if node.loader.startswith(ACROSS_PREFIX):
            if not self.signed_in:
                return "Sign in to GitHub to see this: Account, Manage GitHub Accounts."
            return self.across_unavailable(node.loader)
        if node.loader.startswith("items:"):
            if not ref.instance:
                return "Open a repository first: Ctrl+L, or File > Open GitHub Address."
            return ""
        if node.loader.startswith(EXPLORE_PREFIX):
            query = self.frame.query if self.frame is not None else Query()
            return explore_unavailable(
                node, instance=ref.instance, signed_in=self.signed_in, query=query
            )
        if Need.SIGN_IN in node.needs and not self.signed_in:
            return "Sign in to GitHub to see this: Account, Manage GitHub Accounts (Ctrl+Shift+K)."
        if node.scope is Scope.REPOSITORY and not ref.instance:
            return "Open a repository first: Ctrl+L, or File > Open GitHub Address."
        if node.loader == "projects:mine":
            return (
                "Your own Projects are not listed here yet. Each repository's Projects are "
                "under it: Ctrl+Shift+7 on a repository."
            )
        return ""

    @property
    def signed_in(self) -> bool:
        return bool(getattr(self.items, "is_authenticated", False))

    # -- rows ---------------------------------------------------------------------

    def load_rows(
        self,
        ref: NodeRef,
        node: NodeSpec,
        query: Query,
        *,
        limit_override: int | None = None,
    ) -> list[object]:
        """Fetch a node's rows off the UI thread, with Items' and Explore's own calls."""
        self.local_note = ""
        if node.loader.startswith(EXPLORE_PREFIX):
            if self._explore is None:
                from quill.core.github.explore import GitHubExploreClient

                self._explore = GitHubExploreClient(self.items)
            notes: list[str] = []
            limit, where = (
                self.page_limit(ref, EXPLORE_PAGE, limit_override=limit_override),
                ref.instance,
            )
            found = load_explore(
                self._explore, node, instance=where, query=query, limit=limit, notes=notes
            )
            rows = list(found)
            if node.loader == "explore:notifications":
                notes.insert(0, str(getattr(self._explore, "inbox_rules_note", "") or ""))
            self.local_note = " ".join(note for note in notes if note)
            return rows
        if node.loader.startswith(HELP_PREFIX):
            return list(self.load_help(node))
        if node.loader.startswith(ACROSS_PREFIX):
            return self.load_across(node.loader, query)
        if node.loader.startswith(WATCH_PREFIX):
            return self.load_watches()
        if node.loader.startswith("teams:"):
            return list(self.load_teams(node.loader, ref.instance))
        if node.loader.startswith(LOCAL_PREFIXES):
            folder = self._folders.get(place_key(node.key, ref.instance), "")
            return load_local(self.items, node, instance=ref.instance, folder=folder, host=self)
        view, repo, items = node.loader.removeprefix("items:"), ref.instance, self.items
        limit = self.page_limit(ref, DEFAULT_PAGE_LIMIT, limit_override=limit_override)
        preset = dict(node.preset)
        if view == "issues":
            return self._load_issues(repo, preset, query, limit)
        fetch = {
            "branches": lambda: items.fetch_branches(repo, limit=limit),
            "commits": lambda: items.fetch_commits(repo, branch=None, limit=limit),
            "tags": lambda: items.fetch_tags(repo, limit=limit),
            "releases": lambda: items.fetch_releases(repo, limit=limit),
            "workflows": lambda: items.fetch_workflows(repo, limit=limit),
            "runs": lambda: items.fetch_workflow_runs(repo, limit=limit),
        }.get(view)
        return view_rows(items, repo, view, limit, fetch) if fetch is not None else []

    def _load_issues(
        self, repo: str, preset: dict[str, str], query: Query, limit: int
    ) -> list[object]:
        """Issues and pull requests, by View > Show, Open or Closed and Sort By."""
        items = self.items
        show = self.view_choice("show") or preset.get("show", "both")
        state = self.state_in_force()
        text = render(Query(query.conditions))
        server, local = self.split_query(text)
        if server:
            kind = {"issues": " is:issue", "prs": " is:pr"}.get(show, "")
            chosen = self.view_choice("state")
            explicit = "is:open" in server or "is:closed" in server
            states = "" if not chosen or chosen == "all" or explicit else f" is:{chosen}"
            found: list[GitHubItem] = list(
                items.search_items(repo, server + kind + states, limit=limit)
            )
        else:
            found = []
            token = probe_token(items)
            window = {"state": state, "per_page": str(limit)}
            for kind, fetch in (("issues", items.fetch_issues), ("pulls", items.fetch_pulls)):
                if show in ("both", "issues" if kind == "issues" else "prs"):
                    found += rows_or_fetch(
                        token,
                        f"/repos/{repo}/{kind}",
                        window,
                        lambda f=fetch: f(repo, state=state, limit=limit),  # type: ignore[misc]
                    )[0]
        rows = [r for r in found if isinstance(r, GitHubItem)]
        rows = self.enrich_issue_rows(repo, rows, local)  # merge states, issue fields
        kept = self.filter_locally(list(rows), text, complete=len(rows) < limit)
        order = self.view_choice("sort") or "number_desc"
        return list(sort_items([r for r in kept if isinstance(r, GitHubItem)], order))

    def all_columns(self, node: NodeSpec) -> tuple[str, ...]:
        one_column = (EXPLORE_PREFIX, HELP_PREFIX, ACROSS_PREFIX, WATCH_PREFIX, *LOCAL_PREFIXES)
        if node.loader.startswith(one_column):
            return ("result",)
        return workbench_columns(node.loader.removeprefix("items:"))

    def columns(self, node: NodeSpec) -> tuple[str, ...]:
        return self.shaped_columns(self.visible_columns(node.loader, self.all_columns(node)))

    def remote_words(self, node: NodeSpec) -> bool:
        """A search node sends the whole filter to GitHub; every other list filters here."""
        return node.scope is Scope.QUERY

    def cells(self, row: object, columns: tuple[str, ...]) -> list[str]:
        return self.shaped_cells(row, columns)  # short rows for braille, or the columns

    def detail(self, row: object) -> str:
        from quill.core.github.emoji_names import name_shortcodes
        from quill.ui.github_workbench_item_comments import detail_with_comments

        if isinstance(row, ExploreRow):
            return name_shortcodes(row.detail)
        if isinstance(row, GitHubItem):  # its comments too, read once (W6)
            return name_shortcodes(detail_with_comments(self, row))
        return model_detail(row)

    def row_type(self, node: NodeSpec, row: object) -> str:
        if isinstance(row, ExploreRow):
            return explore_row_type(row)
        if isinstance(row, GitHubItem):
            return "pull_request" if row.is_pr else "issue"
        return next((kind for cls, kind in _ROW_TYPES if isinstance(row, cls)), "node")

    def url(self, ref: NodeRef, row: object | None) -> str:
        if row is not None:
            return model_url(row)
        return f"https://github.com/{ref.instance}" if ref.instance else "https://github.com"

    def properties(self, ref: NodeRef, row: object) -> tuple[SheetSpec, dict[str, Any], str] | None:
        if not isinstance(row, GitHubItem):
            return None
        return sheet_for(row), dict(values_for(row)), sheet_title(row, ref.instance)

    # -- commands -----------------------------------------------------------------

    def supports(self, command_id: str) -> bool:
        if command_id in _SUPPORTED or self.supports_view(command_id):
            return True
        if self.supports_tool(command_id):
            return True
        verb = command_id.removeprefix("github.workbench.")
        if verb in PAGE_FOR_VERB and self.frame is not None:
            # Labels..., Edit Title... and their kin open the row's sheet at a page.
            current = self.frame.current
            row = self.frame.selected_row()
            if self.sheet_has_page(verb, row, current.instance if current is not None else ""):
                return True
        return GitHubWorkbenchActionsMixin.supports(self, command_id)

    def run(self, command_id: str, ref: NodeRef, row: object) -> bool:
        frame = self.frame
        if frame is None:
            return False
        if self.refused(command_id) or self.run_view(command_id) or self.run_tool(command_id):
            return True  # refused: the account's level, checked once for every command
        if command_id == "github.workbench.open":
            frame.details.SetFocus()
            return True
        drill = _DRILLS.get(command_id)
        if drill is not None and isinstance(row, ExploreRow):
            # Enter on a repository or a person selects its node (PRD 3.3 drill-downs).
            target = self.add_instance(drill, row.repo if drill == "repository" else row.key)
            if target is None:
                return False
            frame.rebuild_tree()
            frame.select(target)
            frame.tree.SetFocus()
            return True
        verb = command_id.removeprefix("github.workbench.")
        if verb in PAGE_FOR_VERB and row is not None and self.open_sheet_at(verb, ref, row):
            return True
        if command_id == "github.workbench.review" and isinstance(row, GitHubItem) and row.is_pr:
            from quill.ui.github_pr_review_dialog import GitHubPullReviewDialog

            GitHubPullReviewDialog(
                frame.frame, self.items, ref.instance, row.number, announce_cb=self._say
            ).show()
            return True
        return self.run_action(command_id, ref, row)

    # -- the status bar -----------------------------------------------------------

    def status_cells(self, frame: WorkbenchFrame) -> Sequence[StatusCell]:
        from quill.ui.github_workbench_status import github_status_cells

        self.frame = frame
        return github_status_cells(self, frame)

    def after_open(self, then: str) -> None:
        """What a door asked for once the window is open.

        ``sheet:<page>``: the repository's Properties at a page; ``filter:<text>``
        narrows the list (``#42``); ``properties:<json>`` opens a reference's sheet
        (GH-R-036); ``search:<query>`` opens Search > Issues and Pull Requests;
        ``issue:<json [title, body]>`` starts a new issue (PRD 22.3); else an editor command.
        """
        repository = self.current_repository_name()
        if self.frame is None:
            return
        if then.startswith("filter:"):
            # The place is already open; narrow its list (#42 from the editor).
            self.frame.filter.ChangeValue(then.partition(":")[2])
            self.frame.apply_filter()
            self.frame.list.SetFocus()
        elif then.startswith("properties:"):
            from quill.ui.github_workbench_reference_sheet import open_reference_sheet

            open_reference_sheet(self, then.partition(":")[2])
        elif then.startswith("search:"):
            self._go_filtered("", "search_issues", "", then.partition(":")[2])
        elif then.startswith("issue:"):
            if not repository:
                self._say("Open a repository first. Ctrl+L opens one by name or link.")
                return
            from quill.core.github.issue_templates import GitHubIssueTemplate

            title, body = json.loads(then.partition(":")[2])
            draft = GitHubIssueTemplate(
                "Selection in the editor", "", title=str(title), body=str(body)
            )
            self._create_issue_from_template(repository, draft)
        elif then.startswith("sheet:"):
            if not repository:
                self._say("Open a repository first. Ctrl+L opens one by name or link.")
                return
            self.open_properties(
                NodeRef("repository", "repository", repository), [], then.partition(":")[2]
            )
        elif then:
            self._run_editor(then)

    def current_repository_name(self) -> str:
        current = self.frame.current if self.frame is not None else None
        if current is not None and current.template == "repository":
            return current.instance
        return next(iter(self._repositories), "")

    def close(self) -> None:
        self.stop_watch_timer()
        self.save_tip_moments()  # tips offered and the tour, kept only when the window closes
        try:
            self.items.close()
        except Exception:  # noqa: BLE001 - closing is best-effort cleanup
            pass


#: Nodes that name a place still to come, and what they hold (none since 2026-11-13).
_PLACEHOLDERS: dict[str, str] = {}

_DRILLS = {
    "github.workbench.open_repository": "repository",
    "github.workbench.open_person": "person",
}
_SUPPORTED = frozenset({"github.workbench.open", "github.workbench.review", *_DRILLS})

_OPEN: dict[str, WorkbenchFrame] = {}


def start_ref(
    repository: str, view: str = "", node: str = "", *, signed_in: bool
) -> NodeRef | None:
    """Where the window opens: the node or Items view asked for, else the person's choice.

    ``None`` means "where you were last time" (the frame restores it, or Start
    Here when there is nothing to restore). With no account yet the window opens
    on Start Here whatever the choice (decision 2).
    """
    if node:
        if node in {spec.key for spec in GITHUB_TREE}:
            return NodeRef("", node)
        if repository:
            return NodeRef("repository", node, repository)
    if view:
        return NodeRef("repository", node_for_items_view(view), repository) if repository else None
    if not signed_in:
        return NodeRef("", START_NODE)
    from quill.core.github.workbench_prefs import load_prefs

    choice = load_prefs().open_on
    if choice == "start":
        return NodeRef("", START_NODE)
    if choice in ("my_github", "inbox"):
        return NodeRef("", choice)
    return None


def open_github_workbench(
    editor: Any,
    items: Any,
    *,
    repository: str = "",
    view: str = "",
    node: str = "",
    then: str = "",
    announce: Callable[[str], None] | None = None,
    editor_command: Callable[[str], bool] | None = None,
    editor_command_available: Callable[[str], bool] | None = None,
    open_file_url: Callable[[str], None] | None = None,
    gist_source: Callable[[], tuple[str, str]] | None = None,
    guide_product: str = "quill",
    ai_summarizer: Callable[[], Callable[[str], str] | None] | None = None,
    start_worktree: Callable[[object, str, int, str, bool], None] | None = None,
    open_document: Callable[[Path], None] | None = None,
    resolve_conflicts: Callable[[object, str, int, str, str], None] | None = None,
    ai_ask: Callable[[str, Callable[[str], None]], bool] | None = None,
) -> WorkbenchFrame:
    """Open the one GitHub Workbench (or bring it forward), at *node* or *view*.

    *node* is a tree key (``"inbox"``, or ``"runs"`` for the current
    repository's runs); *view* is a GitHub Items view, for the old doors. The
    window owns *items* from here on and closes it with itself. A second open
    while one is showing closes the new *items* and reuses the window.
    *editor_command* runs one of the editor's own commands by id (the
    repository and account commands both editors have); *open_file_url*
    opens a GitHub file in the editor; *gist_source* gives New Gist the
    editor's selection or document; *guide_product* picks which editor's
    guide F1 opens ("quill" or "quilllite"). *ai_summarizer* gives Summarize
    Discussion and the diff window the editor's AI connection, and
    *start_worktree* starts work on an issue in a local worktree; without them
    those rows are greyed and say why; *ai_ask* sends Ask How's one request through the
    editor's Choose Your AI (GH-R-118). *open_document* opens a local file in
    the editor (Read as Document's Open in Editor); without it, the thread can
    only be saved.
    """
    say = announce or (lambda _text: None)
    existing = _OPEN.get("github")
    signed_in = bool(getattr(items, "is_authenticated", False))
    if existing is not None:
        try:
            items.close()
        except Exception:  # noqa: BLE001
            pass
        provider = existing.provider
        if repository and isinstance(provider, GitHubWorkbenchProvider):
            provider.add_instance("repository", repository)
            existing.rebuild_tree()
        existing.show(start_ref(repository, view, node, signed_in=signed_in))
        if then and isinstance(provider, GitHubWorkbenchProvider):
            provider.after_open(then)
        return existing
    provider = GitHubWorkbenchProvider(
        items,
        repository,
        announce=say,
        editor_command=editor_command,
        editor_command_available=editor_command_available,
        open_file_url=open_file_url,
        guide_product=guide_product,
        gist_source=gist_source,
        ai_summarizer=ai_summarizer,
        start_worktree=start_worktree,
        open_document=open_document,
        resolve_conflicts=resolve_conflicts,
        ai_ask=ai_ask,
    )
    provider.adopt_remembered_instances()
    frame = WorkbenchFrame(
        provider, editor=editor, announce=say, on_closed=lambda: _OPEN.pop("github", None)
    )
    _OPEN["github"] = frame
    frame.show(start_ref(repository, view, node, signed_in=signed_in))
    provider.start_watch_timer()
    if then:
        provider.after_open(then)
    return frame
