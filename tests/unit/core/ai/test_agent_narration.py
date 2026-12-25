"""Outcomes, Steps or Quiet (#2607): what a task says aloud, decided without wx."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.ai import agent_narration as narration
from quill.core.ai.agent_narration import OUTCOMES, QUIET, STEPS, NarrationBudget
from quill.core.ai.events import AgentEvent, AgentEventKind

_AGENTS = 5
_STEPS = 8


def _fan_out(mode: str, *, failing: int = 0) -> list[str]:
    """Five agents, eight steps each, every event an engine sends for a step.

    Returns everything spoken. ``failing`` agents end in an error.
    """
    spoken: list[str] = []
    for agent in range(1, _AGENTS + 1):
        budget = NarrationBudget(mode)  # one budget a turn, as a window makes one

        def say(sentence: str | None) -> None:
            if sentence:
                spoken.append(sentence)

        say(budget.message(AgentEvent(AgentEventKind.AGENT_STARTED, f"Agent {agent} started.")))
        for step in range(1, _STEPS + 1):
            name = f"Agent {agent} step {step}"
            for kind in (
                AgentEventKind.AGENT_THINKING_SUMMARY,
                AgentEventKind.TOOL_CALL_REQUESTED,
                AgentEventKind.TOOL_CALL_ALLOWED,
                AgentEventKind.AGENT_TEXT_DELTA,
                AgentEventKind.TOOL_CALL_COMPLETED,
                AgentEventKind.TOOL_CALL_COMPLETED,  # an engine that repeats itself
            ):
                say(budget.message(AgentEvent(kind, f"{name}.")))
        failed = agent <= failing
        if failed:
            say(
                budget.message(
                    AgentEvent(AgentEventKind.ERROR, f"Agent {agent} lost its connection.")
                )
            )
        say(budget.outcome(f"Agent {agent} is done.", failed=failed))
    return spoken


def test_outcomes_says_one_sentence_an_agent_over_the_whole_fan_out() -> None:
    spoken = _fan_out(OUTCOMES)

    assert spoken == [f"Agent {n} is done." for n in range(1, _AGENTS + 1)]


def test_steps_says_each_finished_step_once_and_never_a_request_or_a_text_piece() -> None:
    spoken = _fan_out(STEPS)

    assert len(spoken) == _AGENTS * (_STEPS + 1)  # each step once, and each outcome
    assert len(set(spoken)) == len(spoken)
    assert not any("started" in sentence for sentence in spoken)


def test_quiet_says_nothing_when_every_agent_succeeds_plainly() -> None:
    assert _fan_out(QUIET) == []


@pytest.mark.parametrize("mode", narration.MODES)
def test_a_failure_is_spoken_in_every_mode(mode: str) -> None:
    spoken = _fan_out(mode, failing=2)

    assert "Agent 1 lost its connection." in spoken
    assert "Agent 2 lost its connection." in spoken
    assert "Agent 1 is done." in spoken  # a failed turn's outcome is never dropped


@pytest.mark.parametrize("mode", narration.MODES)
def test_an_outcome_with_a_count_is_spoken_in_every_mode(mode: str) -> None:
    budget = NarrationBudget(mode)

    assert budget.outcome("Done. 2 files changed.", counts=True) == "Done. 2 files changed."


def test_a_problem_is_said_once_a_turn_and_a_notice_not_in_quiet() -> None:
    budget = NarrationBudget(OUTCOMES)
    assert budget.problem("The command failed.") == "The command failed."
    assert budget.problem("The command failed.") is None

    assert NarrationBudget(OUTCOMES).notice("The plan is ready. 2 steps.")
    assert NarrationBudget(QUIET).notice("The plan is ready. 2 steps.") is None
    assert NarrationBudget(OUTCOMES).step("Ran pytest. It passed.") is None
    assert NarrationBudget(STEPS).step("Ran pytest. It passed.") == "Ran pytest. It passed."


def test_an_unknown_mode_is_the_default_and_the_labels_cover_every_mode() -> None:
    assert narration.normalize_mode("LOUD") == narration.DEFAULT_MODE == OUTCOMES
    assert narration.normalize_mode(" Steps ") == STEPS
    assert set(narration.NARRATION_LABELS) == set(narration.MODES)
    assert NarrationBudget("nonsense").mode == OUTCOMES


# -- the size of an edit ---------------------------------------------------------------- #


def test_edit_size_counts_changed_added_and_removed_lines_from_the_diff() -> None:
    before = "one\ntwo\nthree\nfour\n"
    after = "one\nTWO\nthree\nfour\nfive\nsix\n"

    assert narration.edit_size_sentence(before, after, "cli.py") == (
        "Changed cli.py: 1 line changed, 2 lines added."
    )
    assert narration.edit_size_sentence("a\nb\nc\n", "a\nc\n", "x.md") == (
        "Changed x.md: 1 line removed."
    )
    assert narration.edit_size_sentence("a\n", "a\n", "x.md") == "Changed x.md: no lines differ."


def test_a_created_or_deleted_file_says_so() -> None:
    assert (
        narration.changed_sentence("create", "", "a\nb\n", "new.py") == "Created new.py: 2 lines."
    )
    assert narration.changed_sentence("delete", "a\n", "", "old.py") == "Deleted old.py."
    assert narration.changed_sentence("edit", "a\n", "b\n", "f.py") == (
        "Changed f.py: 1 line changed."
    )


# -- the per-app store ------------------------------------------------------------------- #


def test_each_app_keeps_its_own_mode(tmp_path: Path) -> None:
    assert narration.load_mode(tmp_path, "Quill Radio") == OUTCOMES

    narration.save_mode(tmp_path, "Quill Radio", STEPS)
    narration.save_mode(tmp_path, "QUILL Cast", "nonsense")

    assert narration.load_mode(tmp_path, "Quill Radio") == STEPS
    assert narration.load_mode(tmp_path, "QUILL Cast") == OUTCOMES
