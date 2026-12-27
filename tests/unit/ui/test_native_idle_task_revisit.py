"""Exact live native focus/caret and stale owner refusal; no provider or duplicate task."""

import os
import sys
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import ConversationModel, Session
from quill.ui.agent_runtime_owner import AgentRuntimeOwner
from quill.ui.native_idle_task_revisit import NativeIdleTaskView


class Control:
    def __init__(self, frame, text="unsent"):
        self.frame = frame
        self.text = text
        self.selection = (1, 3)
        self.caret = 3
        self.focused = 0
        self.shown = True

    def IsShownOnScreen(self):
        return self.shown

    def IsEnabled(self):
        return True

    def SetFocus(self):
        self.focused += 1


class Window:
    _running = False
    _held = ""

    def __init__(self, owner, name):
        self._model = ConversationModel(Session(title=name))
        self._runtime_owner = owner
        self._runtime_key = owner.register(
            self._model, close_idle=lambda: None, request_stop=lambda: None
        )
        self._runner = object()
        self._approval = object()
        self._host_bridge = object()
        self.instruction = Control(self)
        self.review = Control(self, "existing review")
        self.raised = 0
        self.modal = False
        self.shown = True

    def IsBeingDeleted(self):
        return False

    def IsShownOnScreen(self):
        return self.shown

    def IsIconized(self):
        return False

    def IsEnabled(self):
        return True

    def _plan_review_waiting(self):
        return False

    def Raise(self):
        self.raised += 1


def bind(owner, window):
    view = NativeIdleTaskView(
        window,
        owner,
        modal_open=lambda win: win.modal,
        belongs=lambda child, win: child.frame is win,
    )
    owner.idle_revisit.register(
        window._model,
        available=view.available,
        focus_existing=view.focus_existing,
        view_revision=view.stamp,
    )
    return view


def test_exact_live_child_focus_preserves_composer_and_existing_reading_position():
    owner = AgentRuntimeOwner(lambda _fn: None)
    try:
        source = Window(owner, "First")
        target = Window(owner, "Second")
        bind(owner, source)
        view = bind(owner, target)
        view.remember(target.review)
        before = (
            target.instruction.text,
            target.instruction.selection,
            target.review.text,
            target.review.caret,
        )
        choice = owner.idle_revisit.choices(source._model)[0]
        assert target.raised == target.review.focused == 0
        assert owner.idle_revisit.revisit(source._model, choice, owner_confirmed=True)
        assert target.raised == target.review.focused == 1
        assert target.instruction.focused == 0
        assert before == (
            target.instruction.text,
            target.instruction.selection,
            target.review.text,
            target.review.caret,
        )
        assert not target._model.turns
    finally:
        owner.close()


@pytest.mark.parametrize(
    "changed",
    [
        "runner",
        "approval",
        "bridge",
        "control",
        "modal",
        "presenting",
        "pending",
        "hidden",
        "released",
    ],
)
def test_real_lease_refuses_stale_native_identity_or_unsafe_window(changed):
    owner = AgentRuntimeOwner(lambda _fn: None)
    try:
        source = Window(owner, "First")
        target = Window(owner, "Second")
        bind(owner, source)
        view = bind(owner, target)
        choice = owner.idle_revisit.choices(source._model)[0]
        if changed == "runner":
            target._runner = object()
        elif changed == "approval":
            target._approval = object()
        elif changed == "bridge":
            target._host_bridge = object()
        elif changed == "control":
            view.remember(target.review)
        elif changed == "modal":
            target.modal = True
        elif changed == "presenting":
            target._presentation_policy = Presenting(enabled=True)
        elif changed == "pending":
            target._pending_model_ids = {"actual": "question"}
        elif changed == "hidden":
            target.shown = False
        else:
            owner.release(target._runtime_key)
        assert not owner.idle_revisit.revisit(source._model, choice, owner_confirmed=True)
        assert target.raised == target.instruction.focused == target.review.focused == 0
    finally:
        owner.close()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_real_native_menu_and_existing_text_selection(wx_session_app):
    import wx

    from quill.ui.native_idle_task_revisit import install_idle_task_revisit

    owner = AgentRuntimeOwner(wx.CallAfter)

    def frame(name):
        window = wx.Frame(None, title=name)
        window._model = ConversationModel(Session(title=name))
        window._runtime_owner = owner
        window._runtime_key = owner.register(
            window._model, close_idle=lambda: None, request_stop=lambda: None
        )
        window._runner = None
        window._approval = object()
        window._host_bridge = None
        window._running = False
        window._held = ""
        window._plan_review_waiting = lambda: False
        window._hooks = SimpleNamespace(announce=lambda _s: None)
        window.instruction = wx.TextCtrl(window, value="unsent draft")
        bar = wx.MenuBar()
        bar.Append(wx.Menu(), "View")
        window.SetMenuBar(bar)
        install_idle_task_revisit(window, owner)
        window.Show()
        return window

    first = frame("First")
    second = frame("Second")
    try:
        assert (
            first.GetMenuBar().FindMenuItem("View", "Return to Open Idle Task...") != wx.NOT_FOUND
        )
        second.instruction.SetFocus()
        second.instruction.SetSelection(2, 6)
        wx.Yield()
        choices = owner.idle_revisit.choices(first._model)
        assert len(choices) == 1
        assert owner.idle_revisit.revisit(first._model, choices[0], owner_confirmed=True)
        assert second.instruction.GetValue() == "unsent draft"
        assert second.instruction.GetSelection() == (2, 6)
        assert not second._model.turns
    finally:
        owner.close()
        first.Destroy()
        second.Destroy()
        wx.Yield()
