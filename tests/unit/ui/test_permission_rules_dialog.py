"""Permission Rules: the project's rules as one document, by keyboard (#2616)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai.command_runner import AllowList, assess_command  # noqa: E402
from quill.core.ai.permission_rules import parse_strict  # noqa: E402


@pytest.fixture
def boxes(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    """Every message box the dialog raises, answered OK."""
    shown: list[tuple[str, str]] = []

    def fake(message: str, title: str, style: int = 0, parent: Any = None) -> int:
        shown.append((title, message))
        return wx.OK

    monkeypatch.setattr("quill.ui.permission_rules_dialog.show_message_box", fake)
    return shown


class _Answers(list):
    """Message boxes recorded, each answered with the next queued answer."""


@pytest.fixture
def asked(monkeypatch: pytest.MonkeyPatch) -> _Answers:
    shown = _Answers()
    shown.answer = wx.NO

    def fake(message: str, title: str, style: int = 0, parent: Any = None) -> int:
        shown.append(title)
        return shown.answer

    monkeypatch.setattr("quill.ui.permission_rules_dialog.show_message_box", fake)
    return shown


def _dialog(tmp_path: Path, text: str = "", policy: str = "") -> tuple[Any, AllowList]:
    from quill.ui.permission_rules_dialog import PermissionRulesDialog

    allow = AllowList(tmp_path, "k", policy_rules=parse_strict(policy))
    if text:
        allow.set_text(text)
    return PermissionRulesDialog(None, allow, "proj"), allow


def test_it_opens_on_the_document_with_the_caret_at_the_top(
    wx_session_app: Any, tmp_path: Path
) -> None:
    dialog, allow = _dialog(tmp_path, "run pytest allow\nrun docker * deny\n")
    try:
        assert dialog.GetTitle() == "Permission Rules for This Project"
        assert dialog.rules.GetValue() == allow.text()
        assert "run docker * deny" in dialog.rules.GetValue()  # kept as the person wrote it
        assert dialog.rules.GetInsertionPoint() == 0
        assert not hasattr(dialog, "policy")  # nothing to show when there is no policy
    finally:
        dialog.Destroy()


def test_save_writes_the_rules_and_they_decide_at_once(
    wx_session_app: Any, tmp_path: Path, boxes: list[tuple[str, str]]
) -> None:
    dialog, allow = _dialog(tmp_path)
    try:
        dialog.rules.SetValue("# mine\nrun pytest allow\nrun pytest --pdb ask\n")
        assert dialog.save() is True and dialog.saved
        assert boxes == []
    finally:
        dialog.Destroy()
    again = AllowList(tmp_path, "k")
    assert again.decide(assess_command("pytest -q", tmp_path)) == "allow"
    assert again.decide(assess_command("pytest --pdb", tmp_path)) == "ask"


def test_a_bad_line_saves_nothing_names_the_line_and_puts_the_caret_on_it(
    wx_session_app: Any, tmp_path: Path, boxes: list[tuple[str, str]]
) -> None:
    dialog, allow = _dialog(tmp_path, "run pytest allow\n")
    try:
        dialog.rules.SetValue("run pytest allow\nrun make ask\nrun everything\nlaunch x allow\n")
        assert dialog.save() is False and not dialog.saved
        title, message = boxes[0]
        assert title == "Rules Not Saved"
        assert message.startswith("2 lines are not rules. Nothing was saved.")
        assert "Line 3:" in message and "Line 4:" in message
        _ok, column, row = dialog.rules.PositionToXY(dialog.rules.GetInsertionPoint())
        assert (column, row) == (0, 2)  # the first bad line, third in the field
        assert allow.entries() == ["pytest"]  # the saved document is untouched
    finally:
        dialog.Destroy()


def test_one_bad_line_is_said_in_the_singular(
    wx_session_app: Any, tmp_path: Path, boxes: list[tuple[str, str]]
) -> None:
    dialog, _allow = _dialog(tmp_path)
    try:
        dialog.rules.SetValue("tool doc.insert allow\n")
        dialog.save()
        assert boxes[0][1].startswith("One line is not a rule. Nothing was saved.")
    finally:
        dialog.Destroy()


def test_the_organizations_rules_are_shown_as_sentences_and_read_only(
    wx_session_app: Any, tmp_path: Path
) -> None:
    dialog, _allow = _dialog(tmp_path, policy="run npm * deny\n")
    try:
        assert dialog.policy.GetValue() == "Command npm *: never allowed."
        assert not dialog.policy.IsEditable()
    finally:
        dialog.Destroy()


def test_every_control_has_f1_help_and_no_access_key_is_claimed_twice(
    wx_session_app: Any, tmp_path: Path
) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    dialog, _allow = _dialog(tmp_path, policy="run npm * deny\n")
    try:
        keys: list[str] = []
        for child in dialog.GetChildren():
            if isinstance(child, (wx.Button, wx.TextCtrl)):
                assert child.GetHelpText().strip(), child.GetLabel()
            label = child.GetLabel() if isinstance(child, (wx.Button, wx.StaticText)) else ""
            if "&" in label:
                keys.append(label[label.index("&") + 1].lower())
        assert len(keys) == len(set(keys))
        assert dialog.FindWindowById(wx.ID_CANCEL).GetLabel() == "Cancel"  # GATE-14
    finally:
        dialog.Destroy()


def test_edit_as_text_from_the_list_and_the_list_follows(
    wx_session_app: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.project_command_dialog import AllowedCommandsDialog

    allow = AllowList(tmp_path, "k")
    allow.add("pytest")
    dialog = AllowedCommandsDialog(None, allow, "proj")
    opened: list[str] = []

    def fake(parent: Any, rules: AllowList, project: str) -> bool:
        opened.append(project)
        rules.set_text("run * allow\nrun ruff check . allow\nrun docker * deny\n")
        return True

    monkeypatch.setattr("quill.ui.permission_rules_dialog.edit_permission_rules", fake)
    try:
        dialog.edit_as_text()
        assert opened == ["proj"]
        assert dialog.entries.GetStrings() == ["ruff check ."]
        assert dialog.bypass.GetValue() is True
    finally:
        dialog.Destroy()


def test_the_message_says_where_the_cursor_is_and_caps_a_long_list(
    wx_session_app: Any, tmp_path: Path, boxes: list[tuple[str, str]]
) -> None:
    dialog, _allow = _dialog(tmp_path)
    try:
        dialog.rules.SetValue("run pytest allow\n" + "nonsense\n" * 13)
        dialog.save()
        message = boxes[0][1]
        assert message.endswith("The cursor is now on line 2.")
        assert "Line 11:" in message and "Line 12:" not in message
        assert "And 3 more lines." in message
    finally:
        dialog.Destroy()


def test_run_everything_typed_as_a_rule_is_confirmed_like_the_check_box(
    wx_session_app: Any, tmp_path: Path, asked: Any
) -> None:
    dialog, allow = _dialog(tmp_path, "run pytest allow\n")
    try:
        dialog.rules.SetValue("run * allow\nrun pytest allow\n")
        assert dialog.save() is False  # answered No: nothing saved
        assert asked == ["Run Commands Without Asking?"]
        assert not allow.bypass and not dialog.saved
        asked.answer = wx.YES
        assert dialog.save() is True
        assert allow.bypass
    finally:
        dialog.Destroy()
    again, _ = _dialog(tmp_path)
    try:
        del asked[:]
        again.rules.SetValue(again.rules.GetValue() + "run make ask\n")
        assert again.save() is True and asked == []  # already on: not asked again
    finally:
        again.Destroy()


def test_cancel_with_typed_changes_asks_before_throwing_them_away(
    wx_session_app: Any, tmp_path: Path, asked: Any
) -> None:
    dialog, _allow = _dialog(tmp_path, "run pytest allow\n")
    try:
        skipped: list[bool] = []
        event = wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_CANCEL)
        event.Skip = lambda skip=True: skipped.append(skip)  # type: ignore[method-assign]
        dialog._on_cancel(event)
        assert asked == [] and skipped == [True]  # nothing typed: closes at once
        dialog.rules.SetValue("run make allow\n")
        dialog.rules.MarkDirty()
        del skipped[:]
        dialog._on_cancel(event)
        assert asked == ["Discard Changes?"] and skipped == []  # No: stays open
        asked.answer = wx.YES
        dialog._on_cancel(event)
        assert skipped == [True]
    finally:
        dialog.Destroy()


def test_a_line_number_is_the_editors_line_number() -> None:
    """A form feed or U+2028 in pasted text is not a line break to the edit field."""
    from quill.core.ai.permission_rules import parse

    _rules, problems = parse("# note\x0c with a form feed\nrun pytest allow\nnonsense\n")
    assert [p.line for p in problems] == [3]
