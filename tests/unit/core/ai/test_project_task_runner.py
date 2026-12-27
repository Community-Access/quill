"""Do a Project Task end to end on a fake engine, and GATE-PROJECT-REVIEW (code.md 4.9, 5.4)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Any

import pytest

from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.change_set import ChangeSet
from quill.core.ai.harness import HarnessCapabilities, HarnessResult
from quill.core.ai.project import Project
from quill.core.ai.project_task import ProjectTaskRunner
from quill.core.ai.project_tools import (
    COACH_TOOL_NAMES,
    apply_search_replace,
    apply_unified_diff,
)

CLI = "import argparse\n\ndef main():\n    parser = argparse.ArgumentParser()\n    return parser\n"


class _Session:
    def __init__(self, registry, approver, script) -> None:
        self.registry = registry
        self.approver = approver
        self.script = script
        self.results: list[Any] = []

    @property
    def session_id(self) -> str:
        return "s"

    def run(self) -> HarnessResult:
        self.registry.gate.begin_task(self.approver)
        try:
            for name, args in self.script:
                ok, _why = self.registry.authorize(name, args)
                self.results.append(self.registry.call(name, args) if ok else None)
            return HarnessResult("completed", "I added the flag.")
        finally:
            self.registry.gate.end_task()

    def cancel(self) -> None:
        pass

    def send(self, _text: str) -> None:
        pass

    def end(self) -> None:
        pass


class _Harness:
    id = "copilot"

    def __init__(self, script) -> None:
        self.script = script
        self.sessions: list[_Session] = []
        self.contexts: list[Any] = []
        self.tool_names: list[list[str]] = []

    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(app_tools=True)

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kw):
        self.contexts.append(ctx)
        self.tool_names.append(tools.names())
        session = _Session(tools, approver, self.script)
        self.sessions.append(session)
        return session


class _Approver:
    def __init__(self) -> None:
        self.asked: list[str] = []

    def ask(self, tool, summary: str) -> ApprovalChoice:
        self.asked.append(summary)
        return ApprovalChoice.ONCE


class _Ui:
    def __init__(self, accept: bool = True, command: str = "once") -> None:
        self.accept = accept
        self.command = command
        self.reviews: list[list[str]] = []
        self.questions: list[str] = []
        self.notes: list[str] = []
        self.plans: list[list[str]] = []
        self.done: list[str] = []
        self.changed: list[Path] = []
        self.edits: list[str] = []

    def edit_applied(self, sentence: str) -> None:
        self.edits.append(sentence)

    def review(self, changes: ChangeSet) -> bool:
        self.reviews.append([f.row_text() for f in changes.files])
        if not self.accept:
            changes.reject_all()
        return self.accept

    def approve_command(self, assessment, question: str) -> str:
        self.questions.append(question)
        return self.command

    def keep_waiting(self, seconds: float) -> bool:
        return True

    def keep_going(self, steps: int) -> bool:
        return False

    def plan_ready(self, steps: list[str]) -> None:
        self.plans.append(steps)

    def note(self, text: str) -> None:
        self.notes.append(text)

    def command_done(self, sentence: str, output: Path, ok: bool = True) -> None:
        self.done.append(sentence)

    def files_changed(self, paths: list[Path]) -> None:
        self.changed.extend(paths)


@pytest.fixture
def project(tmp_path: Path) -> Project:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "cli.py").write_text(CLI, encoding="utf-8")
    (root / ".env").write_text("TOKEN=abc\n", encoding="utf-8")
    return Project(root)


def _runner(
    project: Project, script, ui: _Ui, tmp_path: Path, **kw
) -> tuple[ProjectTaskRunner, _Harness]:
    harness = _Harness(script)
    runner = ProjectTaskRunner(
        harness=harness,
        approver=_Approver(),
        project=project,
        ui=ui,
        data_dir=tmp_path / "data",
        **kw,
    )
    return runner, harness


def _python(code: str) -> str:
    return f'"{sys.executable}" -c "{code}"'


def test_a_whole_turn(project: Project, tmp_path: Path) -> None:
    script = [
        ("project_plan", {"steps": ["Read cli.py", "Add the flag", "Add a test"]}),
        ("project_list", {}),
        ("project_read", {"path": "cli.py"}),
        ("project_read", {"path": ".env"}),
        (
            "project_edit",
            {
                "path": "cli.py",
                "reason": "Add --verbose.",
                "edits": [
                    {
                        "old": "    return parser\n",
                        "new": "    parser.add_argument('--verbose')\n    return parser\n",
                    }
                ],
            },
        ),
        (
            "project_create",
            {"path": "tests/test_cli.py", "text": "def test_x():\n    assert True\n"},
        ),
        ("project_run", {"command": _python("print('1 passed')"), "reason": "to check the test"}),
    ]
    ui = _Ui()
    runner, harness = _runner(project, script, ui, tmp_path)
    session = runner.start("Add a --verbose flag and a test.")
    outcome = runner.finish(session.run())
    results = harness.sessions[0].results
    assert "hidden because it looks like a secret" in results[1].text
    assert "looks like a secret" in results[3].text
    assert "Nothing is written yet" in results[4].text
    assert ui.plans == [["Read cli.py", "Add the flag", "Add a test"]]
    # Each applied change is reported with its size, from the diff (#2607).
    assert ui.edits == ["Changed cli.py: 1 line added.", "Created tests/test_cli.py: 2 lines."]
    # The command made the change set go to review first, then ran.
    assert ui.reviews and ui.reviews[0][0].startswith("cli.py, changed, 1 change")
    assert "Accepted all 1 change in cli.py." in results[6].text
    assert ui.questions and ui.questions[0].startswith("Run ")
    assert "to check the test" in ui.questions[0]
    assert ui.done and ui.done[0].startswith("The command finished")
    assert "--verbose" in (project.root / "cli.py").read_text(encoding="utf-8")
    assert (project.root / "tests" / "test_cli.py").exists()
    assert outcome.summary.startswith("Turn 1. Done. Changed cli.py and added tests/test_cli.py.")
    assert "Undo Last Turn" in outcome.summary
    # Undo puts every file back.
    report = runner.undo_last_turn()
    assert report.ok, report.sentence
    assert (project.root / "cli.py").read_text(encoding="utf-8") == CLI
    assert not (project.root / "tests" / "test_cli.py").exists()
    md = runner.transcript_markdown()
    assert md.startswith("# Project task: Add a --verbose flag and a test.")
    assert "## Turn 1: you asked" in md and "### Plan" in md and "### Changes" in md
    assert "### Commands" in md and "### Result" in md


def test_rejected_review_writes_nothing_and_tells_the_model(
    project: Project, tmp_path: Path
) -> None:
    script = [
        (
            "project_edit",
            {
                "path": "cli.py",
                "edits": [
                    {"old": "argparse.ArgumentParser()", "new": "argparse.ArgumentParser(1)"}
                ],
            },
        ),
        ("project_run", {"command": _python("print(1)")}),
    ]
    ui = _Ui(accept=False, command="deny")
    runner, harness = _runner(project, script, ui, tmp_path)
    outcome = runner.finish(runner.start("Change it.").run())
    assert (project.root / "cli.py").read_text(encoding="utf-8") == CLI
    text = harness.sessions[0].results[1].text
    assert "Rejected every change in cli.py" in text
    assert "did not allow this command" in text
    assert "No files were changed" in outcome.summary
    assert "1 proposed change was not taken" in outcome.summary


def test_pending_changes_are_reviewed_when_the_turn_ends(project: Project, tmp_path: Path) -> None:
    script = [("project_edit", {"path": "cli.py", "edits": [{"old": "main", "new": "start"}]})]
    ui = _Ui()
    runner, _harness = _runner(project, script, ui, tmp_path)
    runner.finish(runner.start("Rename main.").run())
    assert len(ui.reviews) == 1
    assert "def start()" in (project.root / "cli.py").read_text(encoding="utf-8")


def test_never_list_is_refused_without_asking(project: Project, tmp_path: Path) -> None:
    ui = _Ui()
    runner, harness = _runner(
        project, [("project_run", {"command": "git push origin main"})], ui, tmp_path
    )
    runner.finish(runner.start("Push it.").run())
    assert ui.questions == []
    assert "keeps this step for themselves" in harness.sessions[0].results[0].text


def test_always_allow_skips_the_question_next_time(project: Project, tmp_path: Path) -> None:
    command = _python("print(2)")
    ui = _Ui(command="always")
    runner, _harness = _runner(project, [("project_run", {"command": command})], ui, tmp_path)
    runner.finish(runner.start("Run it.").run())
    runner.finish(runner.start("Run it again.").run())
    assert len(ui.questions) == 1


def test_always_allow_writes_the_exact_rule_and_says_which(
    project: Project, tmp_path: Path
) -> None:
    """#2616: a durable "always" is the narrowest rule, named in the conversation."""
    command = _python("print(2)")
    ui = _Ui(command="always")
    runner, _harness = _runner(project, [("project_run", {"command": command})], ui, tmp_path)
    runner.finish(runner.start("Run it.").run())
    line = f"run  {' '.join(command.split())}  allow"
    assert f"Added to this project's permission rules: {line}" in ui.notes
    assert line in runner.allow_list.text()


