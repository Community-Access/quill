"""Actual pending approval owner, reviewed parent, and late native results."""

from __future__ import annotations

import os
import sys
from concurrent.futures import Future
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.activity_stream import PendingQueue
from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.approvals import ApprovalChoice, ApprovalRequest
from quill.core.ai.conversation_model import ConversationModel
from quill.core.ai.family_tools import FamilyTool
from quill.ui import agent_approval, agent_window
from tests.unit.ui.test_agent_owner_parked_requests import Controller


@pytest.fixture
def actor():
    owner = Controller()
    runtime = owner._runtime_owner
    try:
        yield owner
    finally:
        runtime.close()


def request():
    return ApprovalRequest(FamilyTool("doc.test", "Test", lambda _args: None), "Review edit")


@pytest.mark.parametrize(
    "mutation", ["model", "owner", "future", "stop", "closed", "summary", "tool"]
)
def test_actual_pending_modal_never_authorizes_replaced_identity(actor, monkeypatch, mutation):
    original = request()
    actor._present(original)
    item = actor.pending.waiting()[0]
    old_future = original._future
    old_model = actor._model
    old_record = actor._pending_model_ids[item.id]
    replacements = []

    def modal(parent, _summary, *, logical_owner):
        assert parent is actor and logical_owner is actor
        assert actor._explicit_presenting is item
        if mutation == "model":
            # The replacement task also has pending integer row 1. It is
            # not the original model record, despite its equal display ID.
            actor._model = ConversationModel()
            actor._model.start_turn("Other task")
            actor._activity_pending = PendingQueue()
            other = actor._pending_add("Different approval")
            assert other.id == item.id
            replacements.append((other, actor._pending_model_ids[other.id]))
        elif mutation == "owner":
            actor._runtime_owner = object()
        elif mutation == "future":
            original._future = Future()
        elif mutation == "summary":
            original.summary = "Different action"
        elif mutation == "tool":
            original.tool = FamilyTool("doc.other", "Different", lambda _args: None)
        elif mutation == "stop":
            original.answer(ApprovalChoice.DENY)
            actor._pending_withdraw_all()
            actor._forget_questions()
        elif mutation == "closed":
            actor.IsBeingDeleted = lambda: True
        return ApprovalChoice.TASK  # delayed stale modal result, not permission

    monkeypatch.setattr(agent_window, "ask_approval", modal)
    actor.answer_pending(item)
    assert old_future.result() is ApprovalChoice.DENY
    assert not getattr(actor, "_granted", False)
    if mutation == "future":
        assert not original._future.done()
    if replacements:
        other, identity = replacements[0]
        assert other.waiting and actor._model.record(identity).state.value == "pending"
        assert old_model.record(old_record).state.value == "pending"


def test_policy_change_keeps_same_waiting_request_until_explicit_answer(actor, monkeypatch):
    original = request()
    actor._present(original)
    item = actor.pending.waiting()[0]

    def modal(parent, _summary, *, logical_owner):
        assert parent is actor and logical_owner is actor
        actor._presentation_policy = Presenting(True)
        return ApprovalChoice.ONCE

    monkeypatch.setattr(agent_window, "ask_approval", modal)
    actor.answer_pending(item)
    assert not original.answered and item.waiting and actor._parked
    actor._presentation_policy = Presenting(False)
    monkeypatch.setattr(agent_window, "ask_approval", lambda _p, _s, **_kw: ApprovalChoice.ONCE)
    actor.answer_pending(item)
    assert original._future.result() is ApprovalChoice.ONCE and not item.waiting


