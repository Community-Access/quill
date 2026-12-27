"""One actual task Send/Steer ingress; fake runners only, no external services."""

import os
import sys
from types import SimpleNamespace

import pytest

from quill.core.ai.conversation_model import ConversationModel
from quill.core.ai.task_messages import QueuedMessages
from quill.ui.agent_native_draft import DRAFT_CHANGED, NativeDraftLease, TaskDraftControl
from quill.ui.agent_runtime_owner import AgentRuntimeOwner
from quill.ui.agent_task_send import send_task_instruction
from quill.ui.agent_window_queue import AgentQueueMixin
from tests.unit.ui.agent_native_draft_fixtures import DraftControl, bind_draft


def actor():
    calls = []
    notices = []
    window = SimpleNamespace(
        instruction=DraftControl("Keep this instruction"),
        _model=ConversationModel(),
        _plan_review_waiting=lambda: False,
        _views=None,
        _running=False,
        _runner=None,
        _hooks=SimpleNamespace(announce=notices.append),
        _write_message=lambda *args, **kwargs: calls.append(("message", args, kwargs)),
        _release_hold=lambda: None,
        _start=lambda *args, **kw: calls.append(("start", args, kw)),
        _queue=QueuedMessages(),
        _turn_is_stopping=lambda: False,
        _write=lambda _: None,
        _tell=notices.append,
        _refresh_queue=lambda: None,
        _steer_text=lambda text: calls.append(("steer", text)) or True,
    )
    window._queue_message = lambda text: AgentQueueMixin._queue_message(window, text)
    window._send_while_running = lambda text, **kw: AgentQueueMixin._send_while_running(
        window, text, **kw
    )
    bind_draft(window)
    return window, calls, notices


def test_exact_registered_owner_and_one_shot_receipt():
    window, _, _ = actor()
    owner = AgentRuntimeOwner(lambda callback: callback())
    other = AgentRuntimeOwner(lambda callback: callback())
    lease = window._draft_lease
    window._runtime_owner = owner
    window._runtime_key = owner.register(
        window._model, close_idle=lambda: None, request_stop=lambda: None
    )
    try:
        assert not lease.current()
        owner.retain_draft(window._runtime_key, window._model, lease)
        receipt = lease.capture()
        assert receipt is not None
        with pytest.raises(ValueError):
            owner.retain_draft(window._runtime_key, window._model, NativeDraftLease(window))
        window._runtime_owner = other
        assert not lease.current() and not lease.consume(receipt)
        window._runtime_owner = owner
        key = window._runtime_key
        window._runtime_key = ""
        assert not lease.current()
        window._runtime_key = key
        old = window.instruction
        window.instruction = DraftControl(receipt.text)
        assert not lease.current()
        window.instruction = old
        assert lease.consume(receipt)
        assert not lease.consume(receipt)
        assert not old.GetValue()
        owner.release(window._runtime_key)
        assert not lease.current() and lease.capture() is None
    finally:
        owner.close()
        other.close()


@pytest.mark.parametrize("change", ["changed_back", "selection", "caret", "cancel", "owner"])
def test_context_review_preserves_exact_stale_draft(change):
    window, calls, notices = actor()
    control = window.instruction
    prepared = SimpleNamespace(labels=("reviewed",))
    original = control.GetValue()

    def review(_text):
        if change == "changed_back":
            control.ChangeValue("new")
            control.ChangeValue(original)
        elif change == "selection":
            control.SetSelection(0, 4)
        elif change == "caret":
            control.SetInsertionPoint(2)
        elif change == "owner":
            window._model = ConversationModel()
        return None if change == "cancel" else prepared

    window._context_owner = SimpleNamespace(draft=SimpleNamespace(items=(object(),)), review=review)
    send_task_instruction(window)
    assert control.GetValue() == original and not calls
    if change != "cancel":
        assert DRAFT_CHANGED in notices


