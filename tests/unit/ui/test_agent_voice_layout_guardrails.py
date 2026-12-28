"""Keyboard routes and real scrolling bounds for native learning/voice surfaces."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.settings import Settings
from quill.ui import agent_voice_host
from quill.ui.agent_practice_dialog import AgentPracticeDialog
from tests.unit.ui import agent_voice_layout_builders as builds
from tests.unit.ui import ai_layout_probe as layout


@pytest.fixture(autouse=True)
def _help_provider():
    """Full and Lite startup install this before any control exists.

    Without it ``SetHelpText`` stores nothing, so the help assertions below
    passed only when an earlier test in the same process had installed it.
    """
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)


def test_key_reveal_preserves_composer_focus_and_does_not_duplicate_frame_routes(monkeypatch):
    composer = object()
    focus = [composer]
    events = []
    binding = agent_voice_host.AgentVoiceBinding.__new__(agent_voice_host.AgentVoiceBinding)
    settings = Settings()
    settings.agent_voice_input_enabled = True
    binding.hooks = SimpleNamespace(settings=settings)
    binding.closed = False
    binding.continuous = None
    binding.key_available = lambda: True
    binding.composer = lambda: composer
    binding.pending = lambda: None
    binding.window = object()
    binding.parent = object()
    binding.panel = SimpleNamespace(
        IsShown=lambda: False, key_pressed=lambda **kwargs: events.append(("start", kwargs))
    )
    binding.sizer = SimpleNamespace(Show=lambda *_: events.append("reveal"))
    binding.timer = SimpleNamespace(IsRunning=lambda: False, Start=lambda _: events.append("timer"))
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: focus[0])
    monkeypatch.setattr(agent_voice_host, "reveal_voice_panel", lambda *_: events.append("fit"))
    key = SimpleNamespace(
        GetKeyCode=lambda: wx.WXK_F9,
        ControlDown=lambda: True,
        AltDown=lambda: False,
        ShiftDown=lambda: False,
    )
    assert binding.handle_key(key)
    assert events == ["reveal", "fit", ("start", {"key_down": True}), "timer"]
    assert focus[0] is composer
    focus[0] = object()
    assert not binding.handle_key(key)
    assert len(events) == 4


def test_voice_f1_handles_only_visible_panel_descendants(monkeypatch):
    notes = []
    voice_control = SimpleNamespace(GetHelpText=lambda: "Choose installed local voice")
    focus = [voice_control]
    binding = agent_voice_host.AgentVoiceBinding.__new__(agent_voice_host.AgentVoiceBinding)
    binding.closed = False
    binding.continuous = None
    binding.key_available = lambda: False
    binding.panel = SimpleNamespace(
        IsShown=lambda: True,
        IsDescendant=lambda control: control is voice_control,
        GetHelpText=lambda: "Agent voice controls",
    )
    binding._announce = notes.append
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: focus[0])
    event = SimpleNamespace(GetKeyCode=lambda: wx.WXK_F1, HasAnyModifiers=lambda: False)
    assert binding.handle_key(event)
    assert notes == ["Choose installed local voice"]
    focus[0] = SimpleNamespace(GetHelpText=lambda: "Real task")
    assert not binding.handle_key(event)
    assert notes == ["Choose installed local voice"]


def test_practice_keyboard_cycles_native_pages_without_live_commands():
    selected, focused = [0], []
    pages = SimpleNamespace(
        GetSelection=lambda: selected[0],
        GetPageCount=lambda: 3,
        SetSelection=lambda index: selected.__setitem__(0, index),
        SetFocus=lambda: focused.append(True),
    )
    dialog = SimpleNamespace(pages=pages)
    event = SimpleNamespace(
        GetKeyCode=lambda: wx.WXK_TAB,
        ControlDown=lambda: True,
        AltDown=lambda: False,
        ShiftDown=lambda: False,
    )
    AgentPracticeDialog._help(dialog, event)
    assert selected == [1] and focused == [True]
    AgentPracticeDialog._help(dialog, event)
    AgentPracticeDialog._help(dialog, event)
    assert selected == [0]
    event.ShiftDown = lambda: True
    AgentPracticeDialog._help(dialog, event)
    assert selected == [2]


DISPLAY_REQUIRED = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="real native wx geometry/focus requires a display",
)


def _scroll_reaches(panel, control) -> None:
    panel.OnChildFocus(wx.ChildFocusEvent(control))
    rect = panel.GetChildRectRelativeToSelf(control)
    client = panel.GetClientSize()
    assert -2 <= rect.y < client.height
    assert rect.bottom <= client.height + 2
    assert rect.width >= control.GetBestSize().width - 2
    assert rect.x < client.width


@DISPLAY_REQUIRED
@pytest.mark.parametrize("scale", layout.SCALES)
def test_open_agent_voice_panel_has_focus_scroll_and_no_parent_mnemonic_conflict(
    wx_session_app, scale
):
    with layout.at_scale(scale):
        window = builds.voice_task()
        try:
            report = layout.measure(window, "voice-panel-focus", scale)
            assert layout.problems(report) == []
            assert layout.contrast_problems(report) == []
            panel = window._views._voice.panel
            assert panel.scrollIntoView
            panel.FitInside()
            assert window.send_button.GetLabel() == "&Send"
            for control in (
                panel.input_enabled,
                panel.command_mode,
                panel.start,
                panel.voice_scope,
                panel.review,
                panel.insert,
                panel.insert_selection,
                panel.voice,
                panel.stop_reply,
            ):
                assert "&" not in control.GetLabel()
                assert control.GetHelpText()
                _scroll_reaches(panel, control)
            assert not panel.capture.active
        finally:
            window.Destroy()


@DISPLAY_REQUIRED
@pytest.mark.parametrize("scale", layout.SCALES)
def test_dynamic_preset_review_rows_are_reachable_at_each_scale(wx_session_app, scale):
    with layout.at_scale(scale):
        dialog = builds.learning(False)
        try:
            report = layout.measure(dialog, "learning-scroll", scale)
            assert layout.problems(report) == []
            assert layout.contrast_problems(report) == []
            assert dialog.check_panel.scrollIntoView
            dialog.check_panel.FitInside()
            assert dialog.change_checks
            for box in dialog.change_checks:
                _scroll_reaches(dialog.check_panel, box)
                assert box.GetHelpText()
        finally:
            dialog.finish()
            dialog.Destroy()


@DISPLAY_REQUIRED
@pytest.mark.parametrize("scale", layout.SCALES)
def test_practice_workbench_reader_scrolls_to_real_message_review_at_each_scale(
    wx_session_app, scale
):
    with layout.at_scale(scale):
        dialog = builds.practice("workbench", 1)()
        try:
            report = layout.measure(dialog, "practice-workbench-scroll", scale)
            assert layout.problems(report) == []
            assert layout.contrast_problems(report) == []
            page = dialog.pages.GetPage(1)
            assert page.scrollIntoView
            page.FitInside()
            for control in (
                dialog.reader.sessions,
                dialog.reader.messages,
                dialog.reader.review,
                dialog.reader.changes,
                dialog.reader.problems,
            ):
                assert control.GetSize().height >= control.GetCharHeight()
                page.OnChildFocus(wx.ChildFocusEvent(control))
                rectangle = page.GetChildRectRelativeToSelf(control)
                client = page.GetClientSize()
                assert rectangle.y < client.height and rectangle.bottom > 0
                assert control.GetHelpText()
        finally:
            dialog.close_sample()
            dialog.Destroy()


@DISPLAY_REQUIRED
def test_review_insert_button_uses_actual_native_composer_range(wx_session_app, monkeypatch):
    from quill.core.ai.voice_capture import CaptureResult, CaptureRoute

    window = builds.voice_task()
    try:
        panel = window._views._voice.panel
        composer = panel._target.composer()
        composer.SetValue("🎄 first\nKeep target suffix\nlast")
        composer.SetSelection(composer.XYToPosition(5, 1), composer.XYToPosition(11, 1))
        assert composer.GetStringSelection() == "target"
        # Replace only the microphone start with a synthetic success. The
        # actual panel binds the original composer and conversation context,
        # then receives a final review exactly as the capture callback would.
        monkeypatch.setattr(panel.capture, "start", lambda **_: True)

        def final_review(text: str) -> None:
            assert panel.start_listening()
            assert panel._command_context == panel.command_context()
            assert panel._expected is not None
            assert panel._expected.same_as(panel._target.target())
            panel._completed(CaptureResult(CaptureRoute.DRAFT, text))

        final_review("reviewed")
        assert panel.insert_selection.IsEnabled()
        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, panel.insert_selection.GetId())
        event.SetEventObject(panel.insert_selection)
        panel.insert_selection.ProcessWindowEvent(event)
        assert composer.GetValue().replace("\r\n", "\n") == "🎄 first\nKeep reviewed suffix\nlast"
        assert panel._result is None
        assert not panel.insert_selection.IsEnabled()
        assert not window._running

        # Selection changes after capture are a refusal, not a move to end.
        composer.SetSelection(0, 0)
        final_review("stale review")
        assert panel.insert_selection.IsEnabled()
        composer.SetSelection(1, 1)
        before = composer.GetValue()
        panel.insert_selection.ProcessWindowEvent(event)
        assert composer.GetValue() == before
        assert panel._result.text == "stale review"
        assert not panel.insert_selection.IsEnabled()
        assert not window._running

        # An unchanged composer range cannot authorize insertion into a
        # different conversation turn. Exercise the real model, not a fake
        # context callback, and retain the text for copying after refusal.
        final_review("stale turn review")
        window._views.model.start_turn("Synthetic new turn")
        assert panel._expected.same_as(panel._target.target())
        assert panel._command_context != panel.command_context()
        before = composer.GetValue()
        panel.insert_selection.ProcessWindowEvent(event)
        assert composer.GetValue() == before
        assert panel._result.text == "stale turn review"
        assert not panel.insert_selection.IsEnabled()
        assert not window._running
    finally:
        window.Destroy()
