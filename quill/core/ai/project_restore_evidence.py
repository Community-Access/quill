"""Actual project-runner binding to the existing checkpoint store.

No restoration is performed. Evidence is only valid within this actual runner
and its current model. It cannot resurrect a provider session or grant.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from quill.core.ai.checkpoints import CheckpointStore, TurnRecord
from quill.core.ai.project_transcript import TurnLog
from quill.core.ai.restore_identity import DirectRestoreLaunch, TurnAnchor, TurnRestoreEvidence


@dataclass
class RestoreEvidenceMixin:
    checkpoints: CheckpointStore = field(init=False, repr=False, compare=False)
    _restore_anchor: TurnAnchor | None = field(default=None, init=False, repr=False)
    _restore_incomplete: bool = field(default=False, init=False, repr=False)
    _restore_evidence: dict[TurnAnchor, TurnRestoreEvidence] = field(
        default_factory=dict, init=False, repr=False
    )

    @property
    def restore_evidence(self) -> tuple[TurnRestoreEvidence, ...]:
        return tuple(self._restore_evidence.values())

    def direct_restore_anchor(
        self, launch: DirectRestoreLaunch, instruction: str, *, coach: bool
    ) -> TurnAnchor | None:
        """Only an actual ordinary single-stage route may bind readiness."""
        requires_plan = getattr(self, "requires_initial_plan", None)
        if coach or not callable(requires_plan) or requires_plan(coach=coach) is not False:
            return None
        return launch.anchor_for(instruction)

    def _check_restore_launch(
        self,
        anchor: TurnAnchor | None,
        *,
        planning: bool,
        coach: bool | None,
        reviewed_context: object,
        tools: object,
    ) -> None:
        if anchor is None:
            return
        requires_plan = getattr(self, "requires_initial_plan", None)
        coaching = getattr(self, "coach", False) if coach is None else coach
        if (
            planning
            or coaching
            or reviewed_context is not None
            or tools is not None
            or not callable(requires_plan)
            or requires_plan(coach=coach) is not False
            or getattr(self, "_supervised_before_plan", None) is not None
        ):
            raise ValueError("Restore evidence requires a direct ordinary task.")

    def _bind_restore_anchor(self, anchor: TurnAnchor | None) -> None:
        if self._restore_anchor is not None:
            raise RuntimeError("The preceding restore-bound turn has not settled.")
        if anchor is not None:
            if anchor in self._restore_evidence:
                raise ValueError("This conversation turn already ran.")
            self.checkpoints.bind_turn(anchor)
        self._restore_anchor = anchor
        self._restore_incomplete = False

    def invalidate_restore_evidence(self, anchor: TurnAnchor) -> None:
        """A compound stage cannot be represented by its first instruction alone."""
        if self._restore_anchor == anchor:
            self._restore_incomplete = True
        evidence = self._restore_evidence.get(anchor)
        if evidence is not None:
            self._restore_evidence[anchor] = replace(evidence, complete=False)

    def abandon_restore_launch(self, anchor: TurnAnchor) -> bool:
        """A failed initialization must not leave an unopened capture bound."""
        if self._restore_anchor != anchor:
            return False
        self._restore_incomplete = True
        if not self.checkpoints.abandon_unopened_binding(anchor):
            # An open capture is preserved; never erase its evidence or call undo.
            return False
        self._restore_evidence[anchor] = TurnRestoreEvidence(
            anchor, None, closed=False, complete=False
        )
        self._restore_anchor = None
        return True

    def _finish_restore_evidence(
        self, turn: TurnLog, checkpoint: TurnRecord | None, *, completed: bool
    ) -> None:
        anchor = self._restore_anchor
        if anchor is None:
            return
        frontier = self.checkpoints.last_turn()
        self._restore_evidence[anchor] = TurnRestoreEvidence(
            anchor,
            checkpoint.checkpoint_id if checkpoint is not None else None,
            closed=True,
            complete=(
                completed
                and not self._restore_incomplete
                and self.checkpoints.last_bound_capture_complete
                and (checkpoint is not None or not (turn.written or turn.created or turn.deleted))
            ),
            external_effects=bool(turn.commands or turn.engine_tools),
            frontier_id=frontier.checkpoint_id if frontier is not None else None,
        )
        self._restore_anchor = None
