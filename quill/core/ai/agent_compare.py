"""Read-only comparison of actual settled task answers (#5206).

The caller supplies the trusted starting-context identity and actual command
completion records from each independent task. This code never starts a
runner, reads a command log path, applies a change, or chooses a winner.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from typing import Literal

from quill.core.ai.agent_fork import stable_turn
from quill.core.ai.command_runner import CommandResult
from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState
from quill.core.ai.project import scrub

_ResultState = Literal["not started", "stopped", "exit 0", "nonzero exit", "unknown"]


@dataclass(frozen=True, slots=True)
class CheckEvidence:
    """Actual observed command completion, tied to the independent task.

    Exit zero is not a claim about test counts, test coverage or the contents
    of a log. The existing output document remains the underlying evidence.
    """

    session_id: str
    turn: int
    command: str
    state: _ResultState
    exit_code: int | None

    @classmethod
    def from_result(cls, session_id: str, turn: int, result: CommandResult) -> CheckEvidence:
        state: _ResultState
        if result.could_not_start:
            state = "not started"
        elif result.stopped:
            state = "stopped"
        elif result.exit_code is None:
            state = "unknown"
        elif result.exit_code == 0:
            state = "exit 0"
        else:
            state = "nonzero exit"
        if not result.command.strip() or scrub(result.command) != result.command:
            raise ValueError("The actual check command cannot be compared safely.")
        return cls(session_id, turn, result.command, state, result.exit_code)


@dataclass(frozen=True, slots=True)
class ComparedAnswer:
    session_id: str
    turn: int
    record_id: str
    engine: str
    baseline: str
    instruction_hash: str
    answer: str
    redacted: bool
    reported_files: tuple[str, ...]
    change_signature: str
    check: CheckEvidence | None
    quote_preserved: bool | None = None

    @property
    def words(self) -> int:
        return len(self.answer.split())


def capture_answer(
    model: ConversationModel,
    turn_number: int,
    record_id: str,
    baseline: str,
    *,
    check: CheckEvidence | None = None,
    quote: str = "",
) -> ComparedAnswer:
    """Capture the actual designated answer from its independent task model."""
    turn = stable_turn(model, turn_number)
    row = next((row for row in turn.records if row.id == record_id), None)
    if (
        row is None
        or row.kind != RecordKind.ANSWER
        or row.state != RecordState.DONE
        or not row.full_text.strip()
        or not baseline.strip()
        or not model.session.engine.strip()
    ):
        raise ValueError("Choose one actual complete answer with its starting context.")
    if check is not None and (check.session_id, check.turn) != (model.session.id, turn.number):
        raise ValueError("This check belongs to another task or turn.")
    if len(row.full_text) > 48_000:
        raise ValueError("Select a smaller answer for comparison.")
    answer = scrub(row.full_text)
    if len(answer) > 48_000 or len(answer.encode("utf-8")) > 192 * 1024:
        raise ValueError("Select a smaller answer for comparison.")
    changes = tuple(
        (record.id, record.state, change)
        for record in turn.records
        if (change := model.change_for(record.id)) is not None
    )
    paths = sorted({scrub(change.path) for _, _, change in changes})
    signature = sha256(repr(changes).encode("utf-8")).hexdigest()
    return ComparedAnswer(
        model.session.id,
        turn.number,
        row.id,
        scrub(model.session.engine),
        baseline,
        sha256(turn.instruction.encode("utf-8")).hexdigest(),
        answer,
        answer != row.full_text,
        tuple(paths),
        signature,
        check,
        quote in answer if quote and scrub(quote) == quote else None,
    )


@dataclass(frozen=True, slots=True)
class AnswerComparison:
    answers: tuple[ComparedAnswer, ...]
    sentence: str
    checks_comparable: bool


def compare_answers(*answers: ComparedAnswer) -> AnswerComparison:
    """Rows stay in caller's explicit order; no automatic winner or writes."""
    if not 2 <= len(answers) <= 3:
        raise ValueError("Choose two or three answers.")
    if len({a.session_id for a in answers}) != len(answers):
        raise ValueError("Each answer must come from a separate task.")
    if len({(a.baseline, a.instruction_hash) for a in answers}) != 1:
        raise ValueError("The answers did not start from the same context and instruction.")
    checks = [a.check for a in answers]
    comparable = (
        all(c is not None for c in checks)
        and len({c.command for c in checks if c is not None}) == 1
    )
    parts = []
    for index, answer in enumerate(answers, 1):
        details = f"{answer.words} words, {len(answer.reported_files)} reported change paths"
        if answer.check is None:
            details += ", no check evidence"
        elif comparable:
            state = answer.check.state
            details += f", check {state}"
            if state == "nonzero exit":
                details += f" ({answer.check.exit_code})"
        else:
            details += ", check recorded but not comparable"
        if answer.quote_preserved is not None:
            details += ", exact quote present" if answer.quote_preserved else ", exact quote absent"
        parts.append(f"Answer {index}, {answer.engine}: {details}")
    return AnswerComparison(answers, "; ".join(parts) + ".", comparable)


def answer_is_current(
    model: ConversationModel,
    candidate: ComparedAnswer,
    baseline: str,
    *,
    check: CheckEvidence | None = None,
    quote: str = "",
) -> bool:
    """Revalidate the exact reviewed row just before a separate Keep action.

    The host supplies current baseline, last actual check evidence and quote.
    True still does not apply changes; the existing hunk review and stale-file
    guards own that operation.
    """
    try:
        return (
            capture_answer(
                model, candidate.turn, candidate.record_id, baseline, check=check, quote=quote
            )
            == candidate
        )
    except (ValueError, UnicodeError):
        return False
