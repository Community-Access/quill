"""The project task's windows: review, command approval, allowed commands, the task window."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai.change_set import ChangeSet  # noqa: E402
from quill.core.ai.command_runner import WARN_NETWORK, AllowList, assess_command  # noqa: E402


def _changes() -> ChangeSet:
    changes = ChangeSet()
    changes.propose_edit("cli.py", "a\nb\nc\nd\n", "A\nb\nc\nD\n", "Capitalise.")
    changes.propose_create("tests/test_cli.py", "def test():\n    pass\n", "A test.")
    return changes


def test_review_marks_one_change_at_a_time_and_says_so(wx_session_app: Any) -> None:
    from quill.ui.project_review_dialog import ProjectReviewDialog

    said: list[str] = []
    changes = _changes()
    dialog = ProjectReviewDialog(None, changes, said.append)
    try:
        assert dialog.files.GetCount() == 2
        assert dialog.files.GetString(0) == "cli.py, changed, 2 changes, taken"
        assert "Change 1 of 2, line 1" in dialog.details.GetValue()
        dialog._mark(False)
        assert said[-1] == "Change 1 rejected."
        assert dialog.files.GetString(0) == "cli.py, changed, 2 changes, 1 of 2 taken"
        dialog._step(1)
        assert "Change 2 of 2" in dialog.details.GetValue()
        dialog._step(1)
        assert "New file tests/test_cli.py" in dialog.details.GetValue()
        dialog._why()
        assert said[-1] == "The agent's reason: A test."
        dialog._step(1)
        assert said[-1] == "That was the last change."
    finally:
        dialog.Destroy()
    assert changes.files[0].result_text() == "a\nb\nc\nD\n"


def test_always_allow_is_offered_only_without_a_warning(wx_session_app: Any, tmp_path) -> None:
    from quill.ui.project_command_dialog import CommandApprovalDialog

    plain = CommandApprovalDialog(None, assess_command("pytest -q", tmp_path), "Run pytest.")
    try:
        assert plain.always is not None and plain.warnings is None
        assert plain.command.GetValue() == "pytest -q"
    finally:
        plain.Destroy()
    warned = assess_command("pip install requests", tmp_path)
    risky = CommandApprovalDialog(None, warned, "Install.")
    try:
        assert risky.always is None
        assert WARN_NETWORK in risky.warnings.GetValue()
    finally:
        risky.Destroy()


def test_the_allow_list_editor_adds_and_removes(wx_session_app: Any, tmp_path: Path) -> None:
    from quill.ui.project_command_dialog import AllowedCommandsDialog

    allow = AllowList(tmp_path, "k")
    dialog = AllowedCommandsDialog(None, allow, "proj")
    try:
        dialog.new_entry.SetValue("  pytest   -q ")
        dialog.add()
        assert allow.entries() == ["pytest -q"]
        dialog.entries.SetSelection(0)
        dialog.remove()
        assert allow.entries() == []
        assert not dialog.bypass.GetValue()
    finally:
        dialog.Destroy()


def test_the_task_window_reaches_plan_changes_and_output_by_key(wx_session_app: Any) -> None:
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    said: list[str] = []
    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _u: None,
        make_host=lambda _b, _n: None,
        project="proj",
    )
    window = ProjectTaskWindow(None, hooks)
    try:
        assert window.GetTitle() == "Do a Project Task"
        assert "Project proj" in window.status.GetValue()
        labels = set(window.project_buttons)
        for name in ("Plan", "Changes", "Output", "Transcript", "Undo Last Turn"):
            assert name in labels
        window.go_to_plan()
        assert said[-1] == "There is no plan yet in this task."
        window.show_plan(["Read cli.py", "Add the flag"])
        assert said[-1] == "The plan is ready. 2 steps."
        window.go_to_plan()
        text = window.transcript.GetValue()
        assert text[window.transcript.GetInsertionPoint() :].startswith("Plan:")
        window.open_output()
        assert said[-1] == "No command has run in this task yet."
    finally:
        window.Destroy()


def test_every_new_control_has_f1_help(wx_session_app: Any, tmp_path: Path) -> None:
    from quill.ui.app_context_help import ensure_help_provider
    from quill.ui.project_command_dialog import AllowedCommandsDialog, CommandApprovalDialog
    from quill.ui.project_review_dialog import ProjectReviewDialog

    ensure_help_provider()  # SetHelpText stores nothing without a provider
    built = [
        ProjectReviewDialog(None, _changes()),
        CommandApprovalDialog(None, assess_command("rm -rf x", tmp_path), "Remove."),
        AllowedCommandsDialog(None, AllowList(tmp_path, "k"), "p"),
    ]
    try:
        for dialog in built:
            for child in dialog.GetChildren():
                if isinstance(child, (wx.Button, wx.TextCtrl, wx.ListBox, wx.CheckBox)):
                    assert child.GetHelpText().strip(), (type(dialog).__name__, child.GetLabel())
    finally:
        for dialog in built:
            dialog.Destroy()


def test_bypass_is_named_each_turn_and_ask_first_turns_it_off(
    wx_session_app: Any, tmp_path: Path
) -> None:
    """#2578: never the default, said for the whole turn, one step back to ask-first."""
    from types import SimpleNamespace

    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    allow = AllowList(tmp_path, "k")
    assert allow.bypass is False  # never the default
    allow.set_bypass(True)
    turns: list[str] = []

    class _Runner:
        allow_list = allow
        registry = None
        emit = None

        def __init__(self) -> None:
            self.turns: list[str] = []

        def start(self, instruction: str, coach: bool = False) -> object:
            self.turns.append(instruction)
            turns.append(instruction)
            return SimpleNamespace(run=lambda: None)

    said: list[str] = []
    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _u: _Runner(),
        make_host=lambda _b, _n: None,
        project="proj",
        submit=lambda *_a, **_k: None,
    )
    window = ProjectTaskWindow(None, hooks)
    try:
        window.instruction.SetValue("Run the tests.")
        window.send()
        assert turns == ["Run the tests."]
        assert "Commands run without asking in this project, this turn included." in (
            window.transcript.GetValue()
        )
        assert "Commands run without asking" in window.status.GetValue()

        window.ask_first()

        assert allow.bypass is False
        assert said[-1].startswith("Asking first again.")
        assert "without asking" not in window.status.GetValue()
    finally:
        window._running = False
        window.Destroy()


