"""Explicit selected-Watch local repair setup; never starts a repair."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import wx

from quill.core.ai import agent_release_scope
from quill.core.git_binaries import resolve_git
from quill.core.github.navigation_state import account_key_for_token
from quill.stability.safe_mode import should_enable_safe_mode
from quill.stability.safe_subprocess import run_subprocess_safely
from quill.ui.agent_presenting_output import presenting
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.pr_repair_review import TITLE, LocalRepairReview, show_local_repair_review

UNAVAILABLE = (
    "Supervised Start is unavailable. The ordinary Local Worktree command is separate "
    "and may start from a different ref. No repair was started."
)


def repair_setup_available(owner: Any, row: object) -> bool:
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.PR_REPAIR):
        return False
    frame = owner.frame
    return bool(
        frame is not None
        and callable(getattr(owner, "start_worktree", None))
        and not any(presenting(value) for value in (owner, frame, frame.frame))
        and len(frame.selected_indices()) == 1
        and owner._pr_watch_target(frame.selected_row()) == owner._pr_watch_target(row)
        and owner._fits_review_watched_failures(row)
        and getattr(owner, "_local_repair_review", None) is None
    )


def cancel_local_repair(owner: Any, *, stale_only: bool = False) -> None:
    review = getattr(owner, "_local_repair_review", None)
    if review is not None:
        if stale_only:
            review.cancel_if_stale()
        else:
            review.cancel()


def choose_repair_folders(
    owner: Any, frame: Any, target: Any, offer: Any
) -> tuple[Path, Path] | None:
    dialog = wx.DirDialog(
        frame.frame,
        message="Choose the exact original local checkout for the watched pull request.",
        style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
    )
    try:
        if show_modal_dialog(dialog, TITLE) != wx.ID_OK:
            return None
        root = Path(dialog.GetPath())
    finally:
        dialog.Destroy()
    default = root.parent / f"{root.name}-quill-repair-pr-{target.number}-{offer.head[:12]}"
    proposed = owner._ask_text_or_none(
        TITLE,
        "Propose a separate nonexistent sibling folder. Nothing will be created.",
        value=str(default),
    )
    return (root, Path(proposed)) if proposed else None


def begin_local_repair_setup(owner: Any, row: object) -> None:
    if not repair_setup_available(owner, row):
        return
    frame = owner.frame
    target = owner._pr_watch_target(row)
    offers = owner._pr_failure_offers()
    offer = offers[target]
    api = owner.github_api()
    items = owner.items
    host = api.host
    current, generation = frame.current, frame._generation
    executable = resolve_git()
    if not executable or not Path(executable).is_absolute():
        owner._say("A verified local Git executable is unavailable.")
        return

    def authorized() -> bool:
        # Only ordinary controller identity and local consent here: no native reads.
        return bool(
            owner.frame is frame
            and owner.items is items
            and frame.current == current
            and frame._generation == generation
            and offers.get(target) is offer
            and account_key_for_token(getattr(items, "token", None)) == target.account
            and api.local_key == target.account
            and api.host == host
            and not any(presenting(value) for value in (owner, frame, frame.frame))
            and not should_enable_safe_mode(sys.argv, os.environ)
            and not owner.watch_round_blocked()
        )

    def selected() -> bool:
        return bool(
            authorized()
            and owner.github_api().host == host
            and len(frame.selected_indices()) == 1
            and owner._pr_watch_target(frame.selected_row()) == target
        )

    def runner(args: Any, **kwargs: Any) -> Any:
        if not authorized() or not args or args[0] != "git":
            raise ValueError("Local repair review is no longer authorized.")
        return run_subprocess_safely([str(executable), *args[1:]], **kwargs)

    if (
        not owner._confirm(
            TITLE,
            "Verify the current watched failed checks and inspect explicitly selected local Git "
            "metadata twice? No folder or worktree is created, no log is read or sent, "
            "and no repair starts.",
        )
        or not selected()
    ):
        return

    def finished() -> None:
        if getattr(owner, "_local_repair_review", None) is review:
            owner._local_repair_review = None

    review = LocalRepairReview(
        api=api,
        target=target,
        offer=offer,
        runner=runner,
        authorized=authorized,
        selected=selected,
        choose_folders=lambda: choose_repair_folders(owner, frame, target, offer),
        submit=frame._run_background,
        show_review=lambda intent: show_local_repair_review(frame.frame, intent),
        on_reviewed=lambda _intent: owner._say(UNAVAILABLE),
        announce=owner._say,
        on_finished=finished,
    )
    owner._local_repair_review = review
    if not review.begin(explicitly_selected=True):
        review.cancel()