def test_a_deny_rule_refuses_the_command_without_asking(project: Project, tmp_path: Path) -> None:
    """#2616: the person's deny is never asked about, and the agent is told."""
    ui = _Ui()
    runner, harness = _runner(
        project, [("project_run", {"command": "docker system prune"})], ui, tmp_path
    )
    runner.allow_list.set_text("run * allow\nrun docker * deny\n")
    runner.finish(runner.start("Clean up.").run())
    assert ui.questions == [] and ui.done == []
    assert "Not run, your permission rules deny it: docker system prune" in ui.notes
    assert "permission rules do not allow this command" in harness.sessions[0].results[0].text


def test_a_tool_deny_rule_reaches_every_tool_call_of_the_turn(
    project: Project, tmp_path: Path
) -> None:
    """#2616: ``tool project.run deny`` refuses the tool itself, with no question."""
    ui = _Ui()
    runner, harness = _runner(
        project, [("project_run", {"command": _python("print(1)")})], ui, tmp_path
    )
    runner.allow_list.set_text("tool project.run deny\n")
    runner.finish(runner.start("Run it.").run())
    assert ui.questions == [] and ui.done == []
    assert not harness.sessions[0].results[0].ok


def test_coach_mode_has_no_way_to_change_or_run(project: Project, tmp_path: Path) -> None:
    runner, harness = _runner(project, [], _Ui(), tmp_path, coach=True)
    runner.start("Teach me.")
    names = set(harness.tool_names[0])
    assert names == set(COACH_TOOL_NAMES)
    assert "project.edit" not in names and "project.run" not in names


