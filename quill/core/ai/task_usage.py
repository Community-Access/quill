"""What one AI task used, and the optional budgets that ask before it uses more (#2564).

Two things, both text and neither one money.

**The usage line.** At the end of each turn a task records one sentence group:
its steps and commands, counted on this computer, and the requests and tokens
its AI reported. The two kinds of number are never mixed: a local count is
called a local count, the provider's figure is named as the provider's, and a
figure nobody reported is **said to be unreported, never shown as zero**. The
line is written in the conversation with the turn's summary and is part of
Turn Status; it is not announced a second time.

**The budgets.** A person may set a step budget and a request budget for one
turn of a project task. Until one is set, the existing cap stands (the task
asks whether to go on after every :data:`DEFAULT_STEP_LIMIT` steps). With a
budget set, the task says so once at 80 percent, and at the limit it stops
and **asks once** whether to go on; it never continues by itself, and "yes"
buys one more budget, not the rest of the turn. A request budget applies only
where the connection reports its requests: with none reported there is
nothing to count, and the budget does nothing rather than guess.

:class:`BudgetWatch` decides; it asks nobody and says nothing itself.

A provider's own limit (a turn held and resumed, #2617) is separate, and so is
the account's allowance (:mod:`quill.core.ai.connection_usage`).

wx-free and strict-typed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

__all__ = [
    "DEFAULT_STEP_LIMIT",
    "REQUEST_BUDGET_SETTING",
    "STEP_BUDGET_SETTING",
    "WARN_AT",
    "BudgetCheck",
    "BudgetWatch",
    "TaskUsage",
    "clean_budget",
    "requests_question",
    "steps_question",
]

#: Steps in one turn before the person is asked, when no budget is set.
DEFAULT_STEP_LIMIT = 40
#: The share of a budget at which the task says how much is used.
WARN_AT = 0.8
#: The largest budget a setting accepts.
MAX_BUDGET = 10_000

STEP_BUDGET_SETTING = "agent_step_budget"
REQUEST_BUDGET_SETTING = "agent_request_budget"


def clean_budget(value: object) -> int:
    """A stored budget as a whole number from 0 (none) to :data:`MAX_BUDGET`."""
    try:
        number = int(str(value).strip() or 0) if not isinstance(value, bool) else 0
    except (TypeError, ValueError):
        return 0
    return min(max(number, 0), MAX_BUDGET)


def _counted(count: int, noun: str) -> str:
    return f"{count:,} {noun}" if count == 1 else f"{count:,} {noun}s"


@dataclass
class TaskUsage:
    """One turn's counts: what this computer counted, and what the AI reported."""

    #: Finished steps (tool calls) and commands run, counted on this computer.
    steps: int = 0
    commands: int = 0
    #: Model calls and tokens, as the AI reported them. ``reported`` is whether
    #: it reported any at all this turn: zero requests with ``reported`` false
    #: means "not reported", never "none".
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reported: bool = False
    #: The newest call's input tokens: how full the context was (#2538).
    last_input_tokens: int = 0
    context_window: int = 0
    #: The provider's own "percent of allowance left", before and after the
    #: turn, when the service reports it. ``None`` is not reported.
    quota_before: float | None = None
    quota_after: float | None = None
    turn: int = field(default=0)

    def begin_turn(self) -> None:
        """A new turn: every count starts again. The context window is kept."""
        self.turn += 1
        self.steps = self.commands = self.requests = 0
        self.input_tokens = self.output_tokens = self.last_input_tokens = 0
        self.reported = False
        self.quota_before = self.quota_after = None

    def add_call(self, usage: Any) -> None:
        """One model call, as the engine reported it (a ``TurnUsage``)."""
        self.reported = True
        self.requests += 1
        sent = int(getattr(usage, "input_tokens", 0) or 0)
        self.input_tokens += sent
        self.output_tokens += int(getattr(usage, "output_tokens", 0) or 0)
        self.last_input_tokens = sent

    def line(self, provider: str = "") -> str:
        """The turn's usage, as one sentence group. Whose number each one is, is said."""
        who = provider.strip() or "the AI"
        local = [_counted(self.steps, "step")]
        if self.commands:
            local.append(_counted(self.commands, "command"))
        parts = [f"This turn: {', '.join(local)}, counted on this computer."]
        if not self.reported:
            parts.append(f"{_capital(who)} did not report its requests or tokens.")
        else:
            said = _counted(self.requests, "request")
            if self.input_tokens or self.output_tokens:
                said += f", {self.input_tokens:,} tokens sent and {self.output_tokens:,} received"
                parts.append(f"{said}, as {who} reported them.")
            else:
                parts.append(f"{said}, as {who} reported them. It reported no token count.")
        if self.quota_before is not None and self.quota_after is not None:
            parts.append(
                f"Your allowance went from {self.quota_before:g} to {self.quota_after:g} "
                f"percent left, by {who}'s count."
            )
        return " ".join(parts)


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def steps_question(steps: int) -> str:
    """What the task asks at a step limit."""
    return f"The task stopped after {steps} steps. Continue?"


def requests_question(requests: int, budget: int) -> str:
    """What the task asks at a request budget."""
    return (
        f"The task has made {_counted(requests, 'request')}, which is its request "
        f"budget of {budget}. Continue?"
    )


@dataclass(frozen=True)
class BudgetCheck:
    """What to do before the next step: sentences to say, and a question to ask."""

    notices: tuple[str, ...] = ()
    #: ``""`` when nothing is asked. Asked once; "no" ends the turn.
    question: str = ""


class BudgetWatch:
    """Decides, before each step, whether a budget needs a word or an answer."""

    def __init__(self, step_budget: int = 0, request_budget: int = 0) -> None:
        self.step_budget = clean_budget(step_budget)
        self.request_budget = clean_budget(request_budget)
        self.begin_turn()

    def begin_turn(self) -> None:
        self._warned_steps = False
        self._warned_requests = False
        self._asked_requests_at = 0

    @property
    def step_limit(self) -> int:
        """The steps between questions: the budget, else the standing cap."""
        return self.step_budget or DEFAULT_STEP_LIMIT

    def before_step(self, taken: int, usage: TaskUsage | None = None) -> BudgetCheck:
        """*taken* steps are done; another is about to start."""
        notices: list[str] = []
        question = ""
        limit = self.step_limit
        if taken and taken % limit == 0:
            question = steps_question(taken)
        elif self.step_budget and not self._warned_steps:
            if taken >= math.ceil(limit * WARN_AT):
                self._warned_steps = True
                notices.append(
                    f"{taken} of {limit} steps used: 80 percent of this task's step budget."
                )
        requests = usage.requests if usage is not None and usage.reported else 0
        budget = self.request_budget
        if budget and requests:
            due = (requests // budget) * budget
            if due and due > self._asked_requests_at:
                self._asked_requests_at = due
                question = question or requests_question(requests, budget)
            elif not self._warned_requests and requests >= math.ceil(budget * WARN_AT):
                self._warned_requests = True
                notices.append(
                    f"{requests} of {budget} requests used: 80 percent of this task's "
                    "request budget."
                )
        return BudgetCheck(tuple(notices), question)
