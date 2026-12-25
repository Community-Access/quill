"""Allowed for This Task: the viewer, by keyboard (#2540)."""

from __future__ import annotations

import time
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai import task_grants as words  # noqa: E402
from quill.core.ai.approvals import ApprovalChoice, ApprovalGate  # noqa: E402
from quill.core.ai.family_tools import FamilyTool  # noqa: E402
from quill.core.ai.permissions import PermissionCategory  # noqa: E402


class _Asker:
    def __init__(self) -> None:
        self.asked: list[str] = []

    def ask(self, tool: FamilyTool, summary: str) -> ApprovalChoice:
        self.asked.append(summary)
        return ApprovalChoice.TASK


def _tool(name: str) -> FamilyTool:
    return FamilyTool(
        name=name,
        description="",
        handler=lambda _a: "",
        category=PermissionCategory.MODIFY_DOCUMENT,
        mutating=True,
    )


def _gate(*steps: tuple[str, str]) -> tuple[ApprovalGate, _Asker]:
    asker = _Asker()
    start = time.mktime((2026, 12, 25, 14, 0, 0, 0, 0, -1))
    ticks = iter(range(100))
    gate = ApprovalGate(asker, clock=lambda: start + 60 * next(ticks))
    for name, summary in steps:
        gate.check(_tool(name), summary)
    return gate, asker


_NOW = time.mktime((2026, 12, 25, 14, 30, 0, 0, 0, -1))


def _dialog(gate: ApprovalGate | None, **kw: Any) -> tuple[Any, list[str], list[str]]:
    from quill.ui.agent_grants_dialog import AgentGrantsDialog

    said: list[str] = []
    removed: list[str] = []
    dialog = AgentGrantsDialog(
        None,
        gate,
        said.append,
        on_removed=lambda grant: removed.append(grant.summary),
        clock=lambda: _NOW,
        **kw,
    )
    return dialog, said, removed


def test_each_grant_is_a_row_with_when_it_was_allowed(wx_session_app: Any) -> None:
    gate, _asker = _gate(("doc.apply_patch", "Replace the intro."), ("doc.insert", "Insert."))
    dialog, said, _removed = _dialog(gate)
    try:
        assert dialog.GetTitle() == "Allowed for This Task"
        assert dialog.grants.GetStrings() == [
            "Steps like: Replace the intro. Allowed at 2:00 PM, 30 minutes ago.",
            "Steps like: Insert. Allowed at 2:01 PM, 29 minutes ago.",
        ]
        assert dialog.grants.GetSelection() == 0
        assert dialog.about.GetValue().startswith("2 kinds of step run without asking")
        assert "counts from the next step" in dialog.about.GetValue()
        assert said == []  # opening says nothing the reader does not (GATE-13)
        assert not hasattr(dialog, "rules")  # no project, no project rules
    finally:
        dialog.Destroy()


def test_remove_takes_one_back_and_the_tool_asks_again(wx_session_app: Any) -> None:
    gate, asker = _gate(("doc.apply_patch", "Replace the intro."), ("doc.insert", "Insert."))
    dialog, said, removed = _dialog(gate)
    try:
        dialog.grants.SetSelection(0)
        dialog.remove()
        assert said == ["Removed. It asks again from the next step. 1 is still allowed."]
        assert removed == ["Replace the intro."]
        assert dialog.grants.GetStrings() == [
            "Steps like: Insert. Allowed at 2:01 PM, 29 minutes ago."
        ]
        assert dialog.grants.GetSelection() == 0  # the selection lands on a real row
        assert not gate.granted_for_task("doc.apply_patch")
        gate.check(_tool("doc.apply_patch"), "Replace the ending.")
        assert asker.asked[-1] == "Replace the ending."  # asked again on the next step
    finally:
        dialog.Destroy()


def test_removing_the_last_one_says_nothing_is_allowed_now(wx_session_app: Any) -> None:
    gate, _asker = _gate(("doc.insert", "Insert."))
    dialog, said, _removed = _dialog(gate)
    try:
        dialog.remove()
        assert said[-1].endswith("Nothing is allowed for this task now.")
        assert dialog.grants.GetCount() == 0
        assert dialog.about.GetValue() == words.NOTHING_ALLOWED
        assert not dialog.remove_button.IsEnabled()
        assert not dialog.remove_all_button.IsEnabled()
        dialog.remove()
        assert said[-1] == words.NOTHING_TO_REMOVE
    finally:
        dialog.Destroy()


def test_remove_all_takes_everything_back(wx_session_app: Any) -> None:
    gate, asker = _gate(("doc.apply_patch", "Replace."), ("doc.insert", "Insert."))
    dialog, said, removed = _dialog(gate)
    try:
        dialog.remove_all()
        assert said == [
            "Removed all 2. Every step that changes something asks first, from the next step."
        ]
        assert removed == ["Replace.", "Insert."]
        assert gate.grants() == [] and dialog.grants.GetCount() == 0
        before = len(asker.asked)
        gate.check(_tool("doc.insert"), "Insert again.")
        assert len(asker.asked) == before + 1
    finally:
        dialog.Destroy()


def test_delete_in_the_list_removes_the_selected_row(wx_session_app: Any) -> None:
    gate, _asker = _gate(("doc.apply_patch", "Replace."), ("doc.insert", "Insert."))
    dialog, said, removed = _dialog(gate)
    try:
        dialog.grants.SetSelection(1)
        event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        event.SetKeyCode(wx.WXK_DELETE)
        dialog._on_list_key(event)
        assert removed == ["Insert."]
        assert [g.tool_name for g in gate.grants()] == ["doc.apply_patch"]
    finally:
        dialog.Destroy()


def test_nothing_granted_says_so_and_offers_nothing_to_remove(wx_session_app: Any) -> None:
    for gate in (None, ApprovalGate(_Asker())):
        dialog, said, _removed = _dialog(gate)
        try:
            assert dialog.about.GetValue() == words.NOTHING_ALLOWED
            assert not dialog.remove_button.IsEnabled()
            dialog.remove_all()
            assert said == [words.NOTHING_TO_REMOVE]
        finally:
            dialog.Destroy()


def test_project_rules_are_listed_for_reading_only(wx_session_app: Any) -> None:
    gate, _asker = _gate(("doc.insert", "Insert."))
    dialog, _said, _removed = _dialog(gate, rule_rows=["Command pytest: allowed without asking."])
    try:
        assert dialog.rules.GetStrings() == ["Command pytest: allowed without asking."]
    finally:
        dialog.Destroy()
    dialog, _said, _removed = _dialog(gate, rule_rows=[])
    try:
        assert dialog.rules.GetStrings() == [words.NO_PROJECT_RULES]
    finally:
        dialog.Destroy()


def test_every_control_has_f1_help_and_no_access_key_is_claimed_twice(
    wx_session_app: Any,
) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    gate, _asker = _gate(("doc.insert", "Insert."))
    dialog, _said, _removed = _dialog(gate, rule_rows=["Command pytest: allowed without asking."])
    try:
        keys: list[str] = []
        for child in dialog.GetChildren():
            if isinstance(child, (wx.Button, wx.TextCtrl, wx.ListBox)):
                assert child.GetHelpText().strip(), child.GetLabel()
            label = child.GetLabel() if isinstance(child, (wx.Button, wx.StaticText)) else ""
            if "&" in label:
                keys.append(label[label.index("&") + 1].lower())
        assert sorted(keys) == ["a", "l", "p", "r"]
        assert dialog.close_button.GetLabel() == "Close"  # GATE-14: no access key
    finally:
        dialog.Destroy()