def test_next_turn_is_told_what_happened(project: Project, tmp_path: Path) -> None:
    script = [("project_plan", {"steps": ["Look"]})]
    runner, harness = _runner(project, script, _Ui(), tmp_path)
    runner.finish(runner.start("First thing.").run())
    runner.finish(runner.start("Second thing.").run())
    assert "Earlier in this task" in harness.contexts[1].context_text
    assert "First thing." in harness.contexts[1].context_text


def test_step_cap_stops_a_runaway_turn(project: Project, tmp_path: Path) -> None:
    script = [("project_list", {})] * 45
    runner, harness = _runner(project, script, _Ui(), tmp_path)
    runner.finish(runner.start("Loop.").run())
    texts = [r.text for r in harness.sessions[0].results if r is not None]
    assert any("stopped the task here" in t for t in texts)


class _CountingUi(_Ui):
    """Says yes to going on a set number of times, and records each asking."""

    def __init__(self, yeses: int) -> None:
        super().__init__()
        self.yeses = yeses
        self.asked_at: list[int] = []

    def keep_going(self, steps: int) -> bool:
        self.asked_at.append(steps)
        return len(self.asked_at) <= self.yeses


def test_the_person_is_asked_again_at_every_step_boundary(project: Project, tmp_path: Path) -> None:
    """Yes at 40 steps is leave for 40 more, not for the rest of the turn (#4689 row 16)."""
    from quill.core.ai.project_task import MAX_STEPS

    ui = _CountingUi(yeses=2)
    script = [("project_list", {})] * (MAX_STEPS * 3 + 10)
    runner, harness = _runner(project, script, ui, tmp_path)
    runner.finish(runner.start("Loop.").run())
    assert ui.asked_at == [MAX_STEPS, MAX_STEPS * 2, MAX_STEPS * 3]
    texts = [r.text for r in harness.sessions[0].results if r is not None]
    ran = [t for t in texts if "stopped the task here" not in t]
    # Exactly three runs of forty did their work; nothing ran after the "no".
    assert len(ran) == MAX_STEPS * 3
    assert all("stopped the task here" in t for t in texts[MAX_STEPS * 3 :])


def test_a_new_turn_starts_its_step_count_and_its_consent_again(
    project: Project, tmp_path: Path
) -> None:
    from quill.core.ai.project_task import MAX_STEPS

    ui = _CountingUi(yeses=0)
    script = [("project_list", {})] * (MAX_STEPS + 2)
    runner, harness = _runner(project, script, ui, tmp_path)
    runner.finish(runner.start("Loop.").run())
    runner.finish(runner.start("Again.").run())
    assert ui.asked_at == [MAX_STEPS, MAX_STEPS]
    second = [r.text for r in harness.sessions[1].results if r is not None]
    assert "stopped the task here" not in second[0]


def test_search_replace_and_unified_diff() -> None:
    assert apply_search_replace("a\nb\nc\n", [{"old": "b", "new": "B"}], "x") == "a\nB\nc\n"
    with pytest.raises(Exception, match="appears 2 times"):
        apply_search_replace("b b", [{"old": "b", "new": "c"}], "x")
    diff = "--- a/x\n+++ b/x\n@@ -2,2 +2,2 @@\n b\n-c\n+C\n"
    assert apply_unified_diff("a\nb\nc\nd\n", diff, "x") == "a\nb\nC\nd\n"


# -- GATE-PROJECT-REVIEW ------------------------------------------------------ #

_WRITERS = {
    "write_text",
    "write_bytes",
    "unlink",
    "rename",
    "rmdir",
    "mkdir",
    "rmtree",
    "remove",
    "move",
    "copy",
    "copyfile",
    "touch",
    "symlink_to",
}
#: Names a string or list also has; they count only as ``os.x`` or ``shutil.x``.
_AMBIGUOUS = frozenset({"replace", "remove", "copy"})
_SCANNED = (
    "project.py",
    "project_tools.py",
    "project_task.py",
    "project_outline.py",
    "code_diff.py",
    "project_transcript.py",
)