def test_queue_stop_and_returned_steer_use_same_control():
    window, calls, _ = actor()
    control = window.instruction
    window._running = True
    window._runner = object()
    send_task_instruction(window)
    assert [item.text for item in window._queue.items()] == ["Keep this instruction"]
    assert not control.GetValue() and not calls
    control.ChangeValue("steer")
    AgentQueueMixin.steer(window)
    assert calls == [("steer", "steer")] and not control.GetValue()
    AgentQueueMixin._steer_settled(window, "returned", "steer")
    assert control.GetValue() == "steer"
    control.ChangeValue("newer draft")
    AgentQueueMixin._steer_settled(window, "returned", "another steer")
    assert control.GetValue() == "newer draft"
    assert [item.text for item in window._queue.items()][0] == "another steer"
    window._turn_is_stopping = lambda: True
    send_task_instruction(window)
    assert control.GetValue() == "newer draft"


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx display"
)
def test_native_control_revision_and_existing_voice_writer(wx_session_app):
    import wx

    from quill.ui.agent_voice_composer_target import NativeComposerVoiceTarget

    parent = wx.Frame(None)
    voice = None
    try:
        from quill.ui.ai_prompt_box import make_prompt_box

        control = make_prompt_box(
            parent,
            name="Instruction",
            purpose="Write the task instruction.",
            send=lambda: None,
            announce=lambda _: None,
            task_draft=True,
        )
        assert isinstance(control, TaskDraftControl)
        assert control.GetName() == "Instruction"
        control.ChangeValue("first")
        window = SimpleNamespace(instruction=control, _model=ConversationModel())
        lease = NativeDraftLease(window)
        window._draft_lease = lease
        receipt = lease.capture()
        assert receipt is not None
        control.ChangeValue("different")
        control.ChangeValue("first")
        assert not lease.unchanged(receipt)
        receipt = lease.capture()
        selection = control.GetSelection()
        control.SetSelection(0, 2)
        control.SetSelection(*selection)
        assert not lease.unchanged(receipt)
        voice = NativeComposerVoiceTarget(lambda: control, lambda: None)
        target = voice.target()
        receipt = lease.capture()
        assert voice.append(target, "reviewed local words")
        assert control.GetValue().endswith("reviewed local words")
        assert not lease.unchanged(receipt)
    finally:
        if voice is not None:
            voice.close()
        parent.Destroy()


def test_existing_voice_writer_invalidates_same_send_receipt():
    from quill.ui.agent_voice_composer_target import NativeComposerVoiceTarget

    window, _, _ = actor()
    control = window.instruction
    handlers = []
    control.Bind = lambda _event, handler: handlers.append(handler)
    control.Unbind = lambda _event, handler: handlers.remove(handler)

    def replace(start, end, text):
        control.ChangeValue(control.GetValue()[:start] + text + control.GetValue()[end:])
        for callback in handlers[:]:
            callback(SimpleNamespace(Skip=lambda: None))

    control.Replace = replace
    control.SetSelection(0, 4)
    lease = window._draft_lease
    receipt = lease.capture()
    voice = NativeComposerVoiceTarget(lambda: control, lambda: None)
    try:
        target = voice.target()
        assert voice.insert_selection(target, "Save")
        assert control.GetValue() == "Save this instruction"
        assert not lease.unchanged(receipt)
        assert not voice.insert_selection(target, "stale")
    finally:
        voice.close()


def test_injected_scheduler_preserves_local_ingress_without_registering():
    from quill.ui.agent_runtime_window import AgentRuntimeMixin

    window, calls, _ = actor()
    owner = AgentRuntimeOwner(lambda callback: callback())
    window._hooks.runtime_owner = owner
    submit = lambda *_args: None  # noqa: E731 - exact injected callback identity
    window._hooks.submit = submit
    try:
        AgentRuntimeMixin._register_runtime(window)
        assert not window._runtime_key and window._draft_lease.current()
        send_task_instruction(window)
        assert calls[-1] == ("start", ("Keep this instruction",), {})
        window._hooks.submit = lambda *_args: None
        assert not window._draft_lease.current()
    finally:
        AgentRuntimeMixin._release_runtime(window)
        owner.close()


@pytest.mark.parametrize("closing", ["window", "control", "parent"])
def test_scheduled_destroy_keeps_queued_send_and_reviewed_receipt(closing, monkeypatch):
    import wx

    window, calls, _ = actor()
    parent = object()
    owner = AgentRuntimeOwner(lambda _fn: None, parent=parent)
    window._runtime_owner = owner
    window._runtime_key = owner.register(
        window._model, close_idle=lambda: None, request_stop=lambda: None
    )
    lease = window._draft_lease
    try:
        owner.retain_draft(window._runtime_key, window._model, lease)
        receipt = lease.capture()
        assert receipt is not None
        deleting = {"window": window, "control": window.instruction, "parent": parent}[closing]
        monkeypatch.setattr(
            wx,
            "GetApp",
            lambda: SimpleNamespace(
                IsScheduledForDestruction=lambda candidate: candidate is deleting
            ),
        )
        assert not lease.current() and not lease.consume(receipt)
        send_task_instruction(window)
        assert window.instruction.GetValue() == receipt.text and not calls
    finally:
        owner.close()
