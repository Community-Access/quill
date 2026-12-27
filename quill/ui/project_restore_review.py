"""Read-only readiness review of one stable selected record; no restore execution."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.core.ai import agent_release_scope
from quill.core.ai.checkpoints import CheckpointReadView
from quill.core.ai.conversation_model import RecordState
from quill.core.ai.project import scrub
from quill.core.ai.restore_identity import TurnAnchor, TurnRestoreEvidence, turn_anchor
from quill.core.ai.restore_readiness import (
    RestoreModelSnapshot,
    RestoreReadiness,
    preview_project_restore,
)
from quill.core.error_codes import CodedError
from quill.ui.agent_presenting_output import presenting


@dataclass(frozen=True, slots=True)
class RestoreReviewRequest:
    """Only immutable model/evidence/read-view values enter the file worker."""

    snapshot: RestoreModelSnapshot
    source: CheckpointReadView
    evidence: tuple[TurnRestoreEvidence, ...]
    target: TurnAnchor

    def verify(self) -> RestoreReadiness:
        return preview_project_restore(
            self.snapshot, self.source, self.evidence, self.target, task_idle=True
        )


def _eligible(window: Any, selected: Callable[[], bool]) -> bool:
    if (
        not window
        or window.IsBeingDeleted()
        or not window.IsActive()
        or presenting(window)
        or window._running
        or window._plan_review_waiting()
        or window._held
        or not selected()
    ):
        return False
    runner = window._runner
    current = window._project_hooks.current_project
    return bool(runner is not None and callable(current) and current() is runner.project)


def _describe(result: RestoreReadiness) -> str:
    lines = [
        "Read-only Restore Readiness. No files or conversation have been changed.",
        result.reason,
    ]
    if result.ok:
        lines.append(f"Verified conversation suffix: {len(result.removed_turns)} turn(s).")
        if result.files is not None:
            for item in result.files.candidates:
                action = (
                    "Remove a file created by the task"
                    if item.before is None
                    else "Recreate a deleted file"
                    if item.after is None
                    else "Restore earlier file contents"
                )
                lines.append(f"{action}: {scrub(item.path)}")
        lines.append("This evidence is from the completed scan; it is not an authorization.")
    lines.append("Restore is not available. Close this read-only review to return.")
    return "\n\n".join(lines)


def begin_restore_review(
    window: Any,
    identity: str,
    selected: Callable[[], bool],
    *,
    submit: Callable[..., Any],
    post: Callable[..., Any],
    show: Callable[[str], None],
) -> None:
    """Capture on the owner thread, verify on a read-only worker, recheck on return."""
    announce = window._hooks.announce
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE):
        announce("Restore is not available in this release. Nothing was changed.")
        return
    if getattr(window, "_restore_review_pending", None) is not None:
        announce("A restore readiness review is already checking files.")
        return
    if not _eligible(window, selected):
        announce("Choose a completed turn in the current idle project outside Presenting.")
        return
    runner = window._runner
    owner = getattr(window, "_runtime_owner", None)
    owner_key = getattr(window, "_runtime_key", "")
    model = window._model
    try:
        row = model.record(identity)
        turn = next(turn for turn in model.turns if turn.number == row.turn)
        target = turn_anchor(model, turn)
        if target is None or row.state is not RecordState.DONE:
            raise ValueError("Choose a completed instruction turn.")
        request = RestoreReviewRequest(
            RestoreModelSnapshot.capture(model),
            runner.checkpoints.read_view(),
            runner.restore_evidence,
            target,
        )
    except (CodedError, KeyError, StopIteration, ValueError, RuntimeError, OSError):
        announce("The selected turn has no settled checkpoint review.")
        return
    token = object()
    window._restore_review_pending = token

    def current() -> bool:
        return bool(
            _eligible(window, selected)
            and window._runner is runner
            and window._model is model
            and getattr(window, "_runtime_owner", None) is owner
            and getattr(window, "_runtime_key", "") == owner_key
            and RestoreModelSnapshot.capture(model) == request.snapshot
            and runner.restore_evidence == request.evidence
            and runner.checkpoints.read_view() == request.source
        )

    def arrived(result: RestoreReadiness | None) -> None:
        if not window or window.IsBeingDeleted():
            return
        if getattr(window, "_restore_review_pending", None) is not token:
            return
        try:
            valid = current()
        except (CodedError, ValueError, RuntimeError, OSError):
            valid = False
        finally:
            window._restore_review_pending = None
        if not valid:
            # Never interrupt a task, another look, or a changed project.
            return
        if result is None or result.target != request.target:
            announce("The checkpoint readiness scan could not finish safely.")
            return
        show(_describe(result))

    try:
        submit(
            "quill-restore-readiness",
            lambda **_kwargs: request.verify(),
            on_success=lambda _name, result: post(arrived, result),
            on_failure=lambda _name, _error: post(arrived, None),
        )
    except Exception:  # noqa: BLE001 - a failed submission never authorizes a review
        window._restore_review_pending = None
        announce("The read-only readiness scan could not start.")
