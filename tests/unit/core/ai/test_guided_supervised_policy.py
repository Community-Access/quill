"""Guided's actual approval gate and project safeguards, never a cosmetic label."""

from pathlib import Path

import pytest

from quill.core.ai.approvals import ApprovalChoice, ApprovalGate
from quill.core.ai.family_tools import FamilyTool
from quill.core.ai.permission_rules import Effect, Rule
from quill.core.ai.permissions import PermissionCategory
from quill.core.ai.project import Project
from quill.core.ai.vendor_tools import VendorToolChoices
from tests.unit.core.ai.test_copilot_tool_session import ScriptedApprover
from tests.unit.core.ai.test_project_task_runner import _runner, _Ui


def test_supervised_rejects_task_grant_and_preserves_explicit_deny():
    tool = FamilyTool(
        name="studio.record",
        description="Record audio",
        handler=lambda _args: None,
        category=PermissionCategory.RECORD_AUDIO,
        app="studio",
        mutating=True,
    )
    approver = ScriptedApprover(ApprovalChoice.TASK, ApprovalChoice.ONCE, ApprovalChoice.TASK)
    gate = ApprovalGate(approver, app_scope="studio")
    assert gate.check(tool, "First")
    assert gate.granted_for_task(tool.name)
    gate.set_supervised(True)
    assert not gate.granted_for_task(tool.name)
    gate.begin_task(approver)
    assert gate.supervised and gate.check(tool, "Explicit once")
    assert not gate.check(tool, "Broad response is disallowed")
    assert not gate.granted_for_task(tool.name)
    gate.rules = lambda: [Rule("tool", tool.name, Effect.DENY)]
    assert not gate.check(tool, "Explicit deny")
    assert len(approver.asked) == 3


@pytest.mark.parametrize("mode", ["always", "bypass", "deny"])
def test_guided_project_honors_deny_and_never_uses_persisted_allow_or_bypass(
    tmp_path: Path, mode, monkeypatch
):
    root = tmp_path / "project"
    root.mkdir()
    project = Project(root)
    ui = _Ui(command="deny" if mode != "always" else "always")
    runner, _ = _runner(project, [], ui, tmp_path, supervised=True)
    command = "echo guided-practice"
    if mode == "always":
        runner.allow_list.add(command)
    elif mode == "bypass":
        runner.allow_list.set_bypass(True)
    else:
        runner.allow_list.set_text("run echo * deny\n")
    monkeypatch.setattr(
        runner.commands, "run", lambda *_args, **_kwargs: pytest.fail("Command executed")
    )
    result = runner.run_command(command, "Practice")
    assert result
    assert len(ui.questions) == (0 if mode == "deny" else 1)
    if mode == "bypass":
        assert runner.allow_list.bypass  # Guided override did not mutate stored user setting
    if mode == "always":
        assert runner.allow_list.rules()  # original rule not erased or broadened


def test_guided_project_never_registers_vendor_tools_that_skip_review(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    project = Project(root)
    choices = VendorToolChoices(tmp_path / "data", project.key)
    choices.set_enabled("copilot", {"bash", "view"})
    runner, _ = _runner(project, [], _Ui(), tmp_path, supervised=True)
    runner.start("Test only")
    assert runner.registry is not None and runner.registry.gate.supervised
    assert not runner.registry.vendor_tools
    assert choices.enabled("copilot") == frozenset({"bash", "view"})
