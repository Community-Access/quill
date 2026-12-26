"""Synthetic results only; no command execution or arbitrary output access."""

from pathlib import Path

from quill.core.ai.command_runner import CommandResult
from quill.core.ai.project import Project
from quill.core.ai.project_diagnostics import problem_destination, problem_run


def test_actual_located_diagnostics_and_unsupported_output(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    file = root / "src.py"
    file.write_text("a\nb")
    project = Project(root)
    result = CommandResult("check", 1, Path("not-read"), 0)
    run = problem_run(
        project,
        "run-1",
        result,
        "src.py:2:1: error: actual diagnostic\nsrc.py(1,1): warning W123: warning\n"
        "src.py:2:1: error: actual diagnostic",
    )
    assert run.report.checked
    assert len(run.report.problems) == 2
    assert problem_destination(project, run, run.report.problems[0]) == file
    assert "code 1" in run.report.notes[0]
    unsupported = problem_run(project, "run-2", CommandResult("check", 0, Path("x"), 0), "OK")
    assert not unsupported.report.checked
    assert not unsupported.report.problems
    assert "recognized" in unsupported.report.notes[-1]


def test_foreign_project_and_unlocated_secret_refused(tmp_path):
    root = tmp_path / "one"
    other = tmp_path / "two"
    root.mkdir()
    other.mkdir()
    for folder in (root, other):
        (folder / "same.py").write_text("text")
        (folder / ".env").write_text("ignored")
    project = Project(root)
    result = CommandResult("check", 1, Path("not-read"), 0)
    run = problem_run(project, "run-1", result, "same.py:1:1: error: x\n.env:1:1: error: y")
    assert problem_destination(Project(other), run, run.report.problems[0]) is None
    assert run.report.problems[1].document == ""
    assert problem_destination(project, run, run.report.problems[1]) is None
    (root / "same.py").unlink()
    assert problem_destination(project, run, run.report.problems[0]) is None


def test_stopped_and_failed_start_do_not_claim_completed_check(tmp_path):
    project = Project(tmp_path)
    for result in (
        CommandResult("check", None, Path("x"), 0, stopped=True),
        CommandResult("check", None, Path("x"), 0, could_not_start="missing"),
    ):
        report = problem_run(project, "run", result, "").report
        assert not report.checked
        assert "finish" in report.notes[0] or "start" in report.notes[0]