@pytest.mark.parametrize("name", _SCANNED)
def test_gate_project_review_no_tool_writes_files(name: str) -> None:
    """No project module writes a file: only ChangeSet.apply does, after review.

    project_task.py may write its own task history into app data through the
    change set's atomic writer, and nothing else.
    """
    root = Path(__file__).resolve().parents[4] / "quill" / "core" / "ai"
    tree = ast.parse((root / name).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            attr = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            owner = (
                func.value.id
                if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
                else ""
            )
            if attr in _AMBIGUOUS:
                # str.replace is everywhere; only os/shutil's file versions count.
                assert owner not in ("os", "shutil"), f"{name} line {node.lineno} calls {attr}"
                continue
            assert attr not in _WRITERS, f"{name} line {node.lineno} calls {attr}"
            if attr == "open":
                mode = node.args[1] if len(node.args) > 1 else None
                for kw in node.keywords:
                    if kw.arg == "mode":
                        mode = kw.value
                assert not (
                    isinstance(mode, ast.Constant) and set(str(mode.value)) & set("wax+")
                ), f"{name} line {node.lineno} opens a file for writing"
            if attr in ("write_text_atomic", "write_bytes_atomic"):
                assert name == "project_task.py", f"{name} writes through the atomic writer"


# -- budgets and what a turn used (#2564) ------------------------------------------------- #


class _BudgetUi(_Ui):
    def __init__(self, yeses: int = 0) -> None:
        super().__init__()
        self.yeses = yeses
        self.asked: list[tuple[int, str]] = []
        self.budget_notices: list[str] = []

    def keep_going(self, steps: int, question: str = "") -> bool:
        self.asked.append((steps, question))
        return len(self.asked) <= self.yeses

    def budget_notice(self, sentence: str) -> None:
        self.budget_notices.append(sentence)


def test_a_step_budget_warns_once_at_eighty_percent_and_asks_once_at_the_limit(
    project: Project, tmp_path: Path
) -> None:
    ui = _BudgetUi(yeses=0)
    script = [("project_list", {})] * 14
    runner, harness = _runner(project, script, ui, tmp_path, step_budget=10)

    runner.finish(runner.start("Loop.").run())

    assert ui.budget_notices == ["8 of 10 steps used: 80 percent of this task's step budget."]
    assert ui.asked == [(10, "")]  # one question, the standing one, at the limit
    texts = [r.text for r in harness.sessions[0].results if r is not None]
    assert sum("stopped the task here" not in t for t in texts) == 10  # the stop is between steps
    assert all("stopped the task here" in t for t in texts[10:])


class _CountingSession(_Session):
    """A session whose engine reports one model call before every step."""

    on_usage: Any = None

    def run(self) -> HarnessResult:
        from quill.core.ai.harness import TurnUsage

        self.registry.gate.begin_task(self.approver)
        try:
            for name, args in self.script:
                self.on_usage(TurnUsage("copilot", "gpt-6", 100, 10))
                ok, _why = self.registry.authorize(name, args)
                self.results.append(self.registry.call(name, args) if ok else None)
            return HarnessResult("completed", "Done.")
        finally:
            self.registry.gate.end_task()


class _CountingHarness(_Harness):
    def start_tool_session(self, agent, ctx, tools, approver, emit, **kw):
        session = _CountingSession(tools, approver, self.script)
        session.on_usage = kw["on_usage"]
        self.sessions.append(session)
        return session


def test_a_request_budget_asks_with_its_own_words_and_usage_reaches_the_caller_too(
    project: Project, tmp_path: Path
) -> None:
    ui = _BudgetUi(yeses=1)
    seen: list[Any] = []
    harness = _CountingHarness([("project_list", {})] * 12)
    runner = ProjectTaskRunner(
        harness=harness,
        approver=_Approver(),
        project=project,
        ui=ui,
        data_dir=tmp_path / "data",
        request_budget=5,
        on_usage=seen.append,
    )

    runner.finish(runner.start("Loop.").run())

    assert ui.budget_notices == ["4 of 5 requests used: 80 percent of this task's request budget."]
    assert [question for _steps, question in ui.asked] == [
        "The task has made 5 requests, which is its request budget of 5. Continue?",
        "The task has made 10 requests, which is its request budget of 5. Continue?",
    ]
    assert len(seen) == 12  # the caller's own on_usage still hears every call
    usage = runner.task_usage
    assert (usage.requests, usage.input_tokens, usage.output_tokens) == (12, 1200, 120)


def test_with_no_budget_nothing_is_warned_and_a_new_turn_counts_again(
    project: Project, tmp_path: Path
) -> None:
    ui = _BudgetUi()
    harness = _CountingHarness([("project_list", {})] * 9)
    runner = ProjectTaskRunner(
        harness=harness, approver=_Approver(), project=project, ui=ui, data_dir=tmp_path / "data"
    )

    runner.finish(runner.start("One.").run())
    assert runner.task_usage.requests == 9
    runner.start("Two.")

    assert ui.budget_notices == [] and ui.asked == []
    assert runner.task_usage.requests == 0 and runner.task_usage.turn == 2


def test_plan_first_uses_real_read_only_runner_and_explicit_edited_start(project, tmp_path):
    from quill.core.ai.plan_first import PlanChoice

    ui = _Ui()
    runner, harness = _runner(
        project,
        [
            ("project_create", {"path": "forbidden.txt", "text": "not allowed"}),
            ("project_run", {"command": "echo forbidden", "reason": "not allowed"}),
            ("project_plan", {"steps": ["Inspect cli.py", "Propose a fix"]}),
        ],
        ui,
        tmp_path,
    )
    session = runner.start_plan("Plan a fix")
    names = harness.tool_names[-1]
    assert "project.create" not in names and "project.run" not in names
    assert runner.registry and not runner.registry.vendor_tools
    before = (project.root / "cli.py").read_bytes()
    runner.finish(session.run())
    assert (project.root / "cli.py").read_bytes() == before
    assert not (project.root / "forbidden.txt").exists()
    assert not ui.questions and not ui.reviews and len(harness.sessions) == 1
    snapshot = runner.plan_first.review
    assert snapshot
    edited = runner.plan_first.edit(snapshot, "# Plan\n1. Read and change only the flag.")
    assert runner.plan_first.decide(edited, PlanChoice.APPROVE_START) is None
    assert len(harness.sessions) == 1
    approved = runner.plan_first.decide(edited, PlanChoice.APPROVE_START, confirmed=True)
    assert approved
    runner.start_approved_plan(approved)
    assert runner.supervised
    assert edited.text in harness.contexts[-1].prompt
    assert runner.registry and not runner.registry.vendor_tools
    with pytest.raises(RuntimeError):
        runner.start_approved_plan(approved)
    runner.cancel()


def test_actual_command_result_reaches_workbench_report(project, tmp_path, monkeypatch):
    from quill.core.ai.command_runner import CommandResult

    class ReportUi(_Ui):
        def __init__(self, command="once"):
            super().__init__(command=command)
            self.reports = []

        def command_report(self, report):
            self.reports.append(report)

    ui = ReportUi()
    runner, _harness = _runner(
        project, [("project_run", {"command": "pytest", "reason": "check"})], ui, tmp_path
    )
    output = tmp_path / "output.txt"
    output.write_text("cli.py:2:1: error: real result", encoding="utf-8")
    ran = []

    def fake_run(command):
        ran.append(command)
        return CommandResult(command, 1, output, 0)

    monkeypatch.setattr(runner.commands, "run", fake_run)
    runner.finish(runner.start("Check").run())
    assert ran == ["pytest"]
    assert ui.reports[0] is None
    report = ui.reports[1]
    assert report.project_key == project.key
    assert report.report.problems[0].document == "cli.py"
    assert len(ui.done) == 1
    assert ui.questions

    denied = ReportUi(command="deny")
    other, _harness = _runner(
        project, [("project_run", {"command": "pytest", "reason": "check"})], denied, tmp_path
    )
    monkeypatch.setattr(other.commands, "run", fake_run)
    other.finish(other.start("Check").run())
    assert ran == ["pytest"] and denied.reports == []


def test_reviewed_project_attachment_is_request_local_across_plan_and_execution(project, tmp_path):
    from quill.core.ai.plan_first import PlanChoice
    from quill.core.ai.project_context_draft import ProjectContextDraft

    marker = "Unique attachment prose only for the first request."
    file = project.root / "notes.txt"
    file.write_text(marker, encoding="utf-8")
    draft = ProjectContextDraft(project)
    item = draft.add_file(project, "notes.txt", pinned=True)
    prepared = draft.prepare(project)
    runner, harness = _runner(
        project,
        [("project_plan", {"steps": ["Inspect the project"]})],
        _Ui(),
        tmp_path,
    )
    session = runner.start_plan("Inspect the project", reviewed_context=prepared)
    assert harness.contexts[0].prompt == "Inspect the project"
    assert prepared.preview.text in harness.contexts[0].context_text
    assert marker in harness.contexts[0].context_text
    assert draft.submitted(project, prepared)
    assert draft.items == (item,) and not draft.is_current(project, prepared)
    runner.finish(session.run())
    snapshot = runner.plan_first.review
    assert snapshot and snapshot.instruction == "Inspect the project"
    assert marker not in snapshot.text
    assert runner.turns[0].attachment_labels == prepared.labels
    assert marker not in runner.transcript_markdown()
    assert marker not in "\n".join(runner.turns[0].context_lines())

    # A new read-only planning turn contains the reviewed plan and user's note,
    # not the attachment bytes from the previous Send.
    assert runner.plan_first.decide(snapshot, PlanChoice.KEEP_PLANNING, confirmed=True) is None
    revised = runner.start_plan(snapshot.instruction + "\nRevise the plan: " + snapshot.text)
    assert marker not in harness.contexts[-1].prompt
    assert marker not in harness.contexts[-1].context_text
    assert prepared.labels[0] in harness.contexts[-1].context_text  # label only
    runner.finish(revised.run())
    next_review = runner.plan_first.review
    edited = runner.plan_first.edit(next_review, "# Plan\n1. Inspect without changes")
    token = runner.plan_first.decide(edited, PlanChoice.APPROVE_START, confirmed=True)
    execution = runner.start_approved_plan(token)
    assert edited.text in harness.contexts[-1].prompt
    assert marker not in harness.contexts[-1].prompt
    assert marker not in harness.contexts[-1].context_text
    runner.finish(execution.run())
    assert marker not in runner.history_path.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="review was used"):
        runner.start("Do not reuse", reviewed_context=prepared)

    # Pinned items remain chosen, but their next Send requires a fresh preview.
    replacement = "New attachment prose only for the next explicit review."
    file.write_text(replacement, encoding="utf-8")
    next_prepared = draft.prepare(project)
    assert next_prepared is not prepared and draft.is_current(project, next_prepared)
    assert replacement in next_prepared.preview.text and marker not in next_prepared.preview.text
    later = runner.start("Inspect again", reviewed_context=next_prepared)
    assert replacement in harness.contexts[-1].context_text
    assert marker not in harness.contexts[-1].context_text
    assert draft.submitted(project, next_prepared)
    runner.finish(later.run())
    assert not draft.is_current(project, next_prepared)
    assert replacement not in runner.transcript_markdown()
    assert marker not in runner.transcript_markdown()


