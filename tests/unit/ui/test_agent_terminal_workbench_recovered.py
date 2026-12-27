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
from quill.ui.agent_terminal_dispatch import dispatch_command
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
