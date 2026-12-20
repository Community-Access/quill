"""View, Go and the Filter menu in the GitHub Workbench (GitHub PRD 4, 17; Part C, C5).

The GitHub provider's half of the bar's View and Go rows:

- **View > Show, Open or Closed, Sort By:** radio rows, the choice kept per
  window until changed, and the Issues lists load accordingly.
- **View > Quick Filters:** each toggle writes or removes its qualifier in
  the one filter box (:mod:`quill.core.github.filter_menu`), checked while it
  is on, and named in the window title and the Items cell.
- **Show Only and Hide** on any cell of a row (its context menu), the same
  query again.
- **Group By:** the groups become tree nodes under the list's node.
- **Local filtering, honestly:** what GitHub's search cannot answer (Has
  Conflicts) is checked over the loaded rows and the Items cell says so,
  with Load All (Ctrl+Shift+Page Down) to be sure.
- **Columns...** chooses the list's columns, remembered per view.
- **Sort By and Group By > By Column...** on every other list (branches,
  releases, runs, discussions, alerts, people...), over its loaded rows
  (:mod:`quill.ui.github_workbench_list_order`), remembered per list.
- **Go > Next and Previous Unread** (Ctrl+Period, Ctrl+Shift+Period), and the
  dynamic Pinned, Favorites and saved-search submenus.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.github.filter_menu import (
    TOGGLES,
    active,
    cell_choices,
    clear_toggles,
    group_rows,
    local_only,
    local_status,
    matches_local,
    show_only,
    toggle,
    toggle_words,
)
from quill.core.github.items_provider import GitHubItem
from quill.core.github.workbench_tips import LONG_LIST
from quill.core.workbench.filters import Query
from quill.ui.github_workbench_list_order import GitHubWorkbenchListOrderMixin

__all__ = ["GitHubWorkbenchViewMixin", "row_values"]

_P = "github.workbench."
_TOGGLE_KEYS = {item.key for item in TOGGLES}
_VALUE_PROMPTS = {"assigned_to": "Assigned to (a login)", "opened_by": "Opened by (a login)"}


def row_values(row: object) -> dict[str, object]:
    """A row's attributes for Show Only, Group By and local filtering."""
    if isinstance(row, GitHubItem):
        return {
            "labels": row.labels,
            "assignees": row.assignees,
            "author": row.author,
            "state": row.state,
            "review": row.review_status,
            "base": row.base_branch,
            "head": row.head_branch,
            "issue_type": row.issue_type,
            "repository": "",
        }
    repo = str(getattr(row, "repo", "") or "")
    return {"repo": repo, "repository": repo}


def _filters_here(node: Any) -> bool:
    """Whether a node's qualifiers are answered over its loaded rows (not by GitHub's search)."""
    from quill.core.workbench.tree import Scope

    loader = str(getattr(node, "loader", ""))
    if getattr(node, "scope", None) is Scope.QUERY or loader in ("items:issues", "explore:search"):
        return False
    return not loader.startswith(("across:", "help:"))


