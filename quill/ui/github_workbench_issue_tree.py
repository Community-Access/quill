"""Load one level at a time in the native row pane, never in the Navigator."""

from __future__ import annotations

from collections import deque
from urllib.parse import urlsplit

from quill.core.github.issue_tree import IssueNode, IssueTree
from quill.core.github.issue_tree_cache import PlanCache
from quill.core.github.issue_tree_queries import children, enrich
from quill.core.github.items_provider import GitHubItem, GitHubItemsProvider
from quill.core.github.list_probe import probe_token
from quill.core.github.navigation_state import account_key_for_token

VIEW_COMMANDS = {"as_tree", "as_list", "children_open_only"}


def list_of_issues(frame):
    return bool(
        frame
        and frame.current
        and frame.rows
        and all(isinstance(row, GitHubItem) for row in frame.rows)
    )


def repository(row, default):
    url = urlsplit(row.url)
    if url.hostname == "github.com":
        parts = url.path.strip("/").split("/")
        if len(parts) >= 4 and parts[2] in {"issues", "pull"}:
            return "/".join(parts[:2])
    return default


def displayed(provider):
    state = getattr(provider, "issue_browser", None)
    return state if state and state.current() else None


def choose(provider, verb):
    frame = provider.frame
    if not list_of_issues(frame):
        return
    state = displayed(provider)
    if verb == "children_open_only" and state and state.model:
        state.model.open_only = not state.model.open_only
        state.paint()
        return
    choices = provider.__dict__.setdefault("_issue_choices", {})
    key = (account_key_for_token(probe_token(provider.items)), frame.current)
    choices[key] = verb == "as_tree"
    if state:
        state.remember("list" if verb == "as_list" else "tree")
        provider.issue_browser = None
    if verb == "as_list":
        frame.use_tree_rows(False)
        frame._fill_list()
        frame._say("Showing issues as a list.")
    else:
        start(provider, frame, explicit=True)


def start(provider, frame, explicit=False):
    previous = getattr(provider, "issue_browser", None)
    if previous:
        previous.remember()
        provider.issue_browser = None
    if not list_of_issues(frame) or provider.view_choice("group") not in ("none", ""):
        return
    token = probe_token(provider.items)
    key = (account_key_for_token(token), frame.current)
    choice = provider.__dict__.get("_issue_choices", {}).get(key)
    if choice is False:
        return
    if not isinstance(provider.items, GitHubItemsProvider) and not getattr(
        provider, "plan_reader", None
    ):
        return
    from quill.ui.github_workbench_hierarchy_commands import selected_context
    from quill.ui.github_workbench_marks import tree_key
    from quill.ui.github_workbench_outline import cancel

    frame.plan_key = lambda event, focus: tree_key(provider.issue_browser, event, focus)
    frame.issue_context = lambda: selected_context(frame)
    frame.stop_expansion = lambda: cancel(provider.issue_browser)
    state = Browser(provider, frame, token)
    provider.issue_browser = state
    state.load(explicit or choice is True)


