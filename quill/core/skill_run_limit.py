"""How often one step of a skill run may repeat (#4711 B15).

A skill condition may jump back to an earlier step, which is how a skill
repeats work, but nothing in a ``.sqp`` file says when to give up. Without a
bound, a condition that never lets go sends the AI the same work forever.
:func:`quill.core.skill_pack.run_skill` counts each step's runs through a
:class:`StepBudget`; the visit past :data:`MAX_RUNS_PER_STEP` stops the run
with :class:`SkillRunLimitError`. Both skill windows show a run's error as its
outcome, so the message is written for the person who started the skill.

No wx imports.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from quill.core.error_codes import CodedError

if TYPE_CHECKING:
    from quill.core.skill_pack import SkillStep, StepResult

#: Runs one step may make in a single skill run.
MAX_RUNS_PER_STEP = 10


class SkillRunLimitError(CodedError):
    """A condition kept sending the run back; ``results`` holds the steps that ran."""

    code = "QUILL-SKILL-RUN-LIMIT"

    def __init__(self, name: str, step: SkillStep, results: list[StepResult]) -> None:
        self.step_index = step.index
        self.results = results
        super().__init__(
            f"The skill '{name}' stopped: a condition kept sending the run back to "
            f"step {step.index} ({step.heading}), which had already run "
            f"{MAX_RUNS_PER_STEP} times. Nothing more was sent to the AI. Change the "
            "condition so it can reach a later step, then run the skill again."
        )


class StepBudget:
    """Count one run's visits to each step and stop it past the limit."""

    def __init__(self, skill_name: str) -> None:
        self._name = skill_name
        self._runs: dict[int, int] = {}

    def visit(self, step: SkillStep, results: list[StepResult]) -> None:
        """Record a run of *step*; raise :class:`SkillRunLimitError` past the limit."""
        runs = self._runs.get(step.index, 0) + 1
        if runs > MAX_RUNS_PER_STEP:
            raise SkillRunLimitError(self._name, step, list(results))
        self._runs[step.index] = runs
