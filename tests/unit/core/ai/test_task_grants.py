"""Allowed for this task: the grants a person can audit and take back (#2540)."""

from __future__ import annotations

import time

from quill.core.ai import task_grants as words
from quill.core.ai.approvals import ApprovalChoice, ApprovalGate, TaskGrant
from quill.core.ai.family_tools import FamilyTool
from quill.core.ai.permission_rules import parse_strict
from quill.core.ai.permissions import PermissionCategory


class _Asker:
    def __init__(self, *choices: ApprovalChoice) -> None:
        self.choices = list(choices)
        self.asked: list[str] = []

    def ask(self, tool: FamilyTool, summary: str) -> ApprovalChoice:
        self.asked.append(summary)
        return self.choices.pop(0) if self.choices else ApprovalChoice.DENY


def _tool(name: str = "doc.apply_patch") -> FamilyTool:
    return FamilyTool(
        name=name,
        description="",
        handler=lambda _a: "",
        category=PermissionCategory.MODIFY_DOCUMENT,
        mutating=True,
    )


def _at(hour: int, minute: int) -> float:
    return time.mktime((2026, 12, 25, hour, minute, 0, 0, 0, -1))


# -- the gate keeps what was granted, in the words it was asked in ----------------------


def test_allow_for_this_task_is_kept_with_its_sentence_and_its_time() -> None:
    now = [_at(14, 5)]
    gate = ApprovalGate(_Asker(ApprovalChoice.TASK, ApprovalChoice.TASK), clock=lambda: now[0])
    assert gate.grants() == []
    gate.check(_tool(), "Replace the second section.")
    now[0] = _at(14, 20)
    gate.check(_tool("doc.insert"), "Insert a heading.")
    assert gate.grants() == [
        TaskGrant("doc.apply_patch", "Replace the second section.", _at(14, 5)),
        TaskGrant("doc.insert", "Insert a heading.", _at(14, 20)),
    ]


def test_allow_once_is_not_a_grant() -> None:
    gate = ApprovalGate(_Asker(ApprovalChoice.ONCE))
    assert gate.check(_tool(), "Replace.") is True
    assert gate.grants() == []


def test_a_removed_grant_asks_again_on_the_very_next_call() -> None:
    asker = _Asker(ApprovalChoice.TASK, ApprovalChoice.ONCE)
    gate = ApprovalGate(asker)
    gate.check(_tool(), "Replace one.")
    assert gate.check(_tool(), "Replace two.") is True
    assert asker.asked == ["Replace one."]  # granted: the second call did not ask

    assert gate.revoke("doc.apply_patch") is True

    assert gate.grants() == [] and not gate.granted_for_task("doc.apply_patch")
    assert gate.check(_tool(), "Replace three.") is True
    assert asker.asked == ["Replace one.", "Replace three."]  # asked again, at once
    assert gate.revoke("doc.apply_patch") is False  # nothing left to remove


def test_removing_one_grant_leaves_the_others() -> None:
    asker = _Asker(ApprovalChoice.TASK, ApprovalChoice.TASK)
    gate = ApprovalGate(asker)
    gate.check(_tool(), "Replace.")
    gate.check(_tool("doc.insert"), "Insert.")
    gate.revoke("doc.apply_patch")
    assert [g.tool_name for g in gate.grants()] == ["doc.insert"]
    assert gate.check(_tool("doc.insert"), "Insert again.") is True
    assert asker.asked == ["Replace.", "Insert."]


def test_grants_never_survive_the_task() -> None:
    gate = ApprovalGate(_Asker(ApprovalChoice.TASK, ApprovalChoice.TASK))
    gate.check(_tool(), "Replace.")
    gate.end_task()
    assert gate.grants() == []
    gate.check(_tool(), "Replace.")
    gate.begin_task()
    assert gate.grants() == []
    assert ApprovalGate(_Asker()).grants() == []  # a new task's gate starts with none


# -- the words ------------------------------------------------------------------------


def test_a_row_is_what_was_allowed_then_when() -> None:
    grant = TaskGrant("doc.apply_patch", "Replace the second section.", _at(14, 5))
    assert words.grant_row(grant, _at(14, 17)) == (
        "Steps like: Replace the second section. Allowed at 2:05 PM, 12 minutes ago."
    )
    unnamed = TaskGrant("doc.insert", "  ", _at(0, 3))
    assert words.grant_row(unnamed, _at(0, 3)) == (
        "Steps like: doc.insert. Allowed at 12:03 AM, just now."
    )


def test_time_since_is_said_in_the_coarsest_true_unit() -> None:
    assert words.ago(-5) == "just now"
    assert words.ago(59) == "just now"
    assert words.ago(60) == "1 minute ago"
    assert words.ago(59 * 60) == "59 minutes ago"
    assert words.ago(3600) == "1 hour ago"
    assert words.ago(3 * 3600 + 20) == "3 hours ago"
    assert words.clock_time(_at(12, 0)) == "12:00 PM"
    assert words.clock_time(_at(23, 59)) == "11:59 PM"


def test_the_window_says_how_much_is_allowed_and_that_removal_counts_from_the_next_step() -> None:
    assert words.about(0) == words.NOTHING_ALLOWED
    assert words.about(1).startswith("1 kind of step runs without asking until this task ends.")
    assert words.about(3).startswith("3 kinds of step run without asking")
    assert "counts from the next step" in words.about(1)
    assert "already running is not stopped" in words.about(2)


def test_what_is_said_after_a_removal() -> None:
    assert words.removed(0) == (
        "Removed. It asks again from the next step. Nothing is allowed for this task now."
    )
    assert words.removed(1).endswith("1 is still allowed.")
    assert words.removed(2).endswith("2 are still allowed.")
    assert words.removed_all(1).startswith("Removed it.")
    assert words.removed_all(4).startswith("Removed all 4.")
    assert words.removed_note("Replace the section.") == (
        "No longer allowed for this task: Replace the section. "
        "Steps like it ask again from the next step."
    )


def test_project_rules_read_as_sentences_with_the_organizations_marked() -> None:
    rows = words.rule_rows(
        parse_strict("run pytest allow\nrun docker * deny\n"), parse_strict("run npm * ask\n")
    )
    assert rows == [
        "Command pytest: allowed without asking.",
        "Command docker *: never allowed.",
        "Your organization: Command npm *: asks first.",
    ]
