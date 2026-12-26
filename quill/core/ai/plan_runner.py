"""Shared Plan First runner orchestration, independent of editor/project UI."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from quill.core.ai.plan_first import ApprovedPlan, PlanFirst

if TYPE_CHECKING:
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
