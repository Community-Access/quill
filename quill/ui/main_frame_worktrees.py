"""Worktree commands for ``MainFrame``: Tools > Local Git > Worktrees.

Why QUILL cares about worktrees at all: checking out a different branch in
place rewrites every file on disk, including the one the user has open. A
sighted user notices the editor redraw; a screen-reader user does not -- the
document under the review cursor quietly becomes a different document with the
same name. A worktree gives each branch a folder of its own, so changing
context is "open a different file" (an action the user takes and hears)
instead of "this file is now a different file" (something that happens to
them). That is the accessibility argument, and it is the reason these
commands exist.

The mixin is the wiring only: it resolves a repository root, confirms git is
available, and hands work to the wx-free engine
(:mod:`quill.core.git_worktree`) and the two dialogs in
:mod:`quill.ui.git_worktree_dialogs`. Listing runs on a background task the
same way every other Local Git command does; the per-row actions run inline
while the modal list is up (as the Uncommitted Changes dialog's stage/unstage
already do), announced before and after so a slow ``git worktree add`` is
never silent.

Nothing git is asked on the UI thread before a dialog opens (#4706 row 15):
the worktree list and the branch names are read together on a worker, and New
Worktree uses what that read found. Only the reread after an action the user
just took (and heard announced) is still inline.

Depends on :class:`quill.ui.main_frame_local_git.LocalGitMixin` for the shared
``_local_git_ready`` / ``_local_git_repo_root`` / ``_local_git_runner``
helpers; both mixins are in ``MainFrame``'s bases.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Sequence

    from quill.core.git_worktree import WorktreeEntry


def read_worktree_state(runner: Any, root: str) -> tuple[Any, list[str]]:
    """The worktree list and every local branch name, in one worker-thread read."""
    from quill.core.git_worktree import list_worktrees
    from quill.core.local_git import list_local_branches

    result = list_worktrees(runner, root)
    try:
        names = [branch.name for branch in list_local_branches(root, runner=runner)]
    except Exception:  # noqa: BLE001 - an empty chooser is better than no dialog
        names = []
    return result, names


def free_branch_names(names: Sequence[str], entries: Sequence[Any]) -> list[str]:
    """Branches that are not already checked out in a worktree."""
    taken = {entry.branch for entry in entries if entry.branch}
    return [name for name in names if name not in taken]


class WorktreesMixin:
    """Adds the git worktree command surface to ``MainFrame``."""

    # ------------------------------------------------------------------
    # Commands

    def local_git_worktrees(self) -> None:
        """Tools > Local Git > Worktrees..."""
        if not self._local_git_ready():
            return
        root = self._local_git_repo_root()
        if root is None:
            return

        runner = self._local_git_runner()

        def listed(found: Any) -> None:
            result, names = found
            # What New Worktree needs, read now so the button asks git nothing.
            self._worktree_known = (root, list(names), list(result.worktrees))
            try:
                self._on_worktrees_listed(root, result)
            finally:
                self._worktree_known = None

        self._run_background_task(
            "Loading worktrees", lambda _progress: read_worktree_state(runner, root), listed
        )

    def local_git_new_worktree(self) -> None:
        """Tools > Local Git > New Worktree... (without opening the list first)."""
        if not self._local_git_ready():
            return
        root = self._local_git_repo_root()
        if root is None:
            return
        if getattr(self, "_worktree_new_pending", False):
            self._set_status("Still reading the repository's branches.")
            return
        from quill.ui.background_route import run_off_ui_thread

        runner = self._local_git_runner()
        self._worktree_new_pending = True
        self._set_status("Reading the repository's branches...")

        def ready(found: Any) -> None:
            self._worktree_new_pending = False
            result, names = found
            message = self._worktree_create_from(root, free_branch_names(names, result.worktrees))
            if message:
                self._set_status(message)

        def failed(error: BaseException) -> None:
            self._worktree_new_pending = False
            self._set_status(f"Could not read the repository's branches: {error}")

        run_off_ui_thread(
            self, "worktree-branches", lambda: read_worktree_state(runner, root), ready, failed
        )

    def _confirm_github_issue_worktree(self, parent: object, message: str) -> bool:
        wx = self._wx
        dialog = wx.MessageDialog(
            parent, message, "Create Local Git Worktree", wx.YES_NO | wx.NO_DEFAULT
        )
        try:
            return self._show_modal_dialog(dialog, "Create Local Git Worktree") == wx.ID_YES
        finally:
            dialog.Destroy()

    # The list dialog

    def _on_worktrees_listed(self, root: str, result: Any) -> None:
        if not result.ok:
            self._set_status(result.message)
            return
        from quill.ui.git_worktree_dialogs import WorktreesDialog

        WorktreesDialog(
            self.frame,
            list(result.worktrees),
            refresh_provider=lambda: self._worktree_entries(root),
            on_new=lambda: self._worktree_create(root),
            on_open=self._worktree_open,
            on_remove=lambda entry: self._worktree_remove(root, entry),
            on_lock_toggle=lambda entry: self._worktree_lock_toggle(root, entry),
            on_prune=lambda: self._worktree_prune(root),
            announce_cb=self._announce,
        ).show()

    def _worktree_entries(self, root: str) -> Sequence[WorktreeEntry]:
        from quill.core.git_worktree import list_worktrees

        result = list_worktrees(self._local_git_runner(), root)
        entries = result.worktrees if result.ok else ()
        known = getattr(self, "_worktree_known", None)
        if known is not None and known[0] == root:
            self._worktree_known = (root, known[1], list(entries))
        return entries

    # ------------------------------------------------------------------
    # Actions

    def _worktree_create(self, root: str) -> str:
        """New Worktree from the open list: the branches come from what was read."""
        known = getattr(self, "_worktree_known", None)
        if known is not None and known[0] == root:
            return self._worktree_create_from(root, free_branch_names(known[1], known[2]))
        return self._worktree_create_from(root, self._worktree_branch_names(root))

    def _worktree_create_from(self, root: str, branches: list[str]) -> str:
        from quill.core.git_worktree import add_worktree
        from quill.ui.git_worktree_dialogs import NewWorktreeDialog
        from quill.ui.github_issue_worktree import default_worktree_path

        request = NewWorktreeDialog(
            self.frame,
            branches,
            default_parent_folder=default_worktree_path(root, "worktree"),
            announce_cb=self._announce,
        ).show()
        if request is None:
            return "New worktree cancelled."
        self._announce("Creating the worktree. This can take a moment for a large repository.")
        with self._wx.BusyCursor():
            result = add_worktree(
                self._local_git_runner(),
                root,
                request.path,
                request.branch,
                create_branch=request.create_branch,
                from_ref=request.from_ref,
            )
        known = getattr(self, "_worktree_known", None)
        if known is not None and request.create_branch and request.branch not in known[1]:
            known[1].append(request.branch)  # a later New knows the branch exists
        return str(result.message)

    def _worktree_branch_names(self, root: str) -> list[str]:
        """Local branches that are not already checked out somewhere."""
        from quill.core.local_git import list_local_branches

        try:
            branches = list_local_branches(root, runner=self._local_git_runner())
        except Exception:  # noqa: BLE001 - an empty chooser is better than no dialog
            return []
        taken = {entry.branch for entry in self._worktree_entries(root) if entry.branch}
        return [b.name for b in branches if b.name not in taken]

    def _worktree_remove(self, root: str, entry: Any) -> str:
        from quill.core.git_worktree import remove_worktree

        if not self._worktree_confirm(
            f"Remove the worktree at {entry.path}?\n\n"
            "The folder and everything in it will be deleted from your disk. "
            "The branch itself stays in the repository.",
            "Remove Worktree",
        ):
            return "Worktree kept."
        result = remove_worktree(self._local_git_runner(), root, entry.path)
        if result.ok or "not committed" not in result.message:
            return str(result.message)
        if not self._worktree_confirm(
            f"{result.message}\n\nDiscard those changes and remove the worktree anyway?",
            "Discard Changes",
        ):
            return "Worktree kept, with its changes."
        forced = remove_worktree(self._local_git_runner(), root, entry.path, force=True)
        return str(forced.message)

    def _worktree_lock_toggle(self, root: str, entry: Any) -> str:
        from quill.core.git_worktree import lock_worktree, unlock_worktree

        runner = self._local_git_runner()
        if entry.is_locked:
            return str(unlock_worktree(runner, root, entry.path).message)
        reason = self._worktree_prompt(
            "Lock Worktree", "Why is this worktree locked? (optional):", ""
        )
        if reason is None:
            return "Lock cancelled."
        return str(lock_worktree(runner, root, entry.path, reason=reason).message)

    def _worktree_prune(self, root: str) -> str:
        from quill.core.git_worktree import prune_worktrees

        return str(prune_worktrees(self._local_git_runner(), root).message)

    # ------------------------------------------------------------------
    # Open in QUILL

    def _worktree_open(self, entry: Any) -> tuple[str, bool]:
        """Open the counterpart of the current document inside *entry*.

        QUILL's file surface opens documents, not folders, so "open this
        worktree" means "open the same file, from over there". When there is
        no counterpart (the file is new on this branch, or nothing is open),
        the user is told so and given a file picker already pointed at the
        worktree folder rather than a dead end.
        """
        counterpart = self._worktree_counterpart(entry.path)
        if counterpart is not None:
            self.open_file(counterpart)
            return (f"Opened {counterpart.name} from {entry.path}.", True)
        chosen = self._worktree_pick_file(entry.path)
        if chosen is None:
            return (f"Nothing opened from {entry.path}.", False)
        self.open_file(chosen)
        return (f"Opened {chosen.name} from {entry.path}.", True)

    def _worktree_counterpart(self, worktree_path: str) -> Path | None:
        path = getattr(getattr(self, "document", None), "path", None)
        if not path:
            return None
        try:
            current = Path(path).resolve()
            source_root = self._local_git_find_root(current)
            if source_root is None:
                return None
            relative = current.relative_to(Path(source_root).resolve())
            candidate = Path(worktree_path) / relative
        except (OSError, ValueError):
            return None
        return candidate if candidate.is_file() else None

    def _worktree_pick_file(self, worktree_path: str) -> Path | None:
        wx = self._wx
        self._announce(
            f"No counterpart of the current document in {worktree_path}. Choose a file to open."
        )
        with wx.FileDialog(
            self.frame,
            "Open a file from this worktree",
            defaultDir=worktree_path,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if self._show_modal_dialog(dialog, "Open From Worktree") != wx.ID_OK:
                return None
            return Path(dialog.GetPath())

    # ------------------------------------------------------------------
    # Shared prompts

    def _worktree_confirm(self, message: str, title: str) -> bool:
        wx = self._wx
        dialog = wx.MessageDialog(
            self.frame, message, title, wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING
        )
        try:
            return self._show_modal_dialog(dialog, title) == wx.ID_YES
        finally:
            dialog.Destroy()

    def _worktree_prompt(self, title: str, label: str, value: str = "") -> str | None:
        wx = self._wx
        with wx.TextEntryDialog(self.frame, label, title, value) as dialog:
            if self._show_modal_dialog(dialog, title) != wx.ID_OK:
                return None
            return str(dialog.GetValue()).strip()

    # ------------------------------------------------------------------
    # Command palette registration

    def _register_worktree_commands(self) -> None:
        entries = (
            ("localgit.worktrees", "Local Git: Worktrees...", self.local_git_worktrees),
            ("localgit.new_worktree", "Local Git: New Worktree...", self.local_git_new_worktree),
        )
        for command_id, title, handler in entries:
            self.commands.try_register(command_id, title, handler, self._binding_for(command_id))


__all__ = ["WorktreesMixin"]
