"""Branches/Workflow-Runs write actions and view-column selection for
:class:`~quill.ui.github_items_dialog.GitHubItemsDialog`.

Split out to keep that module under its GATE-11 size budget -- this mixin
sits alongside ``GitHubItemsDialog`` in its own MRO (the same
sibling-mixin-sharing-self pattern ``MainFrame``'s feature mixins already
use), so every method here reads/writes the parent dialog's own attributes
(``self._repo``, ``self._rows``, ``self._provider``, etc.) with no
constructor of its own.

Covers: **Compare Branches** (Ctrl+Shift+B, read-only, no authenticated
session required), the **Columns...** per-view column-visibility menu,
**Delete Branch**, **Re-run Workflow**, and **View Artifacts...** (the last
three are write/read actions reached from the Actions... menu on a Branches
or Workflow Runs row).
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from quill.core.github.items_provider import GitHubBranch, GitHubBranchComparison, GitHubItemsError
from quill.ui.github_items_view import (
    RELEASE_ASSET_COLUMNS,
    VIEW_BRANCHES,
    VIEW_COLUMNS,
    VIEW_RELEASES,
)

if TYPE_CHECKING:
    pass


class GitHubBranchActionsMixin:
    """Adds Compare Branches, Columns..., and branch/run actions to
    ``GitHubItemsDialog``."""

    # ------------------------------------------------------------------
    # Column selection (GHManage parity, Columns... menu)

    def _current_columns(self) -> tuple[str, ...]:
        """The visible column subset for the current view (Columns... menu).

        While drilled into a release's assets (Enter on a release row), the
        Releases view shows the fixed asset columns instead -- assets are not a
        switchable top-level view, so they have no Columns... entry."""
        if self._view == VIEW_RELEASES and getattr(self, "_drill_release", None) is not None:
            return RELEASE_ASSET_COLUMNS
        return tuple(self._visible_columns.get(self._view, VIEW_COLUMNS[self._view]))

    def _on_columns_menu(self, _event: object) -> None:
        """Choose which columns are shown for the current view (GHManage parity)."""
        wx = self._wx
        all_columns = VIEW_COLUMNS[self._view]
        current = list(self._visible_columns.get(self._view, all_columns))
        menu = wx.Menu()
        ids: dict[int, str] = {}
        for col in all_columns:
            item_id = wx.NewIdRef()
            item = menu.AppendCheckItem(item_id, col)
            item.Check(col in current)
            ids[int(item_id)] = col

        def _on_toggle(event: object) -> None:
            col = ids.get(int(event.GetId()))
            if col is None:
                return
            visible = list(self._visible_columns.get(self._view, all_columns))
            if col in visible:
                if len(visible) <= 1:
                    self._announce("At least one column must stay visible.")
                    return
                visible.remove(col)
            else:
                visible = [c for c in all_columns if c in visible or c == col]
            self._visible_columns[self._view] = visible
            self._saved.set_columns(self._view, visible)
            self._rebuild_columns()
            self._populate_list()

        menu.Bind(wx.EVT_MENU, _on_toggle)
        try:
            self._columns_btn.PopupMenu(menu)
        finally:
            menu.Destroy()

    # ------------------------------------------------------------------
    # Compare Branches (Ctrl+Shift+B): read-only, no authenticated session

    def _on_compare_branches(self) -> None:
        """Ctrl+Shift+B / Compare...: ahead/behind, commits, and changed files
        between two branches. Read-only, so unlike the Batch.../Actions...
        menus this needs no authenticated session (GHManage parity)."""
        wx = self._wx
        if not self._repo:
            self._announce("Load a repository first.")
            return
        if self._view != VIEW_BRANCHES:
            self._announce("Compare Branches works in the Branches view.")
            return
        # Choose from the branches that exist rather than typing names, so a
        # typo or a repository whose default is not "main" cannot send a
        # comparison against nothing (#4689 row 63).
        branches = [row for row in self._rows if isinstance(row, GitHubBranch)]
        names = [branch.name for branch in branches]
        if len(names) < 2:
            self._announce("Compare Branches needs at least two branches in the list.")
            return
        selected = self._selected_indices()
        default_head = ""
        if len(selected) == 1 and isinstance(self._rows[selected[0]], GitHubBranch):
            default_head = self._rows[selected[0]].name
        default_base = next((b.default_branch for b in branches if b.default_branch), "")
        if default_base not in names or default_base == default_head:
            default_base = next((n for n in names if n != default_head), names[0])
        base = self._choose_branch("Base branch:", names, default_base)
        if base is None:
            return
        heads = [name for name in names if name != base]
        head = self._choose_branch(
            "Compare against (head branch):",
            heads,
            default_head if default_head in heads else heads[0],
        )
        if head is None:
            return
        self._set_status(f"Comparing {base}...{head}...")
        repo = self._repo

        def worker() -> None:
            try:
                comparison = self._provider.compare_branches(repo, base, head)
            except GitHubItemsError as exc:
                wx.CallAfter(self._set_status, f"Error: {exc}")
                return
            wx.CallAfter(self._show_compare_dialog, comparison)

        threading.Thread(  # GATE-40-OK: two-branch comparison fetch.
            target=worker, daemon=True
        ).start()

    def _choose_branch(self, prompt: str, names: list[str], preselect: str) -> str | None:
        wx = self._wx
        dlg = wx.SingleChoiceDialog(self.dialog, prompt, "Compare Branches", names)
        try:
            dlg.SetSelection(names.index(preselect) if preselect in names else 0)
            if self._show_modal(dlg, "Compare Branches") != wx.ID_OK:
                return None
            index = dlg.GetSelection()
        finally:
            dlg.Destroy()
        return names[index] if 0 <= index < len(names) else None

    def _show_compare_dialog(self, comparison: GitHubBranchComparison) -> None:
        from quill.ui.github_compare_branches_dialog import GitHubCompareBranchesDialog

        self._set_status(
            f"{comparison.head} is {comparison.ahead_by} ahead, "
            f"{comparison.behind_by} behind {comparison.base}."
        )
        GitHubCompareBranchesDialog(
            self.dialog, self._provider, self._repo, comparison, announce_cb=self._announce
        ).show()

    # ------------------------------------------------------------------
    # Delete branch / re-run workflow / view artifacts

    def _delete_selected_branch(self) -> None:
        selected = self._selected_indices()
        if len(selected) != 1:
            return
        model = self._rows[selected[0]]
        if not isinstance(model, GitHubBranch):
            return
        from quill.ui.github_repo_admin_dialogs import TypedConfirmDialog

        if not TypedConfirmDialog(
            self.dialog,
            title="Confirm Branch Deletion",
            message=(
                f"Delete branch {model.name!r} from {self._repo}? This cannot be undone from QUILL."
            ),
            expected=model.name,
        ).show():
            self._announce("Branch deletion cancelled.")
            return
        self._set_status(f"Deleting {model.name}...")
        branch_name = model.name
        repo = self._repo  # the confirmed repository, even if the box changes meanwhile

        def worker() -> None:
            wx = self._wx
            from quill.core.github.repo_admin import GitHubRepoAdminError, GitHubRepoAdminProvider

            provider = GitHubRepoAdminProvider(self._provider.token or "")
            try:
                provider.delete_branch(repo, branch_name)
            except GitHubRepoAdminError as exc:
                wx.CallAfter(self._set_status, f"Error: {exc}")
                return
            finally:
                provider.close()
            wx.CallAfter(self._on_branch_deleted, branch_name)

        threading.Thread(target=worker, daemon=True).start()  # GATE-40-OK: consented delete.

    def _on_branch_deleted(self, branch_name: str) -> None:
        self._set_status(f"Deleted branch {branch_name}")
        self._reload()

    def _rerun_selected_workflow(self) -> None:
        selected = self._selected_indices()
        if len(selected) != 1:
            return
        model = self._rows[selected[0]]
        run_number = getattr(model, "run_number", 0)
        run_id = getattr(model, "id", 0)
        if not run_id:
            self._announce("Select a workflow run first.")
            return
        if not self._confirm_action(
            f"Re-run workflow run #{run_number} in {self._repo}?", "Confirm Re-run"
        ):
            self._announce("Re-run cancelled.")
            return
        self._set_status(f"Re-running #{run_number}...")

        def worker() -> None:
            wx = self._wx
            try:
                self._provider.rerun_workflow_run(self._repo, run_id)
            except GitHubItemsError as exc:
                wx.CallAfter(self._set_status, f"Error: {exc}")
                return
            wx.CallAfter(self._set_status, f"Re-run started for #{run_number}")

        threading.Thread(target=worker, daemon=True).start()  # GATE-40-OK: consented re-run.

    def _view_artifacts_for_selected(self) -> None:
        selected = self._selected_indices()
        if len(selected) != 1:
            return
        model = self._rows[selected[0]]
        run_number = getattr(model, "run_number", 0)
        run_id = getattr(model, "id", 0)
        if not run_id:
            self._announce("Select a workflow run first.")
            return
        run_name = getattr(model, "name", "")
        run_url = getattr(model, "url", "")
        from quill.ui.github_artifacts_dialog import ArtifactsDialog

        dlg = ArtifactsDialog(
            self.dialog,
            self._provider,
            repo=self._repo,
            run_id=run_id,
            run_label=f"#{run_number} - {run_name}" if run_name else f"#{run_number}",
            run_url=run_url,
            announce_cb=self._announce,
        )
        dlg.show()

    def _view_jobs_for_selected(self) -> None:
        selected = self._selected_indices()
        if len(selected) != 1:
            self._announce("Select one workflow run first.")
            return
        model = self._rows[selected[0]]
        run_id = getattr(model, "id", 0)
        if not run_id:
            self._announce("This workflow run has no GitHub run ID.")
            return
        from quill.ui.github_workflow_jobs_dialog import WorkflowJobsDialog

        dialog = WorkflowJobsDialog(
            self.dialog,
            self._provider,
            repo=self._repo,
            run_id=run_id,
            run_label=f"#{getattr(model, 'run_number', 0)} {getattr(model, 'name', '')}",
            run_attempt=getattr(model, "run_attempt", 0),
            head_sha=getattr(model, "head_sha", ""),
            run_url=getattr(model, "url", ""),
            announce_cb=self._announce,
        )
        dialog.show()


__all__ = ["GitHubBranchActionsMixin"]
