"""Shared Plan First runner orchestration, independent of editor/project UI."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from quill.core.ai.plan_first import ApprovedPlan, PlanFirst
from quill.core.ai.project_store import (
    find_instruction_files,
    instruction_choice,
    instructions_text,
)

if TYPE_CHECKING:
    from quill.core.ai.document_task import DocumentTaskOutcome
    from quill.core.ai.family_tools import FamilyToolRegistry
    from quill.core.ai.harness import HarnessResult, ToolSession
    from quill.core.ai.project_context_draft import PreparedProjectContext
    from quill.core.ai.project_transcript import TurnLog


class PlanRunnerMixin:
    plan_first: PlanFirst
    _registry: FamilyToolRegistry | None
    _planning: bool
    supervised: bool
    _supervised_before_plan: bool | None

    def start(
        self, instruction: str, context_text: str = "", *, planning: bool = False
    ) -> ToolSession:
        raise NotImplementedError

    def _start_plan_execution(self, prompt: str, context_text: str) -> ToolSession:
        return self.start(prompt, context_text)

    def start_plan(self, instruction: str, context_text: str = "") -> ToolSession:
        """A distinct read-only stage; never starts the approved task."""
        return self._begin_plan(
            instruction, lambda: self.start(instruction, context_text, planning=True)
        )

    def _begin_plan(self, instruction: str, launch: Callable[[], ToolSession]) -> ToolSession:
        if self._registry is not None and not self._registry.guard.closed:
            raise RuntimeError("Finish or stop the current task first.")
        self.plan_first.begin(instruction)
        try:
            return launch()
        except Exception:
            self._planning = False
            self.plan_first.cancel()
            raise

    def start_approved_plan(self, approved: ApprovedPlan, context_text: str = "") -> ToolSession:
        if self._registry is not None and not self._registry.guard.closed:
            raise RuntimeError("The planning turn is still active.")
        prompt = self.plan_first.consume(approved)
        original = self.supervised
        self._supervised_before_plan = original
        self.supervised = True
        try:
            return self._start_plan_execution(prompt, context_text)
        except Exception:
            self.supervised = original
            self._supervised_before_plan = None
            raise

    def _restore_supervised_policy(self) -> None:
        if self._supervised_before_plan is not None:
            self.supervised = self._supervised_before_plan
            self._supervised_before_plan = None

    def abandon_plan_after_worker_failure(self) -> None:
        """Fail closed when a worker errors without reaching runner.finish."""
        if self._registry is not None:
            self._registry.stop()
        self.plan_first.cancel()
        self._planning = False
        if self._supervised_before_plan is not None:
            self.supervised = self._supervised_before_plan
            self._supervised_before_plan = None


class ProjectContextPlanMixin(PlanRunnerMixin):
    """A reviewed attachment belongs only to this particular planning request."""

    _used_context_ids: set[str]
    project: Any
    data_dir: Any
    git_reader: Any
    turns: list[TurnLog]
    loaded_notes: list[Any]
    loaded_earlier_turns: int

    def _context(self) -> str:
        parts = [f"Project: {self.project.name}, at {self.project.root}."]
        if self.git_reader is not None:
            try:
                branch = self.git_reader().splitlines()[0]
                parts.append(branch)
            except Exception:  # noqa: BLE001 - git is a help, never a blocker
                pass
        sent: list[Any] = []
        if instruction_choice(self.data_dir, self.project) == "yes":
            notes = instructions_text(self.project, find_instruction_files(self.project), sent)
            if notes:
                parts.append(notes)
        earlier = [line for turn in self.turns[:-1] for line in turn.context_lines()]
        if earlier:
            text = "\n".join(earlier)
            parts.append("Earlier in this task:\n" + text[-8000:])
        # What this turn was actually given, for What Shapes the AI (#2538).
        self.loaded_notes = sent
        self.loaded_earlier_turns = len(self.turns) - 1 if earlier else 0
        return "\n\n".join(parts)

    def _take_reviewed_context(
        self, context: PreparedProjectContext | None, project_key: str
    ) -> None:
        if context is None:
            return
        if context.project_key != project_key:
            raise ValueError("The reviewed attachment belongs to a different project.")
        if context.request_id in self._used_context_ids:
            raise ValueError("This attachment review was used. Preview it again before sending.")
        self._used_context_ids.add(context.request_id)

    @staticmethod
    def _request_context(base: str, reviewed: PreparedProjectContext | None) -> str:
        """Append the exact preview only to this request, never an instruction."""
        if reviewed is None:
            return base
        return base + "\n\n--- Reviewed attached project context ---\n" + reviewed.preview.text

    def start(
        self,
        instruction: str,
        context_text: str = "",
        *,
        planning: bool = False,
        reviewed_context: PreparedProjectContext | None = None,
    ) -> ToolSession:
        raise NotImplementedError

    def start_plan(
        self,
        instruction: str,
        context_text: str = "",
        *,
        reviewed_context: PreparedProjectContext | None = None,
    ) -> ToolSession:
        return self._begin_plan(
            instruction,
            lambda: self.start(
                instruction, context_text, planning=True, reviewed_context=reviewed_context
            ),
        )


class ProjectPlanRunnerMixin(ProjectContextPlanMixin):
    """The optional repeatable stage and first ordinary task share one consent path."""

    review_initial_plan: bool
    _initial_plan_started: bool
    coach: bool

    @property
    def planning_active(self) -> bool:
        """The host must park at a real planning boundary, not a checkbox guess."""
        return self._planning

    def requires_initial_plan(self, *, coach: bool | None = None) -> bool:
        """A non-Coach first turn cannot bypass the task's configured review gate."""
        coaching = self.coach if coach is None else coach
        return (
            self.review_initial_plan
            and not coaching
            and not self._initial_plan_started
            and self._supervised_before_plan is None
        )