def test_a_question_answered_by_stop_never_opens_afterwards(
    wx_session_app: Any, wx_call_after: Any
) -> None:
    """Stop answers every waiting question "no"; a queued ask must not reopen one."""
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow, _Waiting

    hooks = ProjectTaskHooks(
        announce=lambda _m: None,
        connection="copilot",
        make_runner=lambda _a, _u: None,
        make_host=lambda _b, _n: None,
        project="proj",
    )
    window = ProjectTaskWindow(None, hooks)
    opened: list[str] = []
    queue: list[tuple[Any, tuple[Any, ...]]] = []
    wx_call_after(lambda fn, *args: queue.append((fn, args)))
    try:
        waiting = _Waiting(lambda: opened.append("asked") or "yes", "no")
        window._present_next.append(waiting)

        class _Activate:
            def Skip(self) -> None:
                pass

            def GetActive(self) -> bool:
                return True

        window._on_activate(_Activate())  # posts _ask_now, as coming back to the window does
        assert len(queue) == 1
        waiting.answer(waiting.default)  # Stop answers it first
        for fn, args in queue:
            fn(*args)
        assert opened == []
        assert waiting.future.result() == "no"
        # A question still waiting is asked as before.
        live = _Waiting(lambda: opened.append("asked") or "yes", "no")
        window._ask_now(live)
        assert opened == ["asked"] and live.future.result() == "yes"
    finally:
        window.Destroy()


def test_heavy_command_turn_keeps_details_and_speaks_distinct_failures_once(
    wx_session_app: Any, tmp_path: Path
) -> None:
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    said: list[str] = []
    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _u: None,
        make_host=lambda _b, _n: None,
        project="proj",
    )
    window = ProjectTaskWindow(None, hooks)
    try:
        window._write("Reading this.")
        window.transcript.SetSelection(0, 7)
        for index in range(48):
            window.command_finished(f"Command {index} succeeded.", tmp_path, True)
            if index % 4 == 0:
                window.command_finished("Command blocked.", tmp_path, False)
        assert said == ["Command blocked."]
        assert "Command 47 succeeded." in window.transcript.GetValue()
        assert window.transcript.GetSelection() == (0, 7)
        assert "Output" in window.project_buttons
    finally:
        window.Destroy()
