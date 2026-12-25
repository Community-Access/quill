"""What a task used, and the budgets that ask before it uses more (#2564)."""

from __future__ import annotations

from quill.core.ai import codex_usage
from quill.core.ai.harness import TurnUsage
from quill.core.ai.task_usage import (
    DEFAULT_STEP_LIMIT,
    BudgetWatch,
    TaskUsage,
    clean_budget,
    requests_question,
    steps_question,
)

# -- the usage line ---------------------------------------------------------------------- #


def test_the_line_names_whose_number_each_one_is() -> None:
    usage = TaskUsage()
    usage.begin_turn()
    usage.steps, usage.commands = 12, 3
    usage.add_call(TurnUsage("copilot", "gpt-6", 9_000, 1_200))
    usage.add_call(TurnUsage("copilot", "gpt-6", 9_240, 1_110))

    assert usage.line("GitHub Copilot") == (
        "This turn: 12 steps, 3 commands, counted on this computer. "
        "2 requests, 18,240 tokens sent and 2,310 received, as GitHub Copilot reported them."
    )
    assert usage.last_input_tokens == 9_240


def test_usage_that_was_not_reported_is_said_to_be_unreported_never_zero() -> None:
    usage = TaskUsage()
    usage.begin_turn()
    usage.steps = 1

    line = usage.line("Codex")

    assert line == (
        "This turn: 1 step, counted on this computer. Codex did not report its requests or tokens."
    )
    assert "0 requests" not in line and "0 tokens" not in line


def test_requests_without_tokens_and_a_quota_change_when_the_service_reports_one() -> None:
    usage = TaskUsage()
    usage.begin_turn()
    usage.add_call(TurnUsage("copilot"))
    usage.quota_before, usage.quota_after = 62.0, 61.0

    assert usage.line("GitHub Copilot") == (
        "This turn: 0 steps, counted on this computer. "
        "1 request, as GitHub Copilot reported them. It reported no token count. "
        "Your allowance went from 62 to 61 percent left, by GitHub Copilot's count."
    )


def test_a_new_turn_starts_every_count_again() -> None:
    usage = TaskUsage()
    usage.begin_turn()
    usage.steps = 5
    usage.add_call(TurnUsage("codex", "", 10, 2))

    usage.begin_turn()

    assert (usage.steps, usage.requests, usage.input_tokens, usage.reported) == (0, 0, 0, False)
    assert usage.turn == 2


# -- the budgets ------------------------------------------------------------------------ #


def _run(watch: BudgetWatch, steps: int, usage: TaskUsage | None = None) -> tuple[list, list]:
    notices: list[tuple[int, str]] = []
    questions: list[tuple[int, str]] = []
    for taken in range(steps):
        check = watch.before_step(taken, usage)
        notices += [(taken, sentence) for sentence in check.notices]
        if check.question:
            questions.append((taken, check.question))
    return notices, questions


def test_with_no_budget_the_standing_cap_asks_at_every_forty_steps_and_warns_of_nothing() -> None:
    notices, questions = _run(BudgetWatch(), 100)

    assert notices == []
    assert questions == [
        (DEFAULT_STEP_LIMIT, steps_question(40)),
        (2 * DEFAULT_STEP_LIMIT, steps_question(80)),
    ]


def test_a_step_budget_says_so_once_at_eighty_percent_and_asks_once_at_each_limit() -> None:
    notices, questions = _run(BudgetWatch(step_budget=10), 25)

    assert notices == [(8, "8 of 10 steps used: 80 percent of this task's step budget.")]
    assert questions == [(10, steps_question(10)), (20, steps_question(20))]


def test_a_request_budget_counts_only_requests_the_connection_reported() -> None:
    silent = TaskUsage()
    silent.begin_turn()
    assert _run(BudgetWatch(request_budget=5), 30, silent) == ([], [])  # nothing to count

    usage = TaskUsage()
    usage.begin_turn()
    watch = BudgetWatch(step_budget=1000, request_budget=5)
    notices: list[str] = []
    questions: list[str] = []
    for taken in range(12):
        usage.add_call(TurnUsage("copilot"))  # one request a step
        check = watch.before_step(taken, usage)
        notices += check.notices
        if check.question:
            questions.append(check.question)

    assert notices == ["4 of 5 requests used: 80 percent of this task's request budget."]
    assert questions == [requests_question(5, 5), requests_question(10, 5)]  # once at each


def test_a_stored_budget_is_cleaned() -> None:
    assert [clean_budget(v) for v in (None, "", "12", -3, 10**9, "x")] == [0, 0, 12, 0, 10_000, 0]


# -- Codex's own reading ------------------------------------------------------------------ #


def test_codex_limits_are_read_from_either_shape_and_said_as_openais_count() -> None:
    result = {
        "rateLimits": {
            "primary": {"usedPercent": 38, "windowDurationMins": 300, "resetsAt": 1798761600},
            "secondary": {"usedPercent": 20.4, "windowDurationMins": 10080},
            "planType": "plus",
        }
    }
    limits = codex_usage.limits_from_result(result)

    assert limits.reported and limits.plan == "plus"
    assert codex_usage.codex_clause(limits) == (
        "62 percent of the 5-hour limit left, resets January 1, 00:00 UTC; "
        "80 percent of this week's limit left, by OpenAI's count. Plan: plus."
    )
    flat = codex_usage.limits_from_result({"primary": {"usedPercent": 100}})
    assert codex_usage.codex_clause(flat) == (
        "0 percent of the shorter limit left, by OpenAI's count."
    )


def test_codex_with_no_reading_says_it_does_not_report_usage() -> None:
    assert codex_usage.codex_clause(codex_usage.CodexLimits()) == (
        "Codex does not report usage for plan sharing."
    )
    assert codex_usage.codex_clause(None) == codex_usage.NOT_READ  # not checked yet
    empty = codex_usage.limits_from_result({"planType": "plus"})
    assert not empty.reported
    assert codex_usage.codex_clause(empty) == codex_usage.NOT_REPORTED
    assert codex_usage.codex_clause(codex_usage.limits_from_result("nonsense")) == (
        codex_usage.NOT_REPORTED
    )


def test_a_notification_is_remembered_for_the_session_and_an_empty_one_is_ignored() -> None:
    codex_usage.clear_codex_limits()
    codex_usage.remember_codex_limits({"planType": "plus"})
    assert codex_usage.last_codex_limits() is None  # Codex has not worked: not known
    codex_usage.note_codex_worked()
    worked = codex_usage.last_codex_limits()
    assert worked is not None and not worked.reported  # it worked and reported nothing

    codex_usage.remember_codex_limits({"primary": {"usedPercent": 10}})
    kept = codex_usage.last_codex_limits()
    assert kept is not None and kept.primary is not None and kept.primary.left_percent == 90
    codex_usage.clear_codex_limits()