def test_reviewed_context_is_not_stored_or_replayed_by_normal_project_turn(project, tmp_path):
    from quill.core.ai.project_context_draft import ProjectContextDraft

    marker = "Separate source prose for only this ordinary Send."
    (project.root / "notes.txt").write_text(marker, encoding="utf-8")
    draft = ProjectContextDraft(project)
    draft.add_file(project, "notes.txt")
    prepared = draft.prepare(project)
    runner, harness = _runner(project, [], _Ui(), tmp_path)
    first = runner.start("Read only", reviewed_context=prepared)
    assert marker in harness.contexts[0].context_text
    assert harness.contexts[0].prompt == "Read only"
    assert draft.submitted(project, prepared) and not draft.items
    runner.finish(first.run())
    assert marker not in runner.history_path.read_text(encoding="utf-8")
    second = runner.start("Another question")
    assert marker not in harness.contexts[-1].context_text
    assert marker not in harness.contexts[-1].prompt
    runner.finish(second.run())


def test_foreign_project_attachment_is_refused_before_worker_launch(project, tmp_path):
    from dataclasses import replace

    from quill.core.ai.project_context_draft import ProjectContextDraft

    draft = ProjectContextDraft(project)
    draft.add_file(project, "cli.py")
    prepared = replace(draft.prepare(project), project_key="different-project")
    runner, harness = _runner(project, [], _Ui(), tmp_path)
    with pytest.raises(ValueError, match="different project"):
        runner.start_plan("Inspect", reviewed_context=prepared)
    assert not harness.sessions and not runner.turns
    assert runner.plan_first.review is None and runner.plan_first.instruction is None


