"""Native Review Local Repair Setup; review only, never execution.

The selected Workbench command supplies its existing authenticated API, selected
failure offer, current consent/account lease, owner-selected local folders and
background lane. This seam performs no checkout, task start, log send or write.
Native selection is checked on the UI thread before/after both background stages.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.core.github import merge_readiness
from quill.core.github.merge_readiness import Readiness
from quill.core.github.pr_repair_intent import (
    LocalRepairIntent,
    prepare_local_repair,
    repair_intent_is_current,
)
from quill.core.github.pull_request_watch import FailureOffer, PullWatchTarget
from quill.core.github.workbench_api import GitHubApi
from quill.core.vault.sync import Runner
from quill.stability.redaction import redact_known_secrets, redact_outbound_line
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, ok_cancel_platform_order, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

_OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
TITLE = "Review Local Repair Setup"
_REFUSED = "Could not verify the selected local repair setup. No worktree or repair was started."
_REVIEWED = "Local repair setup reviewed. No worktree was created and no repair was started."


def review_text(intent: LocalRepairIntent) -> str:
    """Show exact typed local identities, not a diagnostic or outbound payload.

    A crash-bundle redactor deliberately masks every 40-digit Git OID and
    home-directory path. Here the owner selected the local folder, and the
    verified Git object IDs must remain exact for review. Registered secrets
    and control-bearing values are still refused, as are suspicious opaque
    check identifiers. Presenting mode must hold this dialog at the owner.
    """
    if (
        not _OID.fullmatch(intent.head)
        or not _OID.fullmatch(intent.source_head)
        or not intent.root.is_absolute()
        or not intent.destination.is_absolute()
        or intent.destination.parent != intent.root.parent
        or intent.branch != f"quill-repair-pr-{intent.target.number}-{intent.head[:12]}"
    ):
        raise ValueError("The exact local repair identifiers cannot be verified.")
    fields = (
        ("Repository", f"{intent.target.repository}#{intent.target.number}"),
        ("Watched commit", intent.head),
        ("Original checkout", str(intent.root)),
        ("Original current commit", intent.source_head),
        ("Proposed separate folder", str(intent.destination)),
        ("Proposed new branch", intent.branch),
        *(("Failed check identity", ident) for ident in intent.failed_ids),
    )
    if any(
        not value
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
        or redact_known_secrets(value) != value
        or (label == "Failed check identity" and redact_outbound_line(value) != value)
        for label, value in fields
    ):
        raise ValueError("The exact repair context cannot be displayed safely.")
    text = (
        "\n".join(f"{label}: {value}" for label, value in fields)
        + "\n\nThe original checkout and any uncommitted work stay as they are. "
        "Continue checks these exact details again. It does not create a worktree, "
        "read a job log, send anything to an AI, or start a repair. "
        "Supervised Start is unavailable; ordinary Local Worktree is a separate action."
    )
    if len(text) > 32_000:
        raise ValueError("The exact repair context is too long to review safely.")
    return text


class LocalRepairReviewDialog(wx.Dialog):
    """A readable exact setup, affirmative action never the default button."""

    def __init__(self, parent: wx.Window, intent: LocalRepairIntent) -> None:
        text = review_text(intent)  # validate before building any native control
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.SetHelpText("Review a separate local repair setup. Nothing is created or started.")
        self.continued = False
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label="&Repair setup"), 0, wx.LEFT | wx.TOP, 8)
        self.details = wx.TextCtrl(self, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY)
        set_accessible_name(self.details, "Repair setup")
        set_spoken_name(self.details, "Repair setup")
        self.details.SetHelpText(
            "Read the exact repository, watched commit, original checkout, proposed folder "
            "and branch, and each failed check identity. Nothing has been changed."
        )
        sizer.Add(self.details, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.continue_button = wx.Button(self, wx.ID_OK, label="&Continue")
        self.continue_button.SetHelpText(
            "Verifies the reviewed pull request and local setup again. "
            "Does not create a worktree, send a log, or start an agent."
        )
        self.continue_button.Bind(wx.EVT_BUTTON, self._continue)
        self.cancel_button = wx.Button(self, wx.ID_CANCEL, label="Cancel")
        self.cancel_button.SetHelpText("Leave the setup unchanged without continuing the review.")
        self.cancel_button.SetDefault()
        for button in ok_cancel_platform_order(self.continue_button, self.cancel_button):
            buttons.Add(button, 0, wx.RIGHT, 8)
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizer(sizer)
        self.SetInitialSize(dip_size(self, 720, 500))
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.SetAffirmativeId(wx.ID_NONE)
        self.details.SetInsertionPoint(0)
        self.details.SetFocus()

    def _continue(self, _event: Any) -> None:
        self.continued = True
        self.EndModal(wx.ID_OK)


def show_local_repair_review(parent: wx.Window, intent: LocalRepairIntent) -> bool:
    dialog = LocalRepairReviewDialog(parent, intent)
    try:
        return show_modal_dialog(dialog, TITLE) == wx.ID_OK and dialog.continued
    finally:
        dialog.Destroy()


class LocalRepairReview:
    """One explicitly selected review; native callbacks stay on the owner UI lane.

    The authorized callback must be worker-safe and include current account,
    network consent, Safe Mode and the exact owner offer. The selected callback
    is UI-only and confirms the same selected PR and owner window.
    Submit follows the Workbench background lane (work, done, failed). The
    reviewed callback receives intention data, never an execution token.
    The owner must cancel on close or selection/consent loss.
    """

    def __init__(
        self,
        *,
        api: GitHubApi,
        target: PullWatchTarget,
        offer: FailureOffer,
        runner: Runner,
        authorized: Callable[[], bool],
        selected: Callable[[], bool],
        choose_folders: Callable[[], tuple[Path, Path] | None],
        submit: Callable[..., None],
        show_review: Callable[[LocalRepairIntent], bool],
        on_reviewed: Callable[[LocalRepairIntent], None],
        announce: Callable[[str], None],
        on_finished: Callable[[], None] | None = None,
    ) -> None:
        self.api = api
        self.target = target
        self.offer = offer
        self._runner = runner
        self._authorized = authorized
        self._selected = selected
        self._choose_folders = choose_folders
        self._submit = submit
        self._show = show_review
        self._on_reviewed = on_reviewed
        self._announce = announce
        self._on_finished = on_finished
        self._active = threading.Event()
        self._started = False
        self._stage = "idle"

    def _allowed(self) -> bool:
        try:
            return (
                self._active.is_set()
                and self.target == self.offer.target
                and self.target.account != "anonymous"
                and bool(self.offer.failed_ids)
                and getattr(self.api, "local_key", None) == self.target.account
                and self._authorized()
            )
        except Exception:  # noqa: BLE001 - an unavailable owner/account is not consent
            return False

    def _is_selected(self) -> bool:
        try:
            return self._allowed() and self._selected()
        except Exception:  # noqa: BLE001 - a destroyed native owner is no longer selected
            return False

    def cancel(self) -> None:
        if self._stage == "done":
            return
        self._active.clear()
        self._stage = "done"
        if self._on_finished is not None:
            self._on_finished()

    def cancel_if_stale(self) -> None:
        if self._started and self._active.is_set() and not self._is_selected():
            self.cancel()

    def _failed(self, _error: BaseException | None = None) -> None:
        if self._is_selected():
            self._announce(_REFUSED)
        self.cancel()

    def _queue(
        self, stage: str, name: str, work: Callable[[], Any], done: Callable[[Any], None]
    ) -> None:
        self._stage = stage

        def arrived(value: Any) -> None:
            if self._stage == stage:
                done(value)

        def failed(error: BaseException) -> None:
            if self._stage == stage:
                self._failed(error)

        try:
            self._submit(name, work, arrived, failed)
        except Exception as error:  # noqa: BLE001 - rejected background lane is a refusal
            failed(error)

    def _fresh(self) -> Readiness | None:
        if not self._allowed():
            return None
        return merge_readiness.load_readiness(
            self.api,
            self.target.repository,
            self.target.number,
            complete_checks=True,
            checks_continue=self._allowed,
        )

    def begin(self, *, explicitly_selected: bool) -> bool:
        """Only the explicit command invokes the owner's local folder chooser."""
        if not explicitly_selected or self._started:
            return False
        self._started = True
        self._active.set()
        if not self._is_selected():
            self.cancel()
            return False
        try:
            folders = self._choose_folders()
        except (OSError, ValueError, RuntimeError):
            self._failed()
            return False
        if folders is None or not self._is_selected():
            self.cancel()
            return False
        root, destination = folders

        def work() -> LocalRepairIntent | None:
            ready = self._fresh()
            if ready is None or not self._allowed():
                return None
            intent = prepare_local_repair(
                self.offer,
                self.target,
                ready,
                self._runner,
                root=root,
                destination=destination,
                explicitly_selected=True,
                authorized=self._allowed(),
            )
            review_text(intent)
            return intent if self._allowed() else None

        self._queue("checking", "Verify local repair setup", work, self._review)
        return True

    def _review(self, intent: LocalRepairIntent | None) -> None:
        if not self._is_selected():
            self.cancel()
            return
        if intent is None:
            self._failed()
            return
        self._stage = "reviewing"
        try:
            continued = self._show(intent)
        except (ValueError, RuntimeError):
            self._failed()
            return
        if not continued or not self._is_selected():
            self.cancel()
            return

        def work() -> bool:
            ready = self._fresh()
            return bool(
                ready is not None
                and self._allowed()
                and repair_intent_is_current(
                    intent,
                    self.offer,
                    self.target,
                    ready,
                    self._runner,
                    explicitly_selected=True,
                    authorized=self._allowed(),
                )
                and self._allowed()
            )

        def done(current: bool) -> None:
            if not self._is_selected():
                self.cancel()
                return
            if not current:
                self._failed()
                return
            self.cancel()
            self._announce(_REVIEWED)
            self._on_reviewed(intent)

        self._queue("rechecking", "Reverify reviewed local repair setup", work, done)