class Browser:
    def __init__(self, provider, frame, token):
        self.provider = provider
        self.frame = frame
        self.token = token
        self.generation = frame._generation
        self.ref = frame.current
        self.rows = list(frame.rows)
        self.repo = self.ref.instance or repository(self.rows[0], "")
        self.place = (account_key_for_token(token), self.ref)
        from quill.core.github.issue_tree_marks import Marks

        self.marks = Marks()
        self.model = None
        self.cache = None
        self.painting = False
        self.queue = deque()
        self.running = 0
        self.warned = False
        self.mode = ""
        self.focus = ()
        self.storage_key = f"{getattr(self.ref, 'template', '')}:{self.ref.key}"

    def current(self):
        return (
            self.provider.issue_browser is self
            and self.generation == self.frame._generation
            and self.frame.current == self.ref
            and probe_token(self.provider.items) == self.token
        )

    def remember(self, mode=""):
        if not self.model:
            return
        places = self.provider.__dict__.setdefault("_plan_places", {})
        focus = (self.focus_path() if self.current() else ()) or self.focus
        expanded = set(self.model.expanded)
        places[self.place] = (focus, expanded)
        if mode:
            self.mode = mode
        selected = self.mode
        cache = self.cache
        self.frame._run_background(
            "Remember issue view",
            lambda: cache.set_place(self.storage_key, selected, focus, expanded),
            lambda _: None,
            self.cache_failed,
        )

    def focus_path(self):
        row = self.frame.selected_row()
        return row.path if isinstance(row, IssueNode) else ()

    def load(self, explicit):
        def work():
            cache = PlanCache("github.com", self.place[0], self.repo)
            mode, _, _ = cache.place(self.storage_key)
            if not explicit and (mode == "list" or (not self.token and mode != "tree")):
                return cache, []
            batches = {}
            for row in self.rows:
                batches.setdefault(repository(row, self.repo), []).append(row)
            read = getattr(self.provider, "plan_reader", enrich)
            by_url = {
                item.url: item
                for repo, rows in batches.items()
                for item in read(self.token, repo, rows)
            }
            return cache, [by_url[row.url] for row in self.rows]

        def failed(error):
            if self.current():
                self.provider.issue_browser = None
                self.frame._say(
                    "Could not read the issue hierarchy, so check the connection and try again."
                )

        def ready(value):
            if not self.current():
                return
            self.cache, rows = value
            if not rows:
                self.provider.issue_browser = None
                return
            mode, prior_focus, prior_expanded = self.cache.place(self.storage_key)
            self.mode = "tree" if explicit else mode
            automatic = mode == "tree" or (
                self.provider.issue_list_shown() and any(row.total for row in rows)
            )
            if not explicit and not automatic:
                return
            frame = self.frame
            matches = bool(
                frame.filter.GetValue().strip()
                or not self.provider.issue_list_shown()
                or self.provider.view_choice("sort") not in ("", "number_desc")
            )
            self.model = IssueTree(rows, matches=matches)
            self.model.pages.update(self.cache.pages)
            if not self.model.roots:
                self.model = IssueTree(rows, matches=True)
            focus, expanded = self.provider.__dict__.get("_plan_places", {}).get(
                self.place, (prior_focus, prior_expanded)
            )
            self.model.expanded.update(expanded)
            frame.use_tree_rows(True)
            self.paint(focus)
            control = frame.list
            wx = frame._wx
            if not getattr(control, "_plan_handlers", False):
                control._plan_handlers = True

                def change(event, opening):
                    state = displayed(self.provider)
                    if state and not state.painting and state.model:
                        index = control.GetItemData(event.GetItem())
                        if isinstance(index, int) and 0 <= index < len(frame.rows):
                            row = frame.rows[index]
                            if isinstance(row, IssueNode):
                                if opening:
                                    state.expand(row)
                                else:
                                    state.collapse(row)
                    event.Skip()

                control.Bind(wx.EVT_TREE_ITEM_EXPANDING, lambda event: change(event, True))
                control.Bind(wx.EVT_TREE_ITEM_COLLAPSED, lambda event: change(event, False))
            if explicit:
                self.remember("tree")
                frame._say(
                    f"Issues as a tree, {len(self.model.roots)} top-level of {len(rows)} loaded."
                    if self.token
                    else "Showing a tree. Sign in for progress counts."
                )
            for row in list(frame.rows):
                if row.path in expanded and row.has_children:
                    self.expand(row)

        self.frame._run_background("Issue parents", work, ready, failed)

    def paint(self, focus=()):
        if not self.current() or not self.model:
            return
        frame = self.frame
        focus = focus or self.focus_path()
        rows = self.model.visible()
        landing = next((i for i, r in enumerate(rows) if r.path == focus), 0)
        cells = [[("• " if r.node_id in self.marks.ids else "") + r.label(self.repo)] for r in rows]
        self.painting = True
        try:
            frame.rows, frame._shown_cells = rows, cells
            from quill.ui.github_issue_tree_patch import patch

            if not patch(frame.rows_view, rows, cells, landing):
                frame.rows_view.set_rows(rows, cells, landing, ours=False)
            self.focus = rows[landing].path if rows else ()
            frame.status.refresh()
            if self.model.truncated and not getattr(self, "reported_limit", False):
                self.reported_limit = True
                frame._say("Showing the first 5,000 items. Narrow the plan with a filter.")
        finally:
            self.painting = False

    def collapse(self, parent):
        self.model.collapse(parent)
        self.frame._wx.CallAfter(self.paint)

    def expand(self, parent, append=False):
        if not parent.has_children or parent.path in self.model.pending or self.model.truncated:
            return
        if not append and self.cache.fresh(parent.node_id):
            self.model.expanded.add(parent.path)
            self.frame._wx.CallAfter(self.paint)
            return
        ticket = self.model.begin(parent)
        cursor = self.model.pages[parent.node_id].cursor if append else ""
        self.queue.append((ticket, parent, cursor))

        def show_loading():
            if self.current() and self.model.pending.get(ticket.path) == ticket:
                self.paint()

        self.frame._wx.CallLater(300, show_loading)
        self.pump()

    def pump(self):
        while self.current() and self.running < 2 and self.queue:
            ticket, parent, cursor = self.queue.popleft()
            if self.model.pending.get(ticket.path) == ticket:
                self.submit(ticket, parent, cursor)

    def submit(self, ticket, parent, cursor):
        self.running += 1

        def done(page):
            self.running -= 1
            if not self.current():
                return
            if self.model.finish(ticket, page, append=bool(cursor)):
                saved = self.model.pages[parent.node_id]
                self.paint()
                self.frame._run_background(
                    "Keep issue plan",
                    lambda: self.cache.put(parent.node_id, saved),
                    lambda _: None,
                    self.cache_failed,
                )
                if self.model.rate_low and not self.warned:
                    self.warned = True
                    self.frame._say(
                        "GitHub's rate limit is nearly used up. Open one issue at a time."
                    )
            self.pump()

        def failed(error):
            self.running -= 1
            if self.current() and self.model.fail(ticket, append=bool(cursor)):
                self.paint()
                self.frame._say("Could not load sub-issues. Press Enter on Retry to try again.")
            self.pump()

        read = getattr(self.provider, "plan_children", children)
        self.frame._run_background(
            "Read sub-issues", lambda: read(self.token, parent, cursor), done, failed
        )

    def cache_failed(self, error):
        if self.current():
            self.frame._say("The plan was not saved. Check local storage before reopening it.")

    def activate(self, row):
        if row.placeholder in ("more", "error"):
            parent = next((p for p in self.frame.rows if p.path == row.ancestors), None)
            if parent:
                page = self.model.pages.get(parent.node_id)
                self.expand(
                    parent,
                    append=row.placeholder == "more"
                    or bool(page and page.cursor and parent.path in self.model.retry_more),
                )
        elif row.placeholder or row.leaf_reason:
            self.frame._say(row.label(self.repo))
        else:
            self.frame.details.SetFocus()