def test_exact_current_actual_owner_keeps_focus_and_selected_pending(actor, monkeypatch):
    original = request()
    actor._present(original)
    item = actor.pending.waiting()[0]
    focused = []

    class Launcher:
        def IsShownOnScreen(self):
            return True

        def IsEnabled(self):
            return True

        def SetFocus(self):
            focused.append(self)

    launcher = Launcher()
    focus = [launcher]
    actor.IsDescendant = lambda control: control is launcher
    actor.IsActive = lambda: True
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: focus[0])

    def modal(parent, _summary, *, logical_owner):
        assert parent is actor and logical_owner is actor
        focus[0] = None  # native modal just closed
        return ApprovalChoice.ONCE

    monkeypatch.setattr(agent_window, "ask_approval", modal)
    actor.answer_pending(item)
    assert original._future.result() is ApprovalChoice.ONCE
    assert focused == [launcher]


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx display"
)
def test_actual_dialog_guided_policy_belongs_to_logical_owner_not_visual_parent(
    wx_session_app, monkeypatch
):
    visual = wx.Frame(None)
    logical = wx.Frame(None)
    logical._views = SimpleNamespace(look=SimpleNamespace(look="guided"))
    try:

        def show(dialog, _label):
            assert dialog.GetParent() is visual
            assert not dialog.task.IsEnabled()
            return wx.ID_YES  # direct modal code cannot override Guided supervision

        monkeypatch.setattr(agent_approval, "show_modal_dialog", show)
        assert (
            agent_approval.ask_approval(visual, "Review an edit", logical_owner=logical)
            is ApprovalChoice.DENY
        )
    finally:
        logical.Destroy()
        visual.Destroy()


@pytest.mark.parametrize(
    "guided_at_open,guided_after", [(True, False), (False, True), (True, True)]
)
def test_actual_approval_result_uses_logical_owner_policy_even_when_visual_differs(
    monkeypatch, guided_at_open, guided_after
):
    visual = SimpleNamespace(_views=SimpleNamespace(look=SimpleNamespace(look="classic")))
    logical = SimpleNamespace(
        _views=SimpleNamespace(look=SimpleNamespace(look="guided" if guided_at_open else "classic"))
    )
    received = []

    def dialog(parent, summary, announce, *, logical_owner):
        received.append((parent, summary, logical_owner))
        return SimpleNamespace(Destroy=lambda: None)

    def show(_dialog, _label):
        logical._views.look.look = "guided" if guided_after else "classic"
        return wx.ID_YES

    monkeypatch.setattr(agent_approval, "ApprovalDialog", dialog)
    monkeypatch.setattr(agent_approval, "show_modal_dialog", show)
    assert (
        agent_approval.ask_approval(visual, "Review", logical_owner=logical) is ApprovalChoice.DENY
    )
    assert received == [(visual, "Review", logical)]


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx display"
)
def test_registered_native_task_uses_its_actual_approval_dialog_and_selected_future(
    wx_session_app, monkeypatch
):
    from quill.ui.agent_runtime_owner import runtime_for
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    parent = wx.Frame(None)
    parent.Show()
    task = AgentWindow(
        parent,
        AgentTaskHooks(
            announce=lambda _: None,
            connection="copilot",
            make_runner=lambda *_args: None,
            make_host=lambda *_args: None,
            runtime_owner=runtime_for(parent),
        ),
    )
    task.Show()
    task._running = True
    task._model.start_turn("Test explicit request")
    original = request()
    seen = []

    def show(dialog, _label):
        # Native dialog and actual owner, no provider session or synthetic
        # approval route: this replaces only the user's final button press.
        assert dialog.GetParent() is task
        pending = task.pending.waiting()
        assert len(pending) == 1
        assert task._pending_requests[id(original)] is pending[0]
        seen.append(pending[0])
        return wx.ID_OK

    monkeypatch.setattr(agent_approval, "show_modal_dialog", show)
    try:
        task._present(original)
        if not original.answered:
            task.answer_pending(task.pending.waiting()[0])
        assert original._future.result(timeout=1) is ApprovalChoice.ONCE
        assert len(seen) == 1 and not seen[0].waiting
    finally:
        task._running = False
        task.Destroy()
        parent.Destroy()


@pytest.mark.parametrize("replacement_done", [False, True])
def test_original_parked_waiter_cannot_be_replaced_before_answer(
    actor, monkeypatch, replacement_done
):
    original = request()
    actor._present(original)
    item = actor.pending.waiting()[0]
    old_future = original._future
    replacement = Future()
    original._future = replacement
    if replacement_done:
        replacement.set_result(ApprovalChoice.ONCE)
    shown = []
    monkeypatch.setattr(agent_window, "ask_approval", lambda *_a, **_kw: shown.append(True))
    actor.answer_pending(item)
    assert old_future.result() is ApprovalChoice.DENY
    assert not shown and not getattr(actor, "_granted", False)
    assert replacement.done() is replacement_done
    if replacement_done:
        assert replacement.result() is ApprovalChoice.ONCE
    assert not item.waiting  # only the original exact row records its denial