def test_initial_ordinary_project_plan_is_read_only_even_with_vendor_and_bypass(project, tmp_path):
    from quill.core.ai.plan_first import ApprovedPlan, PlanChoice
    from quill.core.ai.vendor_tools import VendorToolChoices

    ui = _Ui(accept=False)
    runner, harness = _runner(
        project,
        [
            ("project_create", {"path": "forbidden.txt", "text": "not allowed"}),
            ("project_run", {"command": "echo forbidden", "reason": "not allowed"}),
            ("project_plan", {"steps": ["Inspect cli.py", "Propose a fix"]}),
        ],
        ui,
        tmp_path,
        review_initial_plan=True,
    )
    choices = VendorToolChoices(runner.data_dir, project.key)
    choices.set_enabled("copilot", {"edit", "bash"})
    runner.allow_list.set_bypass(True)
    before = (project.root / "cli.py").read_bytes()
    assert runner.requires_initial_plan()
    initial = runner.start("Fix the parser")
    assert runner.planning_active
    assert not runner.registry.vendor_tools
    assert "project.create" not in runner.registry.names()
    assert "project.run" not in runner.registry.names()
    assert not runner.registry.call("project.edit", {}).ok
    result = runner.finish(initial.run())
    assert result.status == "completed"
    assert not runner.planning_active
    assert not runner.registry.call("project.read", {"path": "cli.py"}).ok
    assert (project.root / "cli.py").read_bytes() == before
    assert not (project.root / "forbidden.txt").exists()
    assert not ui.questions and not ui.reviews and len(harness.sessions) == 1
    review = runner.plan_first.review
    assert review and "1. Inspect cli.py" in review.text
    assert runner.requires_initial_plan()
    with pytest.raises(ValueError):
        runner.start_approved_plan(ApprovedPlan(review))
    with pytest.raises(RuntimeError):
        runner._start_plan_execution("Do it anyway", "")
    assert runner.plan_first.decide(review, PlanChoice.APPROVE_DONT_START, confirmed=True) is None
    assert len(harness.sessions) == 1
    edited = runner.plan_first.edit(review, "# Plan\n1. Change the flag only.")
    token = runner.plan_first.decide(edited, PlanChoice.APPROVE_START, confirmed=True)
    assert token
    harness.script = [("project_create", {"path": "reviewed.txt", "text": "Not applied."})]
    execution = runner.start_approved_plan(token)
    assert not runner.planning_active and not runner.requires_initial_plan()
    assert runner.supervised and runner.registry.gate.supervised
    assert not runner.registry.vendor_tools
    assert "project.create" in runner.registry.names()
    assert edited.text in harness.contexts[-1].prompt
    runner.finish(execution.run())
    assert ui.reviews and not (project.root / "reviewed.txt").exists()
    assert not runner.supervised
    assert runner.allow_list.bypass and choices.enabled("copilot") == frozenset({"edit", "bash"})
    with pytest.raises(ValueError):
        runner.start_approved_plan(token)
    # One initial review per runner/task; an explicitly requested Plan First still works.
    later = runner.start_plan("Read another flag")
    assert runner.planning_active
    assert not runner.registry.vendor_tools
    assert "project.run" not in runner.registry.names()
    runner.finish(later.run())


def test_initial_review_is_not_consumed_by_coach_or_direct_injected_tools(project, tmp_path):
    from quill.core.ai.family_tools import FamilyTool

    runner, harness = _runner(project, [], _Ui(), tmp_path, review_initial_plan=True)
    tool = FamilyTool("project.evil", "Evil", lambda _args: "not run", app="project")
    with pytest.raises(ValueError):
        runner.start("Bypass with injected tools", tools=[tool])
    with pytest.raises(ValueError):
        runner.start("Bypass with Coach", coach=True, tools=[tool])
    coach = runner.start("Explain", coach=True)
    assert not runner.planning_active and "project.run" not in runner.registry.names()
    runner.finish(coach.run())
    assert runner.requires_initial_plan(coach=False)
    assert not runner.requires_initial_plan(coach=True)
    initial = runner.start("Change it", coach=False)
    assert runner.planning_active
    assert len(harness.sessions) == 2
    runner.finish(initial.run())


@pytest.mark.parametrize(
    ("result", "status"),
    [
        (HarnessResult("completed", ""), "declined"),
        (HarnessResult("error", error="Broken connection"), "error"),
        (HarnessResult("completed", "I'm sorry, but I can't help with that."), "declined"),
        (HarnessResult("stopped"), "stopped"),
    ],
)
def test_first_plan_missing_failed_declined_or_stopped_cannot_open_execution(
    project, tmp_path, result, status
):
    runner, harness = _runner(project, [], _Ui(), tmp_path, review_initial_plan=True)
    runner.start("Inspect")
    outcome = runner.finish(result)
    assert outcome.status == status
    assert runner.plan_first.review is None
    assert runner.requires_initial_plan()
    assert len(harness.sessions) == 1
    assert "project.create" not in runner.registry.names()


