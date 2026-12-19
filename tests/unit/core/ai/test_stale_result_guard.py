"""Nothing acts after Stop (#2622): late engine deliveries are discarded and logged.

A fake engine keeps delivering tool calls, approval requests and proposed
edits after Stop (and after the turn ended). Whatever point Stop lands on,
none of them reaches a handler, the change set, the command runner or an
approval question; each is written to the activity log instead.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.app_task import AppTaskRunner, AppTaskSpec
from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.family_tools import STALE_SENTENCE, FamilyTool, FamilyToolRegistry
from quill.core.ai.harness import HarnessCapabilities, HarnessResult
from quill.core.ai.permissions import PermissionBroker, PermissionCategory, RiskLevel
from quill.core.ai.project import Project
from quill.core.ai.project_task import ProjectTaskRunner
from quill.core.ai.tool_gateway import AgentIdentity


class _Approver:
    def __init__(self, on_ask: Any = None) -> None:
        self.asked: list[str] = []
        self.on_ask = on_ask

    def ask(self, tool: Any, summary: str) -> ApprovalChoice:
        self.asked.append(summary)
        if self.on_ask is not None:
            self.on_ask()
        return ApprovalChoice.ONCE


class _LateEngine:
    """Runs a script; presses Stop (through *stop*) before step *stop_at*."""

    def __init__(self, registry: FamilyToolRegistry, approver: Any, script, stop_at: int) -> None:
        self.registry = registry
        self.approver = approver
        self.script = script
        self.stop_at = stop_at
        self.stop: Any = None
        self.results: list[Any] = []

    @property
    def session_id(self) -> str:
        return "late"

    def run(self) -> HarnessResult:
        self.registry.gate.begin_task(self.approver)
        try:
            for index, (name, args) in enumerate(self.script):
                if index == self.stop_at:
                    self.stop()
                ok, why = self.registry.authorize(name, args)
                self.results.append(self.registry.call(name, args) if ok else why)
            return HarnessResult("cancelled" if self.stop_at < len(self.script) else "completed")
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

    def __init__(self, script, stop_at: int) -> None:
        self.script = script
        self.stop_at = stop_at
        self.sessions: list[_LateEngine] = []

    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(app_tools=True)

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kw):
        session = _LateEngine(tools, approver, self.script, self.stop_at)
        self.sessions.append(session)
        return session


def _stale(log: ActivityLog) -> list[str]:
    return [e.summary for e in log.all() if e.kind == "stale_result_discarded"]


# -- the registry itself ---------------------------------------------------------- #


def _registry(tmp_path: Path, ran: list[str]) -> tuple[FamilyToolRegistry, ActivityLog]:
    log = ActivityLog(tmp_path / "activity.json")
    registry = FamilyToolRegistry(
        PermissionBroker(), log, AgentIdentity("t", RiskLevel.LOW), app_scope="radio"
    )
    registry.register_app(
        "radio",
        [
            FamilyTool(
                name="radio.schedule",
                description="Schedule a recording.",
                handler=lambda _a: ran.append("scheduled") or "Scheduled.",
                app="radio",
                category=PermissionCategory.SCHEDULE,
                mutating=True,
            )
        ],
    )
    return registry, log


def test_after_stop_a_call_is_discarded_logged_and_never_asked(tmp_path: Path) -> None:
    ran: list[str] = []
    registry, log = _registry(tmp_path, ran)
    approver = _Approver()
    registry.gate.begin_task(approver)
    before = registry.guard.generation
    registry.stop()
    assert registry.guard.generation == before + 1 and registry.guard.closed
    assert registry.authorize("radio_schedule", {}) == (False, STALE_SENTENCE)
    result = registry.call("radio_schedule", {})
    assert not result.ok and result.text == STALE_SENTENCE
    assert registry.authorize_vendor("shell", "rm -rf build") is False
    assert ran == [] and approver.asked == [] and registry.calls == []
    assert len(_stale(log)) == 3
    assert all("the task was stopped" in line for line in _stale(log))


def test_a_call_under_an_older_generation_is_discarded(tmp_path: Path) -> None:
    ran: list[str] = []
    registry, log = _registry(tmp_path, ran)
    registry.gate.begin_task(_Approver())
    issued = registry.guard.generation
    assert registry.call("radio_schedule", {}).ok and not registry.guard.stale(issued)
    assert registry.guard.late("tool call", "radio.schedule", issued - 1)
    assert ran == ["scheduled"] and len(_stale(log)) == 1


def test_an_approval_answered_as_stop_is_pressed_runs_nothing(tmp_path: Path) -> None:
    ran: list[str] = []
    registry, log = _registry(tmp_path, ran)
    approver = _Approver(on_ask=registry.stop)  # Stop lands while the question is open
    registry.gate.begin_task(approver)
    result = registry.call("radio_schedule", {})
    assert approver.asked and not result.ok and ran == []
    assert len(_stale(log)) == 1


def test_the_turn_end_closes_the_generation_too(tmp_path: Path) -> None:
    ran: list[str] = []
    registry, log = _registry(tmp_path, ran)
    registry.end_turn()
    assert not registry.call("radio_schedule", {}).ok and ran == []
    assert "the turn had ended" in _stale(log)[0]


# -- across app tasks and project tasks: whatever step Stop lands on ------------------ #

_APP_SCRIPT = [("radio_schedule", {}), ("radio_schedule", {}), ("radio_schedule", {})]


@pytest.mark.parametrize("stop_at", range(len(_APP_SCRIPT) + 1))
def test_an_app_task_applies_nothing_after_stop(tmp_path: Path, stop_at: int) -> None:
    ran: list[str] = []
    tools = [
        FamilyTool(
            name="radio.schedule",
            description="Schedule a recording.",
            handler=lambda _a: ran.append("scheduled") or "Scheduled.",
            app="radio",
            category=PermissionCategory.SCHEDULE,
            mutating=True,
        )
    ]
    harness = _Harness(_APP_SCRIPT, stop_at)
    approver = _Approver()
    log = ActivityLog(tmp_path / "activity.json")
    spec = AppTaskSpec(app="radio", agent_id="radio-task", title="Record", instructions="Help.")
    runner = AppTaskRunner(harness, approver, spec, tools=lambda: tools, activity=log)
    session = runner.start("Record jazz")
    harness.sessions[0].stop = runner.cancel
    runner.finish(session.run())
    assert ran == ["scheduled"] * stop_at
    assert len(approver.asked) == stop_at
    assert len(_stale(log)) == len(_APP_SCRIPT) - stop_at
    # And whatever the engine sends after the turn's end is discarded as well.
    late = harness.sessions[0].registry.call("radio_schedule", {})
    assert not late.ok and len(ran) == stop_at


class _Ui:
    def __init__(self) -> None:
        self.reviews = 0
        self.questions: list[str] = []
        self.plans: list[list[str]] = []

    def review(self, changes: Any) -> bool:
        self.reviews += 1
        return True

    def approve_command(self, assessment: Any, question: str) -> str:
        self.questions.append(question)
        return "once"

    def keep_waiting(self, seconds: float) -> bool:
        return True

    def keep_going(self, steps: int) -> bool:
        return False

    def plan_ready(self, steps: list[str]) -> None:
        self.plans.append(steps)

    def note(self, text: str) -> None:
        pass

    def command_done(self, sentence: str, output: Path, ok: bool = True) -> None:
        pass

    def files_changed(self, paths: list[Path]) -> None:
        pass


_PROJECT_SCRIPT = [
    ("project_plan", {"steps": ["Write notes"]}),
    ("project_create", {"path": "notes.txt", "text": "hello\n"}),
    ("project_run", {"command": "echo hi", "reason": "to check"}),
]


@pytest.mark.parametrize("stop_at", range(len(_PROJECT_SCRIPT)))
def test_a_project_task_applies_nothing_after_stop(tmp_path: Path, stop_at: int) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    ui = _Ui()
    harness = _Harness(_PROJECT_SCRIPT, stop_at)
    log = ActivityLog(tmp_path / "activity.json")
    runner = ProjectTaskRunner(
        harness=harness,
        approver=_Approver(),
        project=Project(root),
        ui=ui,
        data_dir=tmp_path / "data",
        activity=log,
    )
    session = runner.start("Write notes")
    harness.sessions[0].stop = runner.cancel
    runner.finish(session.run())
    assert len(ui.plans) == (1 if stop_at > 0 else 0)
    assert not runner.changes.pending
    assert ui.questions == []  # the command after Stop never reached a question
    # A file proposed before Stop is still the person's to review; one proposed
    # after Stop never reaches the change set at all.
    proposed_before_stop = stop_at > 1
    assert (ui.reviews > 0) is proposed_before_stop
    assert (root / "notes.txt").exists() is proposed_before_stop
    assert len(_stale(log)) == len(_PROJECT_SCRIPT) - stop_at
