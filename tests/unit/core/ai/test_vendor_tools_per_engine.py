"""Decision 4, engine by engine: each of an engine's own tools, turned on, still asks (#2571).

``test_project_vendor_and_notes.py`` covers the store and the registry's
``authorize_vendor``. These tests drive the two engines' own sessions: the
Copilot session against the fake SDK and the Codex session against the fake
app-server, once per tool kind. For each kind a project turned on they check
three things: the engine is offered the tool, the person is asked before the
use, and No means no. A kind the project did not turn on is refused without a
question and logged as a defect.

The choice always comes from :class:`VendorToolChoices` here, the same store
the Engine Tools dialog writes, so the path from a checked box to an approval
question is covered end to end.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.ai_packs.copilot_tool_session import REFUSAL_FEEDBACK
from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.family_tools import FamilyToolRegistry
from quill.core.ai.project import Project
from quill.core.ai.vendor_tools import (
    VENDOR_TOOLS,
    VENDOR_TOOLS_WARNING,
    VendorToolChoices,
    permission_kinds,
)
from tests.unit.core.ai import test_codex_engine as codex_kit
from tests.unit.core.ai import test_copilot_tool_session as copilot_kit
from tests.unit.core.ai.test_copilot_pack import (
    PermissionDecisionApproveOnce,
    PermissionDecisionReject,
)
from tests.unit.core.ai.test_copilot_tool_session import rec  # noqa: F401 - a fixture

#: One Copilot tool per kind the issue names (file, shell, web), plus reading.
#: ``(tool id, permission kind, the request's own detail field, its value)``.
COPILOT_CASES = [
    ("edit", "write", "file_name", "notes.md"),
    ("bash", "shell", "full_command_text", "pytest -q"),
    ("web_fetch", "url", "url", "https://example.org/page"),
    ("web_search", "url", "intention", "Search for wxPython sizers"),
    ("view", "read", "path", "cli.py"),
]


def _grant(registry: FamilyToolRegistry, tmp_path: Path, engine: str, ids: set[str]) -> None:
    """Turn *ids* on for a project the way a task does: stored, then read back."""
    root = tmp_path / "proj"
    root.mkdir(exist_ok=True)
    project = Project(root)
    choices = VendorToolChoices(tmp_path / "data", project.key)
    assert choices.enabled(engine) == frozenset()  # off until somebody checks a box
    choices.set_enabled(engine, ids)
    enabled = VendorToolChoices(tmp_path / "data", project.key).enabled(engine)
    registry.vendor_tools = enabled
    registry.vendor_kinds = permission_kinds(engine, enabled)
    registry.vendor_cwd = str(root)


# -- Copilot ------------------------------------------------------------------- #


@pytest.mark.parametrize(("tool_id", "kind", "field", "value"), COPILOT_CASES)
def test_a_copilot_tool_turned_on_is_offered_and_asks_before_each_use(
    rec: copilot_kit.Rec,  # noqa: F811
    tmp_path: Path,
    tool_id: str,
    kind: str,
    field: str,
    value: str,
) -> None:
    registry, _gw = copilot_kit._registry(tmp_path, copilot_kit.FakeHost())
    _grant(registry, tmp_path, "copilot", {tool_id})
    request = {field: value}
    rec.turns = [[("permission", kind, request), ("permission", kind, request), ("text", "done")]]
    approver = copilot_kit.ScriptedApprover(ApprovalChoice.ONCE, ApprovalChoice.DENY)
    session = copilot_kit._session(tmp_path, registry, approver)
    session.run()

    offered = rec.session_kwargs["tools"]["available_tools"]
    assert tool_id in offered and offered == session.recorded_tool_names
    assert rec.session_kwargs["working_directory"] == str(tmp_path / "proj")
    # Asked both times, in words that say whose tool it is and what it wants.
    assert [name for name, _summary in approver.asked] == [f"vendor.{kind}"] * 2
    assert all("engine's own" in summary and value in summary for _n, summary in approver.asked)
    first, second = rec.permission_answers
    assert isinstance(first, PermissionDecisionApproveOnce)
    assert isinstance(second, PermissionDecisionReject) and second.feedback == REFUSAL_FEEDBACK
    kinds = [e.kind for e in ActivityLog(tmp_path / "activity.json").all()]
    assert "tool_call" in kinds and "tool_call_denied" in kinds
    assert "engine_defect" not in kinds


@pytest.mark.parametrize("kind", ["write", "shell", "url", "read"])
def test_a_copilot_kind_the_project_did_not_turn_on_is_refused_unasked(
    rec: copilot_kit.Rec,  # noqa: F811
    tmp_path: Path,
    kind: str,
) -> None:
    """Turning one kind on opens that kind only: every other one stays a defect."""
    registry, _gw = copilot_kit._registry(tmp_path, copilot_kit.FakeHost())
    other = next(t.id for t in VENDOR_TOOLS["copilot"] if t.kind != kind)
    _grant(registry, tmp_path, "copilot", {other})
    rec.turns = [[("permission", kind), ("text", "done")]]
    approver = copilot_kit.ScriptedApprover(ApprovalChoice.ONCE)
    events: list[AgentEvent] = []
    copilot_kit._session(tmp_path, registry, approver, events).run()

    assert approver.asked == []
    assert isinstance(rec.permission_answers[0], PermissionDecisionReject)
    log = ActivityLog(tmp_path / "activity.json").all()
    assert any(e.kind == "engine_defect" and kind in e.summary for e in log)
    assert any(e.kind is AgentEventKind.WARNING for e in events)


def test_copilot_is_offered_none_of_its_own_tools_until_one_is_turned_on(
    rec: copilot_kit.Rec,  # noqa: F811
    tmp_path: Path,
) -> None:
    registry, _gw = copilot_kit._registry(tmp_path, copilot_kit.FakeHost())
    copilot_kit._session(tmp_path, registry, copilot_kit.ScriptedApprover()).run()
    offered = set(rec.session_kwargs["tools"]["available_tools"])
    assert not offered & {t.id for t in VENDOR_TOOLS["copilot"]}


def test_an_mcp_request_is_refused_even_with_every_copilot_tool_on(
    rec: copilot_kit.Rec,  # noqa: F811
    tmp_path: Path,
) -> None:
    registry, _gw = copilot_kit._registry(tmp_path, copilot_kit.FakeHost())
    _grant(registry, tmp_path, "copilot", {t.id for t in VENDOR_TOOLS["copilot"]})
    rec.turns = [[("permission", "mcp"), ("text", "done")]]
    approver = copilot_kit.ScriptedApprover(ApprovalChoice.ONCE)
    copilot_kit._session(tmp_path, registry, approver).run()
    assert approver.asked == []
    assert isinstance(rec.permission_answers[0], PermissionDecisionReject)
    log = ActivityLog(tmp_path / "activity.json").all()
    assert any(e.kind == "engine_defect" and "mcp" in e.summary for e in log)


# -- Codex --------------------------------------------------------------------- #

#: ``(tool id, permission kind, fake scenario, what the request says it wants)``.
CODEX_CASES = [
    ("commandExecution", "shell", "approval", "pytest -q"),
    # The approval itself names no file; the files come from the item before it.
    ("fileChange", "write", "file_approval", "change notes.md; new file new.md"),
]


class _Asked(codex_kit.Approver):
    def __init__(self, choice: ApprovalChoice) -> None:
        super().__init__(choice)
        self.summaries: list[str] = []

    def ask(self, tool, summary: str) -> ApprovalChoice:  # type: ignore[no-untyped-def]
        self.summaries.append(summary)
        return super().ask(tool, summary)


@pytest.mark.parametrize(("tool_id", "kind", "scenario", "detail"), CODEX_CASES)
@pytest.mark.parametrize(
    ("choice", "decision"), [(ApprovalChoice.ONCE, "accept"), (ApprovalChoice.DENY, "decline")]
)
def test_a_codex_tool_turned_on_asks_and_the_answer_decides(
    tmp_path: Path,
    tool_id: str,
    kind: str,
    scenario: str,
    detail: str,
    choice: ApprovalChoice,
    decision: str,
) -> None:
    registry = codex_kit._registry(tmp_path)
    _grant(registry, tmp_path, "codex", {tool_id})
    approver = _Asked(choice)
    child = codex_kit.Child(tmp_path, scenario)
    session, _folders = codex_kit._session(tmp_path, child, registry=registry, approver=approver)
    assert session.run().status == "completed"

    assert approver.asked == [f"vendor.{kind}"]
    assert "engine's own" in approver.summaries[0] and detail in approver.summaries[0]
    answer = next(a for a in child.answers() if a.get("id") == "srv-approval")
    assert answer["result"] == {"decision": decision}
    kinds = [e.kind for e in ActivityLog(tmp_path / "activity.json").all()]
    assert ("tool_call" if decision == "accept" else "tool_call_denied") in kinds
    assert "engine_defect" not in kinds


@pytest.mark.parametrize(("tool_id", "kind", "scenario", "_detail"), CODEX_CASES)
def test_a_codex_kind_the_project_did_not_turn_on_is_declined_unasked(
    tmp_path: Path, tool_id: str, kind: str, scenario: str, _detail: str
) -> None:
    registry = codex_kit._registry(tmp_path)
    other = next(t.id for t in VENDOR_TOOLS["codex"] if t.id != tool_id)
    _grant(registry, tmp_path, "codex", {other})
    approver = _Asked(ApprovalChoice.ONCE)
    child = codex_kit.Child(tmp_path, scenario)
    session, _folders = codex_kit._session(tmp_path, child, registry=registry, approver=approver)
    assert session.run().status == "completed"

    assert approver.asked == []
    answer = next(a for a in child.answers() if a.get("id") == "srv-approval")
    assert answer["result"] == {"decision": "decline"}
    log = ActivityLog(tmp_path / "activity.json").all()
    assert any(e.kind == "engine_defect" for e in log)


def test_codex_thread_settings_follow_each_kind_and_the_web_stays_off(tmp_path: Path) -> None:
    """Shell on opens the shell only; file changes on open writing only; web never."""
    seen: dict[str, dict] = {}
    for label, ids in {
        "none": set(),
        "shell": {"commandExecution"},
        "write": {"fileChange"},
        "both": {"commandExecution", "fileChange"},
    }.items():
        base = tmp_path / label
        base.mkdir()
        registry = codex_kit._registry(base)
        if ids:
            _grant(registry, base, "codex", ids)
        child = codex_kit.Child(base)
        session, _folders = codex_kit._session(base, child, registry=registry)
        session.run()
        seen[label] = child.received("thread/start")[0]["in"]["params"]

    assert seen["none"]["sandbox"] == "read-only"
    assert seen["none"]["config"]["features.shell_tool"] is False
    assert seen["shell"]["sandbox"] == "read-only"
    assert seen["shell"]["config"]["features.shell_tool"] is True
    assert seen["write"]["sandbox"] == "workspace-write"
    assert seen["write"]["config"]["features.shell_tool"] is False
    assert seen["both"]["sandbox"] == "workspace-write"
    assert seen["both"]["config"]["features.shell_tool"] is True
    for params in seen.values():
        assert params["approvalPolicy"] == "untrusted"  # every use still asks
        assert params["config"]["web_search"] == "disabled"  # Codex has no web tool to turn on
    assert seen["both"]["cwd"] == str(tmp_path / "both" / "proj")
    assert not {t.kind for t in VENDOR_TOOLS["codex"]} & {"url"}


# -- the consequence sentence -------------------------------------------------- #


def test_the_warning_says_what_an_edit_and_a_shell_cost_in_one_sentence() -> None:
    """The one place the review promise can be weakened says so, plainly (#2571)."""
    sentences = [s.strip() for s in VENDOR_TOOLS_WARNING.split(". ") if s.strip()]
    consequence = [s for s in sentences if "without Review Changes" in s]
    assert len(consequence) == 1
    said = consequence[0]
    assert "edit tool writes straight to disk without Review Changes" in said
    assert "its shell can do anything your account can" in said
    assert "QUILL asks you before each use" in said
    assert "off until you check them" in VENDOR_TOOLS_WARNING
    assert "for this project only" in VENDOR_TOOLS_WARNING
    assert "Undo Last Turn" in VENDOR_TOOLS_WARNING


def test_every_writing_tool_names_its_own_cost_beside_its_check_box() -> None:
    for engine, tools in VENDOR_TOOLS.items():
        for tool in tools:
            if tool.kind == "write":
                assert "without Review Changes" in tool.description, (engine, tool.id)
            if tool.kind == "shell":
                assert "asks first" in tool.description, (engine, tool.id)
            assert tool.writes == (tool.kind in ("write", "shell")), (engine, tool.id)