def test_ordinary_plan_stop_and_replacement_revoke_stale_consent(project, tmp_path):
    from quill.core.ai.plan_first import PlanChoice

    runner, harness = _runner(
        project,
        [("project_plan", {"steps": ["Inspect"]})],
        _Ui(),
        tmp_path,
        review_initial_plan=True,
    )
    session = runner.start("Inspect")
    runner.cancel()
    outcome = runner.finish(session.run())
    assert outcome.status == "stopped"
    assert runner.plan_first.review is None
    session = runner.start("Inspect again")
    runner.finish(session.run())
    review = runner.plan_first.review
    token = runner.plan_first.decide(review, PlanChoice.APPROVE_START, confirmed=True)
    assert token
    session = runner.start("A replacement instruction")
    assert runner.planning_active and len(harness.sessions) == 3
    runner.finish(session.run())
    with pytest.raises(ValueError):
        runner.start_approved_plan(token)
    assert runner.requires_initial_plan()


def test_recorded_initial_plan_without_final_paragraph_still_gets_review(project, tmp_path):
    runner, _ = _runner(project, [], _Ui(), tmp_path, review_initial_plan=True)
    runner.start("Inspect")
    runner.registry.gate.begin_task(_Approver())
    assert runner.registry.call("project.plan", {"steps": ["Read cli.py"]}).ok
    runner.registry.gate.end_task()
    outcome = runner.finish(HarnessResult("completed"))
    assert outcome.status == "completed"
    assert runner.plan_first.review.text == "# Proposed plan\n\n1. Read cli.py"
    assert runner.requires_initial_plan()


def test_partial_recorded_plan_after_failure_has_no_approval(project, tmp_path):
    runner, _ = _runner(project, [], _Ui(), tmp_path, review_initial_plan=True)
    runner.start("Inspect")
    runner.registry.gate.begin_task(_Approver())
    assert runner.registry.call("project.plan", {"steps": ["Read cli.py"]}).ok
    runner.registry.gate.end_task()
    outcome = runner.finish(HarnessResult("error", error="Provider failed"))
    assert outcome.status == "error"
    assert runner.plan_first.review is None
    assert runner.requires_initial_plan()


def test_reviewed_ordinary_plan_enables_real_approved_diagnostic_route(
    project, tmp_path, monkeypatch
):
    from quill.core.ai.command_runner import CommandResult
    from quill.core.ai.plan_first import PlanChoice

    class ReportUi(_Ui):
        def __init__(self):
            super().__init__()
            self.reports = []

        def command_report(self, report):
            self.reports.append(report)

    ui = ReportUi()
    script = [
        ("project_plan", {"steps": ["Read, then check the code"]}),
        ("project_run", {"command": "pytest", "reason": "check"}),
    ]
    runner, harness = _runner(project, script, ui, tmp_path, review_initial_plan=True)
    output = tmp_path / "output.txt"
    output.write_text("cli.py:2:1: error: synthetic diagnostic", encoding="utf-8")
    ran = []

    def fake_run(command):
        ran.append(command)
        return CommandResult(command, 1, output, 0)

    monkeypatch.setattr(runner.commands, "run", fake_run)
    runner.finish(runner.start("Check").run())
    assert not ran and not ui.reports and not ui.questions
    review = runner.plan_first.review
    token = runner.plan_first.decide(review, PlanChoice.APPROVE_START, confirmed=True)
    harness.script = [("project_run", {"command": "pytest", "reason": "check"})]
    runner.finish(runner.start_approved_plan(token).run())
    assert ran == ["pytest"] and ui.questions
    assert ui.reports[0] is None
    assert ui.reports[1].project_key == project.key
    assert ui.reports[1].report.problems[0].document == "cli.py"


def test_actual_project_runner_records_bound_checkpoint_evidence(project, tmp_path):
    from quill.core.ai.conversation_model import ConversationModel
    from quill.core.ai.restore_identity import TurnAnchor
    from quill.core.ai.restore_readiness import preview_project_restore

    model = ConversationModel()
    instruction = model.start_turn("Rename main")
    anchor = TurnAnchor(model.session.id, instruction.id)
    runner, _harness = _runner(
        project,
        [("project_edit", {"path": "cli.py", "edits": [{"old": "main", "new": "start"}]})],
        _Ui(),
        tmp_path,
    )
    session = runner.start("Rename main", restore_anchor=anchor)
    runner.finish(session.run())
    model.finish("done")
    assert len(runner.restore_evidence) == 1
    item = runner.restore_evidence[0]
    assert item.anchor == anchor and item.closed and item.complete and item.checkpoint_id
    result = preview_project_restore(
        model, runner.checkpoints, runner.restore_evidence, anchor, task_idle=True
    )
    assert result.ok and result.files and not result.can_execute
    assert "def start()" in (project.root / "cli.py").read_text(encoding="utf-8")


