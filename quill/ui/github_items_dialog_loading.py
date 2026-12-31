"""Deliver only the latest GitHub Items result while its dialog is open."""

from __future__ import annotations

import threading

from quill.core.github.items_provider import DEFAULT_PAGE_LIMIT, GitHubItem
from quill.ui.github_items_view import (
    VIEW_BRANCHES,
    VIEW_COMMITS,
    VIEW_ISSUES,
    VIEW_RELEASES,
    VIEW_RUNS,
    VIEW_TAGS,
    VIEW_WORKFLOWS,
    sort_items,
    view_label,
)


class GitHubItemsLoadingMixin:
    def _reload(self) -> None:
        if not self._repo:
            return
        limit = self._page * DEFAULT_PAGE_LIMIT
        self._load_token = token = object()
        focus = self._wx.Window.FindFocus()
        if focus in (self._refresh_btn, self._load_btn, self._repo_ctrl, self._more_btn):
            self._load_focus = focus
            self._list.SetFocus()
        elif focus is not self._list:
            self._load_focus = None
        self._set_loading(True)
        self._set_status(f"Loading {self._repo} ({view_label(self._view)})...")
        self._clear_list()
        threading.Thread(  # GATE-40-OK: items loader; bounded by limit (page * 30).
            target=self._load_worker,
            args=(self._repo, self._view, self._show, self._state, limit, token),
            daemon=True,
        ).start()

    def _load_worker(
        self, repo: str, view: str, show: str, state: str, limit: int, token: object | None = None
    ) -> None:
        wx = self._wx
        reference_error: str | None = None
        try:
            rows = self._fetch(repo, view, show, state, limit)
        except Exception as exc:  # noqa: BLE001 - report only for the current list
            error: str | None = str(exc)
            rows = []
        else:
            error = None
            # A pasted reference that does not resolve must not take the list
            # down with it, nor fail again on every Refresh (#4689 row 64).
            try:
                rows = self._load_reference_rows(repo, view, rows)
            except Exception as exc:  # noqa: BLE001 - reported, list still shown
                reference_error = str(exc)

        def finish() -> None:
            if getattr(self, "_closed", False) or token is not getattr(self, "_load_token", None):
                return
            if token is not None and (repo != self._repo or view != self._view):
                return
            if error is not None or reference_error is not None:
                self._initial_reference = None
            if error is not None:
                self._on_load_error(error)
                return
            self._on_rows_loaded(rows, view)
            if reference_error is not None:
                self._set_status(
                    f"Could not open the pasted reference: {reference_error}. "
                    "Showing the whole list instead."
                )

        wx.CallAfter(finish)

    def _fetch(self, repo: str, view: str, show: str, state: str, limit: int) -> list[object]:
        if view == VIEW_ISSUES:
            if self._search_query:
                # Advanced filtering: full GitHub search syntax, repo-scoped.
                found = self._provider.search_items(repo, self._search_query, limit=limit)
                return sort_items(found, self._sort)
            out: list[object] = []
            if show in ("issues", "both"):
                out += self._provider.fetch_issues(repo, state=state, limit=limit)
            if show in ("prs", "both"):
                out += self._provider.fetch_pulls(repo, state=state, limit=limit)
            return sort_items([r for r in out if isinstance(r, GitHubItem)], self._sort)
        if view == VIEW_BRANCHES:
            return self._provider.fetch_branches(repo, limit=limit)
        if view == VIEW_COMMITS:
            return self._provider.fetch_commits(repo, branch=self._drill_branch, limit=limit)
        if view == VIEW_TAGS:
            return self._provider.fetch_tags(repo, limit=limit)
        if view == VIEW_RELEASES:
            return self._provider.fetch_releases(repo, limit=limit)
        if view == VIEW_WORKFLOWS:
            return self._provider.fetch_workflows(repo, limit=limit)
        if view == VIEW_RUNS:
            return self._provider.fetch_workflow_runs(repo, limit=limit)
        return []

    def _on_rows_loaded(self, rows: list[object], view: str) -> None:
        if view != self._view:
            return  # a stale worker for a view the user already left
        self._unfiltered_rows = rows
        if self._repo:
            self._saved.remember_repo(self._repo)
        self._set_loading(False)
        origin = getattr(self, "_load_focus", None)
        self._load_focus = None
        self._apply_quick_filter(
            move_focus=origin is None or self._wx.Window.FindFocus() is self._list
        )
        self._restore_saved_selection()
        self._select_initial_reference()
        if self._resume_selection_missing:
            self._update_navigation_buttons()
            return
        self._record_navigation_location()

    def _on_load_error(self, message: str) -> None:
        self._set_loading(False)
        origin = getattr(self, "_load_focus", None)
        self._load_focus = None
        if origin is not None and self._wx.Window.FindFocus() is self._list:
            origin.SetFocus()
        self._set_status(f"Could not load items: {message}. Try Refresh.")