class GitHubWorkbenchViewMixin(GitHubWorkbenchListOrderMixin):
    """View, Go and filters for the GitHub provider."""

    items: Any
    frame: Any
    _say: Callable[[str], None]
    _ask_text: Callable[..., str]
    _view: dict[str, str]
    issue_browser: Any = None
    local_note: str = ""
    _load_all_for: Any = None

    # -- state -----------------------------------------------------------------

    def view_choice(self, name: str) -> str:
        if getattr(self, "_view", None) is None:
            from quill.core.github.workbench_prefs import load_prefs

            prefs = load_prefs()
            self._view = {"show": "", "state": "", "sort": prefs.default_sort, "group": "none"}
            self._default_state = prefs.default_state
        return self._view.get(name, "")

    def state_in_force(self) -> str:
        """The chosen Open or Closed, or the Workbench Options default until one is chosen."""
        return self.view_choice("state") or getattr(self, "_default_state", "open")

    def is_checked(self, command_id: str) -> bool:
        from quill.ui.github_workbench_issue_tree import VIEW_COMMANDS, displayed

        verb = command_id.removeprefix(_P)
        if verb in VIEW_COMMANDS:
            browser = displayed(self)
            tree = bool(browser and browser.model)
            if verb == "children_open_only":
                return tree and browser.model.open_only
            return tree if verb == "as_tree" else not tree
        for name in ("show", "state", "sort", "group"):
            if verb.startswith(f"{name}_"):
                current = self.view_choice(name) or {
                    "show": "both",
                    "state": self.state_in_force(),
                }.get(name, "")
                return verb == f"{name}_{current}"
        if verb.startswith("filter_") and verb[7:] in _TOGGLE_KEYS:
            frame = self.frame
            return frame is not None and verb[7:] in active(frame.filter.GetValue())
        return False

    def supports_view(self, command_id: str) -> bool:
        from quill.ui.github_workbench_issue_tree import VIEW_COMMANDS, displayed, list_of_issues

        verb = command_id.removeprefix(_P)
        if verb in VIEW_COMMANDS:
            browser = displayed(self)
            if verb == "children_open_only":
                return bool(browser and browser.model)
            return list_of_issues(self.frame)
        if verb.startswith("group_") and self.issue_browser and self.issue_browser.model:
            return False
        if verb in ("column_sort", "column_group"):
            return self.column_list_shown()
        if verb.startswith("sort_") or (
            verb.startswith("group_") and verb not in ("group_none", "group_repository")
        ):
            # GitHub's own orders and an issue's fields: the Issues lists only.
            return self.frame is None or self.frame.current is None or self.issue_list_shown()
        if verb.startswith(("show_", "state_", "group_")):
            return True
        if verb.startswith("filter_"):
            return verb[7:] in _TOGGLE_KEYS or verb == "filter_clear"
        if verb in ("show_only_cell", "hide_cell"):
            return self._selected_row() is not None
        return verb in ("columns", "load_more", "load_all", "next_unread", "previous_unread")

    def _selected_row(self) -> object | None:
        return self.frame.selected_row() if self.frame is not None else None

    def run_view(self, command_id: str) -> bool:
        """The View and Go rows above; False when *command_id* is not one of them."""
        verb = command_id.removeprefix(_P)
        frame = self.frame
        from quill.ui.github_workbench_issue_tree import VIEW_COMMANDS, choose

        if frame is None or not self.supports_view(command_id):
            return False
        if verb in VIEW_COMMANDS:
            choose(self, verb)
            return True
        for name in ("show", "state", "sort", "group"):
            if verb.startswith(f"{name}_"):
                self.view_choice(name)
                self._view[name] = verb[len(name) + 1 :]
                if name == "group":
                    if verb == "group_none":
                        self.clear_column_group()
                    self.apply_grouping()
                elif name == "sort":
                    frame.reload()
                else:
                    frame.reload()
                return True
        if verb == "filter_clear":
            frame.filter.ChangeValue(clear_toggles(frame.filter.GetValue()))
            frame.apply_filter()
            return True
        if verb.startswith("filter_"):
            self._toggle(verb[7:])
            return True
        actions = {
            "columns": self.choose_columns,
            "column_sort": self.sort_by_column,
            "column_group": self.group_by_column,
            "load_more": self.load_more,
            "load_all": self.load_all,
            "next_unread": lambda: self.move_unread(1),
            "previous_unread": lambda: self.move_unread(-1),
        }
        actions[verb]()
        return True

    # -- filters ---------------------------------------------------------------

    def _toggle(self, key: str) -> None:
        frame = self.frame
        text = frame.filter.GetValue()
        value = ""
        if key in _VALUE_PROMPTS and key not in active(text):
            value = self._ask_text(_VALUE_PROMPTS[key].split(" (")[0], _VALUE_PROMPTS[key] + ":")
            if not value:
                return
        frame.filter.ChangeValue(toggle(text, key, value.lstrip("@")))
        frame.apply_filter()

    def cell_rows(self) -> list[tuple[str, str]]:
        """Show Only and Hide, for each value in the selected row (its context menu)."""
        from quill.core.github.issue_fields_rows import field_choices

        row = self._selected_row()
        return [*cell_choices(row_values(row)), *field_choices(row)] if row is not None else []

    def show_only_cell(self, qualifier: str, *, hide: bool = False) -> None:
        frame = self.frame
        frame.filter.ChangeValue(show_only(frame.filter.GetValue(), qualifier, hide=hide))
        frame.apply_filter()

    def load(
        self,
        ref: Any,
        node: Any,
        query: Query,
        *,
        limit_override: int | None = None,
    ) -> list[object]:
        """A node's rows (off the UI thread), filtered and in the list's chosen column order.

        The qualifiers this list answers are applied here (Appendix C). Issues
        and pull requests, searches and Across Repositories filter their own
        way; every other list is read whole and filtered over its rows.
        """
        rows: list[object] = self.order_loaded(
            node,
            self.load_rows(ref, node, query, limit_override=limit_override),  # type: ignore[attr-defined]
        )
        if not query.conditions or not _filters_here(node):
            return rows
        from quill.core.github.object_filters import filter_note, filter_rows

        kept, unknown = filter_rows(
            rows,
            query.conditions,
            lambda row: self.row_type(node, row),  # type: ignore[attr-defined]
            list_type=node.row_type,
        )
        note = filter_note(len(rows), len(kept), unknown, complete=False)
        self.local_note = f"{self.local_note} {note}".strip()
        return kept

    def split_query(self, text: str) -> tuple[str, list[tuple[str, str, bool]]]:
        return local_only(text)

    def filter_locally(self, rows: list[object], text: str, *, complete: bool) -> list[object]:
        """Rows that meet the local conditions in *text*; the note says it honestly."""
        _server, local = local_only(text)
        if not local:
            self.local_note = ""
            return rows
        kept = [row for row in rows if matches_local(self._local_values(row), local)]
        self.local_note = local_status(len(rows), len(kept), complete=complete)
        return kept

    def _local_values(self, row: object) -> dict[str, object]:
        values = row_values(row)
        if isinstance(row, GitHubItem) and row.is_pr:
            values["conflicts"] = getattr(self, "_merge_states", {}).get(row.number, "")
        return values

    def enrich_issue_rows(
        self, repository: str, rows: list[Any], local: list[tuple[str, str, bool]]
    ) -> list[Any]:
        """Off the UI thread: merge states for Has Conflicts, and the issue fields when shown.

        The fields cost a request an issue, so they are read only while the
        Issue fields column is chosen (Columns..., Ctrl+Shift+U).
        """
        if any(key == "conflicts" for key, _v, _n in local):
            self.fetch_merge_states(repository, list(rows))
        from quill.core.github.issue_fields_rows import read_row_fields
        from quill.ui.github_items_view import VIEW_ISSUES, workbench_columns

        shown = self.visible_columns(f"items:{VIEW_ISSUES}", workbench_columns(VIEW_ISSUES))
        if "issue_fields" not in shown:
            return rows
        return read_row_fields(self.github_api(), repository, rows)  # type: ignore[attr-defined]

    def fetch_merge_states(self, repository: str, rows: list[object]) -> None:
        """Each loaded pull request's merge state, for Has Conflicts (off the UI thread)."""
        api = self.github_api()  # type: ignore[attr-defined]
        found: dict[int, str] = {}
        for row in rows:
            if isinstance(row, GitHubItem) and row.is_pr:
                try:
                    answer = api.rest("GET", f"/repos/{repository}/pulls/{row.number}")
                except Exception:  # noqa: BLE001 - an unknown state is not a conflict
                    continue
                data = answer.data if isinstance(answer.data, dict) else {}
                found[row.number] = str(data.get("mergeable_state") or "")
        self._merge_states = found

    def title_words(self) -> str:
        """The filters on, for the window title: ", assigned to me, no milestone"."""
        frame = self.frame
        words = toggle_words(frame.filter.GetValue()) if frame is not None else ""
        return f", {words}" if words else ""

    def after_fill(self, frame: Any) -> None:
        """After a list fills: the title names the filters, the groups are rebuilt."""
        from quill.ui.github_workbench_issue_tree import start

        start(self, frame)
        current = frame.current
        instance = current.instance if current is not None else ""
        state = self.state_in_force()
        what = f"{len(frame.rows)} shown ({state})"
        title = f"{self.window_title(instance)} - {what}{self.title_words()}"  # type: ignore[attr-defined]
        frame.frame.SetTitle(title)
        if self.view_choice("group") != "none" or self.column_grouped():
            self.apply_grouping()
        if current is not None and current.key.startswith("across"):
            self.across_after_fill(frame)  # type: ignore[attr-defined]  # ] [ and Back's place
        long_list = len(frame.rows) >= LONG_LIST and not frame.filter.GetValue().strip()
        if long_list and current is not None and current != getattr(self, "_long_list_at", None):
            self._long_list_at = current  # once per visit, not once per refresh
            self.offer_tip("long_list_no_filter")
        first_tour = getattr(self, "maybe_first_tour", None)
        if callable(first_tour):
            first_tour()  # the first visit's spoken tour, once (GH-R-115)

    def save_tip_moments(self) -> None:
        """Keep the tip counts and the tour's mark, if this window used them (on close)."""
        moments = getattr(self, "_tip_moments", None)
        if moments is not None:
            moments.save()

    def offer_tip(self, moment_id: str) -> None:
        """Count a slow way; on its third time, its tip in the details pane, unspoken (D16)."""
        from quill.core.github.workbench_prefs import load_prefs
        from quill.core.github.workbench_tips import TipMoments

        prefs = load_prefs()
        moments = getattr(self, "_tip_moments", None) or TipMoments.load()
        self._tip_moments = moments
        words = moments.record(moment_id, enabled=prefs.tips_when_useful, plain=prefs.plain_help)
        frame = getattr(self, "frame", None)
        if words and frame is not None:
            frame.details.ChangeValue(f"{frame.details.GetValue()}\n\n{words}".strip())

    # -- grouping ----------------------------------------------------------------

    def apply_grouping(self) -> None:
        frame = self.frame
        if self.column_grouped():
            node = frame.node(frame.current)
            found = self.column_groups(node, list(frame.rows))
            frame.show_groups([(f"{name} ({len(rows)})", rows) for name, rows in found])
            return
        field = self.view_choice("group")
        if field == "none":
            frame.show_groups([])
            return

        def values(row: object) -> list[str]:
            found = row_values(row)
            key = {"label": "labels", "assignee": "assignees", "type": "issue_type"}.get(
                field, field
            )
            value = found.get(key)
            if isinstance(value, tuple):
                return [str(v) for v in value]
            return [str(value)] if value else []

        groups = group_rows(list(frame.rows), field, values)
        if field == "repository" and frame.current is not None:
            # Across Repositories keeps the set's order, not the alphabet (GX16).
            rank = {str(getattr(r, "repo", "")): i for i, r in enumerate(frame.rows)}
            groups.sort(key=lambda pair: rank.get(pair[0], len(rank)))
        frame.show_groups([(f"{name} ({len(rows)})", rows) for name, rows in groups])

    # -- columns, Load All, unread ------------------------------------------------

    def visible_columns(self, view: str, columns: tuple[str, ...]) -> tuple[str, ...]:
        """The chosen columns; until a choice, every column but the issue type and fields."""
        from quill.core.github.issue_fields_rows import ISSUE_FIELD_COLUMNS

        default = tuple(c for c in columns if c not in ISSUE_FIELD_COLUMNS) or columns
        try:
            from quill.ui.github_workbench_loaders import saved_items_for

            chosen = saved_items_for(self.items).get_columns(f"workbench:{view}", list(default))
        except Exception:  # noqa: BLE001 - unreadable choices show the default columns
            return default
        kept = tuple(c for c in chosen if c in columns)
        return kept or default

    def shaped_columns(self, visible: tuple[str, ...]) -> tuple[str, ...]:
        """*visible*, or the one braille column when Short rows for braille is on (GH-R-114)."""
        from quill.core.github.workbench_prefs import load_prefs
        from quill.core.workbench.braille_rows import BRAILLE_COLUMN
        from quill.ui.list_speech_hooks import github_items_columns

        self._speech_on = False
        spoken = github_items_columns(visible)  # a List Speech Template, when one is assigned
        if spoken is not None:
            self._speech_on = True
            self._braille_source = visible
            return spoken
        self._braille_source = visible
        if len(visible) < 2 or not load_prefs().braille_rows:
            return visible
        return (BRAILLE_COLUMN,)

    def shaped_cells(self, row: object, columns: tuple[str, ...]) -> list[str]:
        """A row's cells under *columns*; under the braille column, one short line."""
        from quill.core.github.explore_models import ExploreRow
        from quill.core.workbench.braille_rows import BRAILLE_COLUMN, braille_row
        from quill.ui.github_items_view import row_cells
        from quill.ui.list_speech_hooks import row_label, spoken_cells

        if isinstance(row, ExploreRow):
            return [row_label(row, row.label)]
        if columns != (BRAILLE_COLUMN,):
            return row_cells(row, columns, full=False)
        source = getattr(self, "_braille_source", ())
        if getattr(self, "_speech_on", False):
            return spoken_cells(row, source, lambda r, c: row_cells(r, c, full=False))
        return [braille_row(row_cells(row, source, full=False), source)]

    def choose_columns(self) -> None:
        frame = self.frame
        if frame.current is None:
            return
        node = frame.node(frame.current)
        everything = self.all_columns(node)  # type: ignore[attr-defined]
        if len(everything) < 2:
            self._say("This list has one column.")
            return
        wx = frame._wx
        from quill.ui.dialog_contract import show_modal_dialog

        # Under Short rows for braille, the columns chosen are what the one line holds.
        shown = set(getattr(self, "_braille_source", ()) or frame._columns)
        labels = [name.replace("_", " ").capitalize() for name in everything]
        with wx.MultiChoiceDialog(
            frame.frame, "Columns to show, in order:", "Columns", labels
        ) as dialog:
            dialog.SetSelections([i for i, name in enumerate(everything) if name in shown])
            if show_modal_dialog(dialog, "Columns") != wx.ID_OK:
                return
            picked = [everything[i] for i in dialog.GetSelections()]
        if not picked:
            self._say("Keep at least one column.")
            return
        from quill.ui.github_workbench_loaders import saved_items_for

        saved = saved_items_for(self.items)
        saved.set_columns(f"workbench:{node.loader}", picked)
        frame._set_columns(node)
        frame._fill_list()
        self._say(f"{len(picked)} columns.")

    def load_all(self) -> None:
        frame = self.frame
        self._load_all_for = frame.current
        frame.reload(report=True, limit_override=1000)

    def load_more(self) -> None:
        """Load More: one more page of this view, up to Load All's thousand."""
        frame = self.frame
        self.offer_tip("load_more_again")
        ref = frame.current
        if ref is not None and ref == getattr(self, "_load_all_for", None):
            self._say("Every page this view can hold is already loaded.")
            return
        pages = getattr(self, "_more_pages", None)
        if pages is None:
            pages = self._more_pages = {}
        if self.page_limit(ref, 1) >= 1000:
            self._say("Every page this view can hold is already loaded.")
            return
        pages[ref] = pages.get(ref, 1) + 1
        frame.reload(report=True)

    def count_words(self, ref: Any, count: int) -> str:
        """A node's count for the tree: "12", or "50 or more" when the list stopped at a page."""
        from quill.core.github.items_provider_constants import DEFAULT_PAGE_LIMIT
        from quill.ui.github_workbench_explore import EXPLORE_PAGE

        try:
            node = self.frame.node(ref)
        except (KeyError, AttributeError):
            return str(count)
        default = EXPLORE_PAGE if node.loader.startswith("explore:") else DEFAULT_PAGE_LIMIT
        return (
            f"{count} or more" if count and count >= self.page_limit(ref, default) else str(count)
        )

    def page_limit(
        self,
        ref: Any,
        default: int,
        *,
        limit_override: int | None = None,
    ) -> int:
        """Rows to ask for: a page, a page more for each Load More, or Load All's thousand."""
        if limit_override is not None:
            return min(1000, limit_override)
        pages = (getattr(self, "_more_pages", None) or {}).get(ref, 1)
        return min(1000, default * pages)

    def move_unread(self, step: int) -> None:
        frame = self.frame
        rows = frame.rows
        if not rows:
            self._say("Nothing here.")
            return
        chosen = frame.selected_indices()
        start = chosen[0] if chosen else (-1 if step > 0 else len(rows))
        index = start + step
        while 0 <= index < len(rows):
            if str(getattr(rows[index], "label", "")).startswith("Unread"):
                frame.focus_row(index)  # one change, so the row is read once
                frame.list.SetFocus()
                return
            index += step
        self._say("No more unread." if step > 0 else "No unread before this one.")

    # -- Go's dynamic submenus ------------------------------------------------------

    def dynamic_menu(self, key: str) -> list[tuple[str, Callable[[], None]]]:
        from quill.ui.github_workbench_loaders import saved_items_for

        try:
            saved = saved_items_for(self.items)
        except Exception:  # noqa: BLE001
            return []
        if key == "pinned":
            return [(repo, lambda r=repo: self._go_repository(r)) for repo in saved.pinned]
        if key == "favorites":
            return [
                (entry.title or entry.url, lambda e=entry: self._open_favorite(e.url))
                for entry in saved.favorites
            ]
        if key == "saved_searches":
            return [
                (query, lambda q=query: self._go_filtered("", "search_issues", "", q))  # type: ignore[attr-defined]
                for query in saved.searches or []
            ]
        return []

    def _go_repository(self, repository: str) -> None:
        target = self.add_instance("repository", repository)  # type: ignore[attr-defined]
        if target is None:
            return
        self.frame.rebuild_tree()
        self.frame.select(target)
        self.frame.tree.SetFocus()

    def _open_favorite(self, url: str) -> None:
        self._open_classic(None, None, reference=url)  # type: ignore[attr-defined]