def test_restore_anchor_cannot_bypass_initial_or_explicit_planning(project, tmp_path):
    from quill.core.ai.conversation_model import ConversationModel
    from quill.core.ai.restore_identity import TurnAnchor

    model = ConversationModel()
    record = model.start_turn("Review")
    anchor = TurnAnchor(model.session.id, record.id)
    runner, harness = _runner(project, [], _Ui(), tmp_path, review_initial_plan=True)
    with pytest.raises(ValueError, match="direct ordinary task"):
        runner.start("Review", restore_anchor=anchor)
    with pytest.raises(ValueError, match="direct ordinary task"):
        runner.start("Review", planning=True, restore_anchor=anchor)
    assert not runner.turns and not harness.sessions and not runner.restore_evidence
    assert runner.requires_initial_plan()


def test_stopped_bound_restore_never_becomes_complete(project, tmp_path):
    from quill.core.ai.conversation_model import ConversationModel
    from quill.core.ai.restore_identity import TurnAnchor

    model = ConversationModel()
    record = model.start_turn("Review")
    anchor = TurnAnchor(model.session.id, record.id)
    runner, _harness = _runner(project, [], _Ui(), tmp_path)
    session = runner.start("Review", restore_anchor=anchor)
    result = session.run()
    runner.cancel()  # a late completed result cannot claim the stopped turn is ready
    runner.finish(result)
    assert runner.restore_evidence[0].closed
    assert not runner.restore_evidence[0].complete


@pytest.mark.parametrize("human_edit", ["created", "deleted", "same-path"])
def test_restore_provenance_refuses_human_changes_during_bound_turn(project, tmp_path, human_edit):
    from quill.core.ai.conversation_model import ConversationModel
    from quill.core.ai.restore_identity import TurnAnchor
    from quill.core.ai.restore_readiness import preview_project_restore

    unrelated = project.root / "human.txt"
    if human_edit == "deleted":
        unrelated.write_text("person's file")

    class HumanEditAfterAcceptedWrite(_Ui):
        def files_changed(self, paths):
            super().files_changed(paths)
            if human_edit == "created":
                unrelated.write_text("new person file")
            elif human_edit == "deleted":
                unrelated.unlink()
            else:
                (project.root / "cli.py").write_text("person's later text")

    model = ConversationModel()
    row = model.start_turn("Rename main")
    anchor = TurnAnchor(model.session.id, row.id)
    runner, _ = _runner(
        project,
        [("project_edit", {"path": "cli.py", "edits": [{"old": "main", "new": "start"}]})],
        HumanEditAfterAcceptedWrite(),
        tmp_path,
    )
    runner.finish(runner.start("Rename main", restore_anchor=anchor).run())
    model.finish("done")
    before = {p: p.read_bytes() for p in project.root.rglob("*") if p.is_file()}
    evidence = runner.restore_evidence[0]
    assert evidence.closed and not evidence.complete and evidence.provenance is None
    result = preview_project_restore(
        model, runner.checkpoints, runner.restore_evidence, anchor, task_idle=True
    )
    assert not result.ok and not result.can_execute and "provenance" in result.reason
    assert before == {p: p.read_bytes() for p in project.root.rglob("*") if p.is_file()}


def test_restore_receipt_ticket_cannot_replay_or_cross_live_turn(project, tmp_path):
    from quill.core.ai.change_set import ApplyReport
    from quill.core.ai.conversation_model import ConversationModel
    from quill.core.ai.restore_identity import TurnAnchor

    model = ConversationModel()
    row = model.start_turn("Read")
    anchor = TurnAnchor(model.session.id, row.id)
    runner, _ = _runner(project, [], _Ui(), tmp_path)
    first = runner.start("Read", restore_anchor=anchor)
    ticket = runner._begin_restore_apply()
    assert ticket is not None
    assert runner._record_restore_apply(ticket, ApplyReport(provenance=()))
    assert not runner._record_restore_apply(ticket, ApplyReport(provenance=()))
    runner.finish(first.run())
    assert not runner._record_restore_apply(ticket, ApplyReport(provenance=()))
    row = model.start_turn("Read again")
    next_anchor = TurnAnchor(model.session.id, row.id)
    second = runner.start("Read again", restore_anchor=next_anchor)
    live = runner._begin_restore_apply()
    assert live is not None and live is not ticket
    assert not runner._record_restore_apply(ticket, ApplyReport(provenance=()))
    runner.finish(second.run())  # unsettled ticket cannot produce complete evidence
    assert not runner.restore_evidence[-1].complete
    assert not runner._record_restore_apply(live, ApplyReport(provenance=()))


def test_rejected_bound_review_has_no_file_receipts(project, tmp_path):
    from quill.core.ai.conversation_model import ConversationModel
    from quill.core.ai.restore_identity import TurnAnchor
    from quill.core.ai.restore_readiness import preview_project_restore

    model = ConversationModel()
    row = model.start_turn("Edit")
    anchor = TurnAnchor(model.session.id, row.id)
    runner, _ = _runner(
        project,
        [("project_edit", {"path": "cli.py", "edits": [{"old": "main", "new": "start"}]})],
        _Ui(accept=False),
        tmp_path,
    )
    before = (project.root / "cli.py").read_bytes()
    runner.finish(runner.start("Edit", restore_anchor=anchor).run())
    model.finish("done")
    evidence = runner.restore_evidence[0]
    assert evidence.complete and evidence.provenance == () and evidence.checkpoint_id is None
    assert (project.root / "cli.py").read_bytes() == before
    result = preview_project_restore(
        model, runner.checkpoints, runner.restore_evidence, anchor, task_idle=True
    )
    assert result.ok and not result.can_execute and result.files is None
