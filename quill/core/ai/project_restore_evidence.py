"""Actual project-runner binding to the existing checkpoint store.

No restoration is performed. Evidence is only valid within this actual runner
and its current model. It cannot resurrect a provider session or grant.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from quill.core.ai.checkpoints import CheckpointStore, TurnRecord
from quill.core.ai.project_transcript import TurnLog
from quill.core.ai.restore_identity import TurnAnchor, TurnRestoreEvidence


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

    def _bind_restore_anchor(self, anchor: TurnAnchor | None) -> None:
        if self._restore_anchor is not None:
            raise RuntimeError("The preceding restore-bound turn has not settled.")
        if anchor is not None:
            if anchor in self._restore_evidence:
                raise ValueError("This conversation turn already ran.")
            self.checkpoints.bind_turn(anchor)
        self._restore_anchor = anchor
        self._restore_incomplete = False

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
