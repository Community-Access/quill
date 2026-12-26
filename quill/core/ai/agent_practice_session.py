"""One deterministic sample-only practice session using actual conversation and diff models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from quill.core.ai.agent_looks import LookId
from quill.core.ai.agent_practice import PRACTICE_INSTRUCTION, PracticeTutorial, tutorial_for
from quill.core.ai.conversation_model import (
    Change,
    ConversationModel,
    RecordKind,
    RecordState,
    Session,
    SessionState,
)
from quill.core.ai.diff_review import DiffHunk, DiffReview, build_diff_review

_SAMPLE_LABEL = "Practice newsletter (in memory)"


class PracticeState(StrEnum):
    READY = "ready"
    RESULT = "result"
    REVIEW = "review"
    PAUSED = "paused"
    COMPLETE = "complete"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class PracticeReview:
    record_id: str
    hunks: tuple[DiffHunk, ...]
    decisions: tuple[bool | None, ...]
    currently_applied: frozenset[int] = frozenset()


class AgentPracticeSession:
    def __init__(self, look: LookId) -> None:
        self.tutorial: PracticeTutorial = tutorial_for(look)
        self.model = ConversationModel(
            Session(
                title=self.tutorial.title,
                folder_or_document=_SAMPLE_LABEL,
                engine="Practice (offline)",
            )
        )
        self.state = PracticeState.READY
        self._resume_state = PracticeState.READY
        self._document = self.tutorial.sample_document
        self._proposal: DiffReview | None = None
        self._record_id: str | None = None
        self._decisions: list[bool | None] = []
        self._accepted: list[int] = []
        self._opened_review = False
        self.model.append(
            RecordKind.NOTE,
            "Practice only. This is a synthetic newsletter. No real document, file, "
            "settings or agent account can be changed.",
        )

    @property
    def document(self) -> str:
        return self._document

    @property
    def record_id(self) -> str | None:
        return self._record_id

    @property
    def can_undo(self) -> bool:
        return self.state == PracticeState.COMPLETE and bool(self._accepted)

    @property
    def review_snapshot(self) -> PracticeReview | None:
        if (
            self.state == PracticeState.CLOSED
            or not self._opened_review
            or self._record_id is None
            or self._proposal is None
        ):
            return None
        return PracticeReview(
            self._record_id,
            tuple(self._proposal.hunks),
            tuple(self._decisions),
            frozenset(self._accepted),
        )

    @property
    def tip(self) -> str:
        if self.state == PracticeState.PAUSED:
            return "Practice paused. Resume or close."
        if self.state == PracticeState.CLOSED:
            return "Practice closed. Sample changes have been discarded."
        if self.state == PracticeState.COMPLETE:
            return "Practice complete. Review the sample, undo a sample edit, or close."
        if self.state == PracticeState.READY:
            return self.tutorial.steps[0].tip
        if self.state == PracticeState.RESULT:
            return self.tutorial.steps[2].tip
        pending = next((i for i, decision in enumerate(self._decisions) if decision is None), None)
        return (
            self.tutorial.steps[3 + pending].tip
            if pending is not None
            else "Review the completed decisions."
        )

    def submit(self, instruction: str) -> bool:
        if (
            self.state != PracticeState.READY
            or instruction.strip().casefold() != PRACTICE_INSTRUCTION.casefold()
        ):
            return False
        proposed = self._document.replace("### Community news", "## Community news", 1).replace(
            "#### Coming events", "## Coming events", 1
        )
        review = build_diff_review(self._document, proposed)
        if len(review.hunks) != 2:
            raise RuntimeError("The practice sample must have exactly two reviewable changes.")
        self._proposal = review
        self._decisions = [None] * len(review.hunks)
        self.state = PracticeState.RESULT
        self.model.start_turn(PRACTICE_INSTRUCTION, classic_text=PRACTICE_INSTRUCTION)
        self.model.set_state(SessionState.WORKING)
        self.model.append(
            RecordKind.ANSWER,
            "I found two headings in the practice newsletter. I propose changing "
            "Community news and Coming events to level 2. Nothing has been applied. "
            "Review each suggestion and decide which to take.",
            speaker="Practice",
        )
        record = self.model.append(
            RecordKind.FILE_CHANGE,
            f"{_SAMPLE_LABEL}, two proposed heading changes, not yet applied.",
            state=RecordState.PENDING,
            change=Change(_SAMPLE_LABEL, "edit", tuple(review.hunks)),
        )
        self._record_id = record.id
        self.model.set_state(SessionState.NEEDS_YOU)
        return True

    def review(self, record_id: str) -> PracticeReview | None:
        if (
            self.state not in (PracticeState.RESULT, PracticeState.REVIEW)
            or record_id != self._record_id
            or self._proposal is None
            or self.model.record(record_id).state != RecordState.PENDING
        ):
            return None
        self.state = PracticeState.REVIEW
        self._opened_review = True
        return self.review_snapshot

    def decide(self, record_id: str, index: int, *, accepted: bool) -> bool:
        proposal = self._proposal
        if (
            self.state != PracticeState.REVIEW
            or record_id != self._record_id
            or proposal is None
            or type(index) is not int
            or type(accepted) is not bool
            or not 0 <= index < len(self._decisions)
            or self._decisions[index] is not None
            or self.model.record(record_id).state != RecordState.PENDING
        ):
            return False
        self._decisions[index] = accepted
        if accepted:
            self._accepted.append(index)
            self._document = proposal.apply(set(self._accepted))
        verb = "Accepted and applied" if accepted else "Rejected"
        self.model.append(
            RecordKind.NOTE,
            f"{verb} sample change {index + 1}: {proposal.hunks[index].describe()}.",
            state=RecordState.DONE if accepted else RecordState.DECLINED,
        )
        if all(d is not None for d in self._decisions):
            decisions = tuple(d is True for d in self._decisions)
            self.state = PracticeState.COMPLETE
            self.model.set_changes(
                record_id,
                Change(_SAMPLE_LABEL, "edit", tuple(proposal.hunks), any(decisions), decisions),
            )
            self.model.resolve_request(record_id, accepted=any(decisions))
            self.model.append(
                RecordKind.ANSWER,
                f"Practice complete. {sum(decisions)} of {len(decisions)} heading changes "
                "applied to the sample only. All real documents are untouched.",
                speaker="Practice",
            )
            self.model.finish("done")
        return True

    def undo(self) -> bool:
        if not self.can_undo or self._proposal is None:
            return False
        before = self._document
        index = self._accepted.pop()
        self._document = self._proposal.apply(set(self._accepted))
        reverse = build_diff_review(before, self._document)
        self.model.append(
            RecordKind.FILE_CHANGE,
            f"Undid sample change {index + 1}. No real document changed.",
            change=Change(
                _SAMPLE_LABEL,
                "edit",
                tuple(reverse.hunks),
                True,
                tuple(True for _ in reverse.hunks),
            ),
        )
        self.model.append(
            RecordKind.ANSWER,
            f"Sample edit undone. {len(self._accepted)} accepted heading changes remain "
            "in the sample. No real document changed.",
            speaker="Practice",
        )
        return True

    def pause(self) -> bool:
        if self.state not in (PracticeState.READY, PracticeState.RESULT, PracticeState.REVIEW):
            return False
        self._resume_state = self.state
        self.state = PracticeState.PAUSED
        self.model.append(RecordKind.NOTE, "Practice paused. No sample changes will occur.")
        self.model.set_state(SessionState.IDLE)
        return True

    def resume(self) -> bool:
        if self.state != PracticeState.PAUSED:
            return False
        self.state = self._resume_state
        self.model.set_state(
            SessionState.IDLE if self.state == PracticeState.READY else SessionState.NEEDS_YOU
        )
        self.model.append(RecordKind.NOTE, "Practice resumed.")
        return True

    def close(self) -> None:
        if self.state == PracticeState.CLOSED:
            return
        self.state = PracticeState.CLOSED
        self._document = self.tutorial.sample_document
        self._accepted.clear()
        if self._record_id is not None and self._proposal is not None:
            if self.model.record(self._record_id).state == RecordState.PENDING:
                choices = tuple(d is True for d in self._decisions)
                self.model.set_changes(
                    self._record_id,
                    Change(
                        _SAMPLE_LABEL, "edit", tuple(self._proposal.hunks), any(choices), choices
                    ),
                )
                self.model.resolve_request(self._record_id, accepted=any(choices))
        self.model.append(RecordKind.NOTE, "Practice closed. All sample changes were discarded.")
        self.model.finish("stopped")
