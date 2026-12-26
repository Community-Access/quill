"""Local fork/compare tests over real model and runner result types."""

from pathlib import Path

import pytest

from quill.core.ai.agent_compare import (
    CheckEvidence,
    answer_is_current,
    capture_answer,
    compare_answers,
)
from quill.core.ai.agent_fork import fork_is_current, prepare_fork
from quill.core.ai.command_runner import CommandResult
from quill.core.ai.conversation_model import (
    Change,
    ConversationModel,
    RecordKind,
    RecordState,
    Session,
    SessionState,
)


def answer(engine="Copilot", instruction="Explain this", text="Here is an answer"):
    model = ConversationModel(Session(engine=engine))
    model.start_turn(instruction, attachments=("secret.txt",), mentions=("private only",))
    row = model.append(RecordKind.ANSWER, text, speaker="AI")
    model.finish("done")
    return model, row


def test_fork_actual_selected_turn_excludes_approvals_and_later_turns():
    model, first = answer()
    approval = model.open_request(RecordKind.APPROVAL, "Allow command with private approval")
    model.resolve_request(approval.id, accepted=True)
    model.append(RecordKind.TOOL_CALL, "PRIVATE TOOL OUTPUT")
    model.append(RecordKind.QUESTION, "Private question")
    model.append(RecordKind.FILE_CHANGE, "Private file content")
    model.append(RecordKind.NOTE, "Private note")
    model.finish("done")
    model.start_turn("later instruction")
    model.append(RecordKind.ANSWER, "later answer")
    model.set_state(SessionState.WORKING)
    preview = prepare_fork(model, 1)
    assert preview.record_ids == (first.id,)
    assert "Explain this" in preview.text
    assert "Here is an answer" in preview.text
    for forbidden in ("secret.txt", "private only", "approval", "PRIVATE TOOL", "Private", "later"):
        assert forbidden not in preview.text
    assert preview.omitted_turns == 0
    assert fork_is_current(model, preview)
    assert not fork_is_current(answer()[0], preview)
    assert len(model.turns) == 2
    with pytest.raises(ValueError, match="finish"):
        prepare_fork(model, 2)


def test_fork_pending_and_changed_preview_refused():
    model, row = answer()
    preview = prepare_fork(model, 1)
    pending = model.open_request(RecordKind.QUESTION, "Question")
    assert not fork_is_current(model, preview)
    with pytest.raises(ValueError, match="needs a response"):
        prepare_fork(model, 1)
    model.resolve_request(pending.id, accepted=False)
    model.finish("done")
    model.update(row.id, state=RecordState.DECLINED)
    assert not fork_is_current(model, preview)


def test_fork_redacts_and_bounds_without_silent_truncation():
    token = "sk-proj-" + "abc" * 40
    model, _ = answer(text=f"private {token}")
    preview = prepare_fork(model, 1)
    assert preview.redacted
    assert token not in preview.text
    model, _ = answer(text="ordinary words " * 2_000)
    with pytest.raises(ValueError, match="too long"):
        prepare_fork(model, 1)


def test_fork_bounds_prior_turns_and_omission_count():
    model = ConversationModel()
    for index in range(22):
        model.start_turn(f"prompt {index + 1}")
        model.append(RecordKind.ANSWER, f"answer {index + 1}")
        model.finish("done")
    preview = prepare_fork(model, 22)
    assert preview.omitted_turns == 2
    assert "prompt 1\n" not in preview.text
    assert "prompt 3\n" in preview.text
    assert preview.turn == 22


def test_compare_actual_result_exit_states_without_read_or_write(tmp_path):
    path = tmp_path / "log.txt"
    path.write_text("999 tests passed, invented output")
    left, lrow = answer(text="A brief quote")
    right, rrow = answer(engine="Codex", text="A longer answer without it")
    left.append(RecordKind.FILE_CHANGE, "Proposed patch", change=Change("a.py", "modified", ()))
    left.append(RecordKind.FILE_CHANGE, "Another patch", change=Change("a.py", "modified", ()))
    lcheck = CheckEvidence.from_result(left.session.id, 1, CommandResult("pytest", 0, path, 1))
    rcheck = CheckEvidence.from_result(right.session.id, 1, CommandResult("pytest", 1, path, 1))
    left_answer = capture_answer(left, 1, lrow.id, "commit-1", check=lcheck, quote="brief quote")
    right_answer = capture_answer(right, 1, rrow.id, "commit-1", check=rcheck, quote="brief quote")
    comparison = compare_answers(left_answer, right_answer)
    assert comparison.checks_comparable
    assert comparison.answers == (left_answer, right_answer)
    assert "exit 0" in comparison.sentence and "nonzero exit (1)" in comparison.sentence
    assert "999" not in comparison.sentence
    assert "tests passed" not in comparison.sentence
    assert left_answer.reported_files == ("a.py",)
    assert left_answer.quote_preserved is True and right_answer.quote_preserved is False
    assert path.read_text() == "999 tests passed, invented output"


@pytest.mark.parametrize(
    "exit_code,stopped,missing,expected",
    [
        (None, False, "missing exe", "not started"),
        (0, True, "", "stopped"),
        (None, False, "", "unknown"),
        (1, False, "", "nonzero exit"),
    ],
)
def test_check_never_calls_stopped_or_failed_start_a_pass(exit_code, stopped, missing, expected):
    result = CommandResult("pytest", exit_code, Path("never-read"), 0, stopped, missing)
    assert CheckEvidence.from_result("source", 1, result).state == expected


def test_compare_refuses_foreign_evidence_and_incomparable_inputs():
    left, lrow = answer()
    right, rrow = answer(engine="Codex")
    check = CheckEvidence.from_result("other", 1, CommandResult("pytest", 0, Path("none"), 0))
    with pytest.raises(ValueError, match="another task"):
        capture_answer(left, 1, lrow.id, "base", check=check)
    left_answer = capture_answer(left, 1, lrow.id, "base")
    right_answer = capture_answer(right, 1, rrow.id, "other")
    with pytest.raises(ValueError, match="same context"):
        compare_answers(left_answer, right_answer)
    with pytest.raises(ValueError, match="separate task"):
        compare_answers(left_answer, left_answer)
    right_answer = capture_answer(right, 1, rrow.id, "base")
    assert not compare_answers(left_answer, right_answer).checks_comparable
    assert "no check evidence" in compare_answers(left_answer, right_answer).sentence


def test_check_command_secret_refused():
    command = "pytest --token sk-proj-" + "abc" * 40
    with pytest.raises(ValueError, match="safely"):
        CheckEvidence.from_result("source", 1, CommandResult(command, 0, Path("none"), 1))


def test_compare_keep_revalidation_detects_source_turn_change():
    model, row = answer()
    candidate = capture_answer(model, 1, row.id, "base")
    assert answer_is_current(model, candidate, "base")
    assert not answer_is_current(model, candidate, "changed base")
    changed = model.append(
        RecordKind.FILE_CHANGE, "proposal", change=Change("a.py", "modified", ())
    )
    assert not answer_is_current(model, candidate, "base")
    candidate = capture_answer(model, 1, row.id, "base")
    model.set_changes(changed.id, Change("a.py", "modified", (), accepted=True))
    assert not answer_is_current(model, candidate, "base")
    model.update(row.id, state=RecordState.DECLINED)
    assert not answer_is_current(model, candidate, "base")
