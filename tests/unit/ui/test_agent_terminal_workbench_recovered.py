"""Reconstructed native Terminal/Workbench routes: no provider or shell."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.agent_look_preferences import CLASSIC, TERMINAL, WORKBENCH, LookPreference
from quill.core.ai.agent_terminal_commands import SlashCommand, parse_slash
from quill.core.ai.conversation_model import Change, ConversationModel, RecordKind
from quill.ui.agent_terminal_dispatch import available_commands, dispatch_command
from quill.ui.agent_terminal_panel import AgentTerminalPanel, terminal_line
from quill.ui.agent_workbench_panel import change_rows
from quill.ui.native_agent_views import NativeAgentViews


class Prompt:
    def __init__(self, text):
        self.value = text
        self.selection = (1, 2)

    def GetValue(self):
        return self.value

    def GetSelection(self):
        return self.selection

    def ChangeValue(self, value):
        self.value = value

    def SetSelection(self, start, end):
        self.selection = (start, end)


@pytest.mark.parametrize(
    ("draft", "expected", "consumed", "announced"),
    [
        ("/he", "/help", True, False),
        ("/help", "/help", False, False),
        ("/HELP", "/HELP", False, False),
        ("/st", "/st", False, True),
        ("ordinary draft", "ordinary draft", False, False),
    ],
)
def test_terminal_tab_completion_never_traps_focus(
    monkeypatch, draft, expected, consumed, announced
):
    prompt = Prompt(draft)
    prompt.SetInsertionPointEnd = lambda: prompt.SetSelection(len(prompt.value), len(prompt.value))
    notices = []
    host = SimpleNamespace(
        _composer=lambda: prompt,
        _available=lambda: tuple(SlashCommand),
        _announce=notices.append,
    )
    event = SimpleNamespace(
        GetKeyCode=lambda: wx.WXK_TAB,
        AltDown=lambda: False,
        ShiftDown=lambda: False,
        ControlDown=lambda: False,
    )
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: prompt))
    assert AgentTerminalPanel.handle_prompt_key(host, event) is consumed
    assert prompt.value == expected
    assert bool(notices) is announced
    if consumed:
        assert not AgentTerminalPanel.handle_prompt_key(host, event)
        assert prompt.value == expected
        assert not notices


def test_terminal_dispatch_only_existing_routes_and_refusals_keep_draft():
    calls = []
    notices = []
    host = SimpleNamespace(
        window=SimpleNamespace(stop=lambda: calls.append("stop")),
        _announce=notices.append,
        model=ConversationModel(),
    )
    prompt = Prompt("/stop extra")
    dispatch_command(host, prompt, parse_slash(prompt.value))
    assert prompt.value == "/stop extra" and not calls
    prompt.value = "/undo"
    dispatch_command(host, prompt, parse_slash(prompt.value))
    assert prompt.value == "/undo" and not calls
    prompt.value = "/stop"
    dispatch_command(host, prompt, parse_slash(prompt.value))
    assert prompt.value == "" and calls == ["stop"]


def test_steer_refused_preserves_original_draft_and_selection():
    prompt = Prompt("/steer keep  these spaces")
    host = SimpleNamespace(
        window=SimpleNamespace(_running=True, _turn_is_stopping=lambda: False, steer=lambda: None),
        _announce=lambda _text: None,
    )
    dispatch_command(host, prompt, parse_slash(prompt.value))
    assert prompt.value == "/steer keep  these spaces"
    assert prompt.selection == (1, 2)


def test_terminal_record_and_workbench_changes_from_actual_model():
    model = ConversationModel()
    instruction = model.start_turn("First\nSecond")
    assert terminal_line(instruction) == "you> [done] First Second\n"
    row = model.append(RecordKind.FILE_CHANGE, "Proposal", change=Change("a.py", "modified", ()))
    assert change_rows(model)[0].id == row.id
    assert "Proposed" in change_rows(model)[0].label
    model.set_changes(row.id, Change("a.py", "modified", (), accepted=True))
    assert "Accepted for application" in change_rows(model)[0].label


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_terminal_and_workbench_switch_preserves_real_composer_and_terminal_selection(
    wx_session_app, tmp_path
):
    frame = wx.Frame(None, title="Recovered looks")
    panel = wx.Panel(frame)
    sizer = wx.BoxSizer(wx.VERTICAL)
    panel.SetSizer(sizer)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(panel, 1, wx.EXPAND)
    frame.SetSizer(outer)
    classic = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
    sizer.Add(classic, 1, wx.EXPAND)
    model = ConversationModel()
    holder = {}
    notices = []
    views = NativeAgentViews(
        model,
        lambda row: classic.AppendText(row.classic_text or ""),
        window=frame,
        parent=panel,
        sizer=sizer,
        classic=classic,
        composer=lambda: holder.get("composer"),
        announce=notices.append,
        window_kind="agent_task",
        data_dir=tmp_path,
    )
    composer = wx.TextCtrl(panel, value="unsent draft")
    holder["composer"] = composer
    sizer.Add(composer, 0, wx.EXPAND)
    frame.SetSize((800, 720))
    try:
        frame.Show()
        composer.SetFocus()
        composer.SetSelection(1, 4)
        model.start_turn("First instruction")
        views.use(LookPreference(TERMINAL), origin=composer)
        wx.Yield()
        assert composer.GetValue() == "unsent draft" and composer.GetSelection() == (1, 4)
        views.terminal.focus_messages()
        views.terminal.output.SetSelection(2, 7)
        for i in range(48):
            model.append(RecordKind.STEP, f"Step {i}")
        assert views.terminal.output.GetSelection() == (2, 7)
        assert not notices
        views.use(LookPreference(WORKBENCH), origin=views.terminal.output)
        assert views.workbench.IsShownOnScreen() and not views.terminal.IsShownOnScreen()
        views.use(LookPreference(TERMINAL), origin=views.workbench.messages)
        assert views.terminal.output.GetSelection() == (2, 7)
        views.use(LookPreference(CLASSIC), origin=views.terminal.output)
        assert classic.IsShownOnScreen() and not views.workbench.IsShownOnScreen()
    finally:
        views.close()
        frame.Destroy()
        wx.Yield()


def test_terminal_plan_only_stages_exact_unsent_draft_and_syncs_mode():
    from quill.ui.agent_window_plan import AgentPlanFirstMixin

    class Check:
        checked = False

        def IsEnabled(self):
            return True

        def SetValue(self, enabled):
            self.checked = enabled

        Check = SetValue

        def GetValue(self):
            return self.checked

    class Task(AgentPlanFirstMixin):
        _running = False
        _plan_pending_item = None
        _plan_checkbox = Check()
        _plan_first_menu = Check()
        _hooks = SimpleNamespace(announce=None)

        def send(self):
            pytest.fail("The slash command must never start an instruction.")

    notices = []
    task = Task()
    task._hooks.announce = notices.append
    prompt = Prompt("/plan review  headings")
    prompt.SetValue = prompt.ChangeValue
    prompt.SetInsertionPointEnd = lambda: prompt.SetSelection(len(prompt.value), len(prompt.value))
    host = SimpleNamespace(window=task, _announce=notices.append)
    assert SlashCommand.PLAN in available_commands(task)
    assert SlashCommand.MODEL not in available_commands(task)
    assert SlashCommand.UNDO not in available_commands(task)
    assert SlashCommand.PLAN not in available_commands(SimpleNamespace())
    intent = parse_slash(prompt.value)

    # A stale intent must not replace text typed after it was parsed.
    prompt.value = "Other unsent draft"
    dispatch_command(host, prompt, intent)
    assert prompt.value == "Other unsent draft"
    assert not task._plan_checked() and not task._plan_first_menu.checked

    prompt.value = "/plan review  headings"
    task._running = True
    dispatch_command(host, prompt, intent)
    assert prompt.value == "/plan review  headings"
    assert not task._plan_checked() and not task._plan_first_menu.checked

    task._running = False
    task._plan_pending_item = SimpleNamespace(waiting=True)
    dispatch_command(host, prompt, intent)
    assert prompt.value == "/plan review  headings"
    assert not task._plan_checked() and not task._plan_first_menu.checked

    task._plan_pending_item = None
    from quill.core.ai.agent_presenting import Presenting

    task._presentation_policy = Presenting(True)
    dispatch_command(host, prompt, intent)
    assert prompt.value == "/plan review  headings" and not task._plan_checked()
    task._presentation_policy = Presenting(False)
    task._held = "Earlier held task"
    dispatch_command(host, prompt, intent)
    assert prompt.value == "/plan review  headings" and not task._plan_checked()
    task._held = ""
    task.pending = SimpleNamespace(waiting=lambda: [object()])
    dispatch_command(host, prompt, intent)
    assert prompt.value == "/plan review  headings" and not task._plan_checked()
    task.pending = SimpleNamespace(waiting=lambda: [])
    dispatch_command(host, prompt, intent)
    assert prompt.value == "review  headings"
    assert task._plan_checked() and task._plan_first_menu.checked
    assert notices[-1] == "Plan First is on. Press Send to request a read-only plan."

    task._set_plan_first(False)
    prompt.value = "/plan"
    dispatch_command(host, prompt, parse_slash(prompt.value))
    assert task._plan_checked() and task._plan_first_menu.checked
    assert prompt.value == ""


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_terminal_plan_uses_real_native_toggle_and_menu(wx_session_app):
    from quill.ui.agent_window_plan import AgentPlanFirstMixin

    class Task(AgentPlanFirstMixin, wx.Frame):
        def __init__(self):
            super().__init__(None, title="Plan First terminal")
            self._running = False
            self.notices = []
            self._hooks = SimpleNamespace(plan_first_available=True, announce=self.notices.append)
            self.SetMenuBar(wx.MenuBar())
            panel = wx.Panel(self)
            sizer = wx.BoxSizer(wx.VERTICAL)
            self._build_plan_first(panel, sizer)
            self.instruction = wx.TextCtrl(panel, value="/plan review headings")
            sizer.Add(self.instruction)
            panel.SetSizer(sizer)

        def send(self):
            pytest.fail("The slash command must never launch a task.")

    task = Task()
    try:
        host = SimpleNamespace(window=task, _announce=task.notices.append)
        dispatch_command(host, task.instruction, parse_slash(task.instruction.GetValue()))
        assert task._plan_checkbox.GetValue()
        assert task._plan_first_menu.IsChecked()
        assert task.instruction.GetValue() == "review headings"
        assert task._plan_review_button.IsEnabled() is False

        # Native checkbox and menu events both use the same synchronization.
        task._plan_checkbox.SetValue(False)
        event = wx.CommandEvent(wx.wxEVT_CHECKBOX, task._plan_checkbox.GetId())
        event.SetInt(0)
        task._plan_checkbox.GetEventHandler().ProcessEvent(event)
        assert not task._plan_first_menu.IsChecked()
        task._plan_first_menu.Check(True)
        event = wx.CommandEvent(wx.wxEVT_MENU, task._plan_first_menu.GetId())
        event.SetInt(1)
        task.GetEventHandler().ProcessEvent(event)
        assert task._plan_checkbox.GetValue()
        assert task._plan_first_menu.IsChecked()
    finally:
        task.Destroy()
        wx.Yield()
