"""Restore to Before Turn: verified read-only readiness, never execution.

A file-only candidate is insufficient to safely restore both files and the
conversation. Actual restoration needs a durable conversation transaction,
exclusive mutation lease and recoverable file/index journal. This module
doesn't write, undo, reset a model or imply that external effects can be undone.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from quill.core.ai.checkpoint_preview import RestorePreview
from quill.core.ai.checkpoints import CheckpointReadView, CheckpointStore
from quill.core.ai.conversation_model import (
    Change,
    ConversationModel,
    Record,
    RecordState,
    Session,
    SessionState,
    Turn,
)
from quill.core.ai.restore_identity import TurnAnchor, TurnRestoreEvidence, turn_anchor
from quill.core.ai.restore_provenance import matches_snapshot
from quill.core.error_codes import CodedError

_UUID = re.compile(r"[0-9a-f]{32}\Z")
_HASH = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True, slots=True)
class RestoreReadiness:
    ok: bool
    reason: str
    target: TurnAnchor
    removed_turns: tuple[TurnAnchor, ...] = ()
    files: RestorePreview | None = None
    model_digest: str = ""
    checkpoint_digest: str = ""
    evidence_digest: str = ""

    @property
    def can_execute(self) -> bool:
        return False


@dataclass(frozen=True, slots=True)
class RestoreModelSnapshot:
    """Owner-captured immutable values for a read-only worker, never live UI state."""

    session: Session
    turns: tuple[Turn, ...]
    records: tuple[Record, ...]
    changes: Mapping[str, Change | None]

    @classmethod
    def capture(cls, model: ConversationModel) -> RestoreModelSnapshot:
        turns = model.turns
        if len(turns) > 100 or sum(len(turn.records) for turn in turns) > 10_000:
            raise ValueError("The conversation is too large for a bounded restore review.")
        records = model.records
        if (
            sum(
                len(row.full_text)
                + len(row.summary)
                + len(row.speech_text)
                + len(row.braille_text)
                + len(row.classic_text or "")
                for row in records
            )
            > 2_000_000
        ):
            raise ValueError("The conversation text is too large for a bounded restore review.")
        return cls(
            model.session,
            turns,
            records,
            MappingProxyType({record.id: model.change_for(record.id) for record in records}),
        )

    def change_for(self, record_id: str) -> Change | None:
        return self.changes.get(record_id)


def _fingerprint(model: ConversationModel | RestoreModelSnapshot) -> str:
    facts = (
        model.session,
        model.turns,
        tuple((r.id, model.change_for(r.id)) for r in model.records),
    )
    return hashlib.sha256(repr(facts).encode("utf-8")).hexdigest()


def preview_project_restore(
    model: ConversationModel | RestoreModelSnapshot,
    store: CheckpointStore | CheckpointReadView,
    evidence: Iterable[TurnRestoreEvidence],
    target: TurnAnchor,
    *,
    task_idle: bool = False,
) -> RestoreReadiness:
    """Cross-check exact model suffix identities against actual retained checkpoints."""

    def blocked(reason: str) -> RestoreReadiness:
        return RestoreReadiness(False, reason, target)

    if (
        not task_idle
        or model.session.state
        in (
            SessionState.WORKING,
            SessionState.NEEDS_YOU,
            SessionState.AT_LIMIT,
        )
        or any(record.state is RecordState.PENDING for record in model.records)
    ):
        return blocked("Stop or settle the current task and every pending decision first.")
    if target.session_id != model.session.id:
        return blocked("The selected turn belongs to another conversation.")
    turns = [(turn, turn_anchor(model, turn)) for turn in model.turns if turn.number > 0]
    start = next((i for i, (_, anchor) in enumerate(turns) if anchor == target), None)
    if start is None:
        return blocked("That conversation turn is no longer available.")
    selected = turns[start:]
    supplied = tuple(evidence)
    by_anchor = {item.anchor: item for item in supplied}
    all_ids = [item.checkpoint_id for item in supplied if item.checkpoint_id is not None]
    if (
        len(set(all_ids)) != len(all_ids)
        or len(by_anchor) != len(supplied)
        or any(item.anchor.session_id != model.session.id for item in supplied)
    ):
        return blocked("Turn evidence is ambiguous or from another session.")

    suffix: list[TurnAnchor] = []
    ids: list[str] = []
    last: TurnRestoreEvidence | None = None
    for turn, anchor in selected:
        if anchor is None:
            return blocked("A turn lacks an exact user-instruction identity.")
        item = by_anchor.get(anchor)
        if item is None or not item.closed:
            return blocked("A selected turn has no complete, closed checkpoint evidence.")
        if item.provenance is None:
            return blocked(
                "Accepted transaction provenance is missing or conflicting. No restore is safe."
            )
        if not item.complete:
            return blocked("A selected turn has no complete, closed checkpoint evidence.")
        if item.external_effects:
            return blocked(
                "A selected turn ran commands or vendor tools; external effects cannot be undone."
            )
        if item.checkpoint_id is not None:
            if _UUID.fullmatch(item.checkpoint_id) is None or item.checkpoint_id in ids:
                return blocked("A selected checkpoint identity is invalid or reused.")
            ids.append(item.checkpoint_id)
        elif any(r.before != r.after for r in item.provenance) or any(
            (change := model.change_for(record.id)) is not None
            and (change.accepted is True or any(change.accepted_hunks))
            for record in turn.records
        ):
            return blocked("An accepted change has no exact retained file checkpoint.")
        suffix.append(anchor)
        last = item
    if last is None:
        return blocked("No complete selected turn.")
    try:
        records = store.review_records()
    except (CodedError, OSError, ValueError, TypeError, RuntimeError):
        return blocked("The exact retained checkpoint index cannot be read safely.")
    checkpoint_digest = hashlib.sha256(repr(records).encode("utf-8")).hexdigest()
    evidence_digest = hashlib.sha256(repr(supplied).encode("utf-8")).hexdigest()
    current_frontier = records[-1].checkpoint_id if records else None
    if current_frontier == "" or last.frontier_id != current_frontier:
        return blocked("The project checkpoint history changed after this conversation.")
    if not ids:
        return RestoreReadiness(
            True,
            "No file changes are evidenced. Conversation restore is not yet executable.",
            target,
            tuple(suffix),
            model_digest=_fingerprint(model),
            checkpoint_digest=checkpoint_digest,
            evidence_digest=evidence_digest,
        )
    chosen = records[-len(ids) :]
    if tuple(record.checkpoint_id for record in chosen) != tuple(ids):
        return blocked("A required checkpoint expired, was replaced, or belongs to another task.")
    expected = {item.checkpoint_id: item.anchor for item in supplied if item.checkpoint_id in ids}
    for record in chosen:
        anchor = expected[record.checkpoint_id]
        if not matches_snapshot(by_anchor[anchor].provenance, record.before, record.after):
            return blocked("A checkpoint includes changes not evidenced by accepted transactions.")
        if (
            record.session_id != anchor.session_id
            or record.instruction_record_id != anchor.instruction_record_id
            or not record.closed
            or not record.complete
            or not record.after_complete
            or any(
                _HASH.fullmatch(mark) is None
                for mark in (*record.before.values(), *record.after.values())
            )
        ):
            return blocked("An exact checkpoint is incomplete, opaque, unbound or still open.")
    preview = store.preview_files_before(chosen[0].number)
    if not preview.ok or preview.turn_numbers != tuple(record.number for record in chosen):
        return blocked(preview.sentence)
    try:
        if store.review_records() != records:
            return blocked("The checkpoint index changed during the read-only review.")
    except (CodedError, OSError, ValueError, TypeError, RuntimeError):
        return blocked("The checkpoint index could not be rechecked.")
    return RestoreReadiness(
        True,
        "Read-only file preview verified. No restore action is available yet.",
        target,
        tuple(suffix),
        preview,
        _fingerprint(model),
        checkpoint_digest,
        evidence_digest,
    )


def revalidate_preview(
    reviewed: RestoreReadiness,
    model: ConversationModel | RestoreModelSnapshot,
    store: CheckpointStore | CheckpointReadView,
    evidence: Iterable[TurnRestoreEvidence],
    *,
    task_idle: bool = False,
    confirmed: bool = False,
) -> bool:
    """Acknowledge a current read-only preview, never authorize any restore."""
    return (
        confirmed
        and reviewed.ok
        and reviewed
        == preview_project_restore(model, store, evidence, reviewed.target, task_idle=task_idle)
    )


def document_restore_unavailable() -> str:
    return (
        "Document Undo has no durable session/turn checkpoint identity; Restore is not available."
    )
