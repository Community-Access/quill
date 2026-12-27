"""Shared Plan First runner orchestration, independent of editor/project UI."""

from __future__ import annotations

from typing import TYPE_CHECKING

from quill.core.ai.plan_first import ApprovedPlan, PlanFirst

if TYPE_CHECKING:
    from quill.core.ai.family_tools import FamilyToolRegistry
    from quill.core.ai.harness import HarnessResult, ToolSession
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
        if self._registry is not None and not self._registry.guard.closed:
            raise RuntimeError("Finish or stop the current task first.")
        self.plan_first.begin(instruction)
        try:
            return self.start(instruction, context_text, planning=True)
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

    def abandon_plan_after_worker_failure(self) -> None:
        """Fail closed when a worker errors without reaching runner.finish."""
        if self._registry is not None:
            self._registry.stop()
        self.plan_first.cancel()
        self._planning = False
        if self._supervised_before_plan is not None:
            self.supervised = self._supervised_before_plan
            self._supervised_before_plan = None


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