def settle_project_plan(
    controller: PlanFirst,
    turn: TurnLog,
    result: HarnessResult,
    registry: FamilyToolRegistry | None,
    *,
    pending: bool,
) -> bool:
    """Use actual recorded steps and the final explanation; do not infer an edit."""
    final = result.final_text.strip()
    plan = "\n".join(f"{index}. {step}" for index, step in enumerate(turn.plan, 1))
    if plan and final:
        plan = f"# Proposed plan\n\n{plan}\n\n## Notes\n\n{final}"
    snapshot = controller.settle(
        completed=result.status == "completed"
        and not pending
        and registry is not None
        and not any(call.mutating and call.ok for call in registry.calls),
        text=plan or final,
    )
    turn.answer = snapshot.text if snapshot is not None else ""
    turn.result = (
        "Plan ready for review. No execution started." if snapshot else "Planning stopped."
    )
    return snapshot is not None


def finish_project_planning(
    controller: PlanFirst,
    turn: TurnLog,
    result: HarnessResult,
    registry: FamilyToolRegistry | None,
    *,
    pending: bool,
) -> DocumentTaskOutcome:
    """Close a read-only stage and never issue a review for a stopped/failed turn."""
    from quill.core.ai.document_task import DocumentTaskOutcome
    from quill.core.ai.failure_record import remember_settled
    from quill.core.ai.task_failures import settle

    if registry is None:
        controller.cancel()
        return DocumentTaskOutcome("error", "No planning session was started.")
    stopped = registry.guard.closed
    registry.end_turn()
    if stopped:
        result = replace(result, status="stopped")
    settled = settle(
        result.status,
        result.error,
        result.error_code,
        result.final_text or "\n".join(turn.plan),
        acted=False,
        reset_at=result.reset_at,
    )
    remember_settled("Project planning", settled)
    ready = settle_project_plan(
        controller, turn, replace(result, status=settled.status), registry, pending=pending
    )
    return DocumentTaskOutcome(
        status="stopped" if settled.status == "completed" and not ready else settled.status,
        summary=turn.result,
        answer=turn.answer,
        error=settled.said or result.error,
        detail=settled.detail,
        status_text=settled.status_text,
    )
