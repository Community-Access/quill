"""Read-only Plan First and explicit reviewed execution (#2613, #2539).

Design informed by VS Code, OpenCode and Blind Pilot; implementation is native
QUILL. The plan is text, not a tool grant. Planning never exposes write or
vendor tools; a reviewed start creates a fresh supervised task.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from uuid import uuid4

from quill.core.ai.permissions import (
    Decision,
    PermissionBroker,
    PermissionCategory,
    PermissionRequest,
    PermissionResult,
)

PLAN_READS = frozenset({
    PermissionCategory.READ_SELECTION,
    PermissionCategory.READ_DOCUMENT,
    PermissionCategory.READ_WORKSPACE,
})
DOCUMENT_PLAN_TOOLS = ("read_outline", "read_section", "read_document", "read_selection")
PROJECT_PLAN_TOOLS = frozenset({
    "project.list",
    "project.read",
    "project.search",
    "project.outline",
    "project.git_status",
    "project.plan",
})
PLAN_INSTRUCTIONS = (
    "Plan first. Read and search only. Do not edit, run commands, or access vendor tools. "
    "Finish with a heading and numbered, specific plan steps. The person must review the "
    "plan before any separate execution."
)


class PlanningBroker(PermissionBroker):
    """Tighten the existing profile, never widening even an explicit deny."""

    def __init__(self, underlying: PermissionBroker) -> None:
        super().__init__(underlying.profile)
        self.underlying = underlying

    def resolve(self, request: PermissionRequest) -> PermissionResult:
        if request.category not in PLAN_READS:
            return PermissionResult(
                Decision.DENY, request.category, "Plan First permits only read and search."
            )
        return self.underlying.resolve(request)


class PlanChoice(StrEnum):
    APPROVE_START = "approve_start"
    APPROVE_DONT_START = "approve_dont_start"
    KEEP_PLANNING = "keep_planning"
    ANSWER_LATER = "answer_later"


@dataclass(frozen=True, slots=True)
class PlanSnapshot:
    id: str
    instruction: str
    text: str
    revision: int = 0


@dataclass(frozen=True, slots=True)
class ApprovedPlan:
    snapshot: PlanSnapshot


class PlanFirst:
    """One runner's review state. No token is valid across runners or revisions."""

    def __init__(self) -> None:
        self.instruction: str | None = None
        self.review: PlanSnapshot | None = None
        self._approved: ApprovedPlan | None = None

    def begin(self, instruction: str) -> None:
        if self.instruction is not None:
            raise RuntimeError("A planning turn is already active.")
        if not instruction.strip():
            raise ValueError("A planning instruction is required.")
        self.instruction = instruction
        self.review = None
        self._approved = None

    def settle(self, *, completed: bool, text: str) -> PlanSnapshot | None:
        if self.instruction is None:
            return None
        instruction, self.instruction = self.instruction, None
        if not completed or not text.strip():
            return None
        # Preserve the actual agent prose; normalize only the review document
        # structure if the engine returned ordinary unnumbered prose.
        if not re.search(r"(?m)^\s*\d+[.)]\s+\S", text):
            text = "1. " + text.strip()
        if not re.search(r"(?m)^#\s+\S", text):
            text = "# Proposed plan\n\n" + text
        self.review = PlanSnapshot(uuid4().hex, instruction, text)
        return self.review

    def edit(self, snapshot: PlanSnapshot, text: str) -> PlanSnapshot:
        if self.review is not snapshot or not text.strip():
            raise ValueError("The plan review is stale or empty.")
        self._approved = None
        self.review = PlanSnapshot(snapshot.id, snapshot.instruction, text, snapshot.revision + 1)
        return self.review

    def decide(
        self, snapshot: PlanSnapshot, choice: PlanChoice, *, confirmed: bool = False
    ) -> ApprovedPlan | None:
        if self.review is not snapshot:
            raise ValueError("The plan review is stale.")
        if not confirmed or choice is PlanChoice.ANSWER_LATER:
            return None
        self._approved = None
        if choice is PlanChoice.APPROVE_START:
            self._approved = ApprovedPlan(snapshot)
            return self._approved
        # The text remains available to the caller for review or another
        # read-only planning turn. No execution token exists.
        return None

    def consume(self, approved: ApprovedPlan) -> str:
        if self._approved is not approved or self.review is not approved.snapshot:
            raise ValueError("No current explicitly approved plan to start.")
        self._approved = None
        snapshot = approved.snapshot
        self.review = None  # consumed review cannot be approved again
        return (
            f"{snapshot.instruction}\n\n"
            "The person explicitly approved this exact reviewed plan. "
            "Normal permission rules still apply to every action:\n\n"
            f"{snapshot.text}"
        )

    def cancel(self) -> None:
        self.instruction = None
        self.review = None
        self._approved = None
