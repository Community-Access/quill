"""Stage / unstage for the Uncommitted Changes dialog, off the UI thread (#2681).

git can wait on a large repo or a held ``index.lock``. Run inline from the
button handler it froze the window, a failure raised into the event loop with
no message, and on success the list still showed the old state. Here the git
call and the status re-read run on the background-task runner; the result
refreshes the open list and says the outcome. A failure is reported by the
runner itself (plain words, error details) and never claims "Staged".
"""

from __future__ import annotations

from typing import Any

__all__ = ["run_change"]


def run_change(host: Any, root: str, kind: str, path: str, dialog: Any) -> None:
    """Run ``kind`` ("stage", "unstage" or "stage all") on *path* in the background."""
    from quill.core import local_git

    runner = host._local_git_runner()
    if kind == "stage":
        label, done_text = f"Staging {path}", f"Staged {path}"

        def act() -> None:
            local_git.stage_file(root, path, runner=runner)

    elif kind == "unstage":
        label, done_text = f"Unstaging {path}", f"Unstaged {path}"

        def act() -> None:
            local_git.unstage_file(root, path, runner=runner)

    else:
        label, done_text = "Staging all changes", "Staged all changes"

        def act() -> None:
            local_git.stage_all(root, runner=runner)

    def work(_progress: object) -> object:
        act()
        # Only an open list needs the fresh status; the read is also git, so it
        # stays on the worker.
        return local_git.get_status(root, runner=runner) if dialog is not None else None

    def finished(status: Any) -> None:
        host._set_status(done_text)
        if status is None:
            host._announce(done_text)
            return
        dialog.refresh(list(status.changes))
        left = len(status.changes)
        host._announce(f"{done_text}. {left} changed file{'' if left == 1 else 's'} left.")

    host._run_background_task(label, work, finished)