def row_refusal(frame, command):
    from quill.core.github.write_requirements import requirement_for

    state = getattr(frame.provider, "issue_browser", None)
    if state is None or state.model is None:
        return ""
    verb = command.removeprefix("github.workbench.")
    if verb.startswith("group_") or verb == "column_group":
        return "Group By needs the list view. Choose View, Show, As List."
    if verb in VIEW_COMMANDS or verb in (
        "open",
        "refresh",
        "refresh_uncached",
        "load_more",
        "back",
        "forward",
        "next_pane",
        "previous_pane",
    ):
        return ""
    if not state.current():
        return "The issue list changed. Refresh before continuing."
    row = frame.selected_row()
    if isinstance(row, IssueNode):
        if row.placeholder or row.leaf_reason:
            return "Select an issue to use this command."
        if getattr(getattr(state, "marks", None), "ids", None) and requirement_for(command):
            if verb == "close_reopen":
                return ""
            return "Clear the marks before using a single-issue command."
        if verb in {"move_sub_issue", "move_sub_issue_down"} or (
            verb == "undo_change" and getattr(state, "last_order", None)
        ):
            return ""
        if (
            requirement_for(command)
            or verb == "properties"
            and (row.repo != state.ref.instance or len(frame.selected_indices()) > 1)
        ):
            return "Open this issue in its repository list before making changes."
    return ""


def handle_row(frame, command):
    state = getattr(frame.provider, "issue_browser", None)
    if not state or not state.current() or state.model is None:
        return False
    row = frame.selected_row()
    verb = command.removeprefix("github.workbench.")
    if isinstance(row, IssueNode) and (
        verb == "open" or verb == "load_more" and row.placeholder == "more"
    ):
        state.activate(row)
        return True
    if verb == "refresh" and isinstance(row, IssueNode) and row.path in state.model.expanded:
        state.cache.invalidate(row.node_id)
        state.expand(row)
        return True
    return False
