"""Actual project-runner binding to the existing checkpoint store.

No restoration is performed. Evidence is only valid within this actual runner
and its current model. It cannot resurrect a provider session or grant.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from quill.core.ai.change_set import ApplyReport
from quill.core.ai.checkpoints import CheckpointStore, TurnRecord
from quill.core.ai.project_transcript import TurnLog
from quill.core.ai.restore_identity import DirectRestoreLaunch, TurnAnchor, TurnRestoreEvidence
from quill.core.ai.restore_provenance import ReceiptChain, matches_snapshot


@dataclass
class RestoreEvidenceMixin:
    checkpoints: CheckpointStore = field(init=False, repr=False, compare=False)
    _restore_anchor: TurnAnchor | None = field(default=None, init=False, repr=False)
    _restore_incomplete: bool = field(default=False, init=False, repr=False)
    _restore_chain: ReceiptChain = field(default_factory=ReceiptChain, init=False, repr=False)
    _restore_ticket: object | None = field(default=None, init=False, repr=False)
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
        self._restore_chain = ReceiptChain()
        self._restore_ticket = None

    def _begin_restore_apply(self) -> object | None:
        if self._restore_anchor is None or self._restore_incomplete:
            return None
        if self._restore_ticket is not None:
            self._restore_incomplete = True
            return None
        self._restore_ticket = object()
        return self._restore_ticket

    def _record_restore_apply(self, ticket: object | None, report: ApplyReport) -> bool:
        if ticket is None or ticket is not self._restore_ticket or self._restore_anchor is None:
            return False  # stale or foreign completion has no authority in this turn
        self._restore_ticket = None
        if not report.ok:
            self._restore_incomplete = True
            return False
        self._restore_chain.add(report.provenance)
        if not self._restore_chain.valid:
            self._restore_incomplete = True
        return self._restore_chain.valid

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
        self._restore_ticket = None
        return True

    def _finish_restore_evidence(
        self,
        turn: TurnLog,
        checkpoint: TurnRecord | None,
        *,
        completed: bool,
        capture: TurnRecord | None = None,
    ) -> None:
        anchor = self._restore_anchor
        if anchor is None:
            return
        frontier = self.checkpoints.last_turn()
        captured = capture if capture is not None else checkpoint
        receipts = self._restore_chain.receipts()
        proven = (
            self._restore_ticket is None
            and receipts is not None
            and (
                matches_snapshot(receipts, captured.before, captured.after)
                if captured
                else not receipts
            )
        )
        self._restore_evidence[anchor] = TurnRestoreEvidence(
            anchor,
            checkpoint.checkpoint_id if checkpoint is not None else None,
            closed=True,
            complete=(
                completed
                and not self._restore_incomplete
                and proven
                and self.checkpoints.last_bound_capture_complete
                and (checkpoint is not None or not (turn.written or turn.created or turn.deleted))
            ),
            external_effects=bool(turn.commands or turn.engine_tools),
            frontier_id=frontier.checkpoint_id if frontier is not None else None,
            provenance=receipts if proven and not self._restore_incomplete else None,
        )
        self._restore_anchor = None
        self._restore_ticket = None
