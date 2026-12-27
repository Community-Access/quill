"""Fake local device, actual capture policy and actual native text send route."""

from types import MethodType, SimpleNamespace

import pytest
import wx

from quill.core.ai.agent_local_capture import AgentLocalCapture
from quill.core.ai.agent_release_send import ReleaseSend
from quill.core.ai.agent_voice_review_buffer import PriorVoiceReview
from quill.core.ai.conversation_model import SessionState
from quill.core.ai.hosted_chat import Conversation
from quill.core.ai.voice_capture import CaptureRoute
from quill.core.settings import Settings
from quill.core.windows_dictation.hold import HoldAction, HoldToTalk
from quill.core.windows_dictation.parser import RecognizedPhrase
from quill.ui import agent_release_send_host
from quill.ui.agent_release_send_host import NativeReleaseSend
from quill.ui.agent_voice_controls import AgentVoiceControls, NativeComposerVoiceTarget
from quill.ui.agent_voice_conversation_host import submit_text_only
from quill.ui.hosted_ai_chat import AiChatFrame


class Draft:
    def __init__(self):
        self.value = ""
        self.selection = (0, 0)
        self.deleted = False
        self._bound = None

    def GetValue(self):
        return self.value

    def GetSelection(self):
        return self.selection

    def SetSelection(self, *selection):
        self.selection = selection

    def SetInsertionPointEnd(self):
        pass

    def WriteText(self, value):
        self.value += value

    def IsEditable(self):
        return True

    def IsEnabled(self):
        return True

    def IsBeingDeleted(self):
        return self.deleted

    def Bind(self, _event, handler):
        self._bound = handler

    def Unbind(self, _event, *, handler):
        if self._bound == handler:
            self._bound = None
            return True
        return False


class Lock:
    held = False

    def take(self):
        self.held = True
        return ""

    def release(self):
        self.held = False


class Recorder:
    def __init__(self, listener):
        self.listener = listener

    def start(self, _microphone):
        pass

    def finish(self):
        pass

    def discard(self):
        pass

    def stop(self):
        pass


def rig(monkeypatch):
    draft, lock = Draft(), Lock()
    focus = [draft]
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: focus[0])
    monkeypatch.setattr(
        agent_release_send_host, "microphone_holder", lambda: object() if lock.held else None
    )
    calls, notes, results, devices, sent = [], [], [], [], []
    conversation = Conversation()
    service = SimpleNamespace(
        connection_in_use="text connection",
        unavailable_reason=lambda _: "",
        converse=lambda *args, **kwargs: calls.append((args, kwargs)),
    )
    window = SimpleNamespace(
        _message=draft,
        _busy=False,
        _service=service,
        _conversation=conversation,
        _status=SimpleNamespace(SetValue=notes.append),
        _announce=notes.append,
        _context=None,
        _ceiling=lambda: 100000,
        _asked=lambda: object(),
        _send_button=SimpleNamespace(Disable=lambda: None),
        _views=SimpleNamespace(
            handle_terminal_command=lambda _: pytest.fail("local command dispatch"),
        ),
        IsActive=lambda: True,
    )
    window._send = MethodType(AiChatFrame._send, window)
    pending = [None]
    target = NativeComposerVoiceTarget(lambda: draft, lambda: pending[0])
    settings = Settings()
    settings.agent_voice_input_enabled = True
    settings.windows_dictation_hold_to_talk = True
    panel = SimpleNamespace(
        settings=settings,
        _target=target,
        _expected=None,
        _result=None,
        _closed=False,
        _continuous_capture=False,
        _release_capture=False,
        _prior_review=PriorVoiceReview(),
        command_mode=SimpleNamespace(GetValue=lambda: False),
        readback=SimpleNamespace(stop=lambda: None, ready_to_listen=lambda: True),
        review=SimpleNamespace(ChangeValue=lambda _: None),
        _status=notes.append,
        _update_buttons=lambda: None,
        command=lambda _: pytest.fail("local command dispatch"),
        command_context=lambda: (id(conversation.model), len(conversation.model.turns)),
        _command_context=None,
        _hold=HoldToTalk(hold_enabled=True),
    )
    view = SimpleNamespace(window=window, model=conversation.model)
    binding = SimpleNamespace(
        composer=lambda: draft,
        pending=lambda: pending[0],
        panel=panel,
        closed=False,
        continuous=None,
    )
    host = NativeReleaseSend.__new__(NativeReleaseSend)
    host.view, host.binding, host.panel = view, binding, panel
    host.send = lambda: submit_text_only(window)
    panel.append_continuous = MethodType(AgentVoiceControls.append_continuous, panel)
    policy = ReleaseSend(current=host.current, submit_text=host.submit)
    host.policy = panel.release_send = policy
    host.item = SimpleNamespace(Check=lambda _: None)

    def factory(listener, *_):
        recorder = Recorder(listener)
        devices.append(recorder)
        return recorder

    def result(value):
        results.append(value)
        before = len(calls)
        AgentVoiceControls._completed(panel, value)
        sent.append(len(calls) > before)

    panel.capture = AgentLocalCapture(
        microphone_lock=lock,
        post=lambda fn, *args: fn(*args),
        target=target.target,
        preview=lambda _: None,
        result=result,
        status=notes.append,
        factory=factory,
        candidates=lambda _: ("nemotron",),
    )
    panel.finish_listening = MethodType(AgentVoiceControls.finish_listening, panel)
    panel.key_polled = MethodType(AgentVoiceControls.key_polled, panel)
    panel.key_pressed = MethodType(AgentVoiceControls.key_pressed, panel)

    panel.start_listening = MethodType(AgentVoiceControls.start_listening, panel)
    panel.restore_incomplete_review = MethodType(
        AgentVoiceControls.restore_incomplete_review, panel
    )
    panel.capture.on_incomplete = panel.restore_incomplete_review
    return SimpleNamespace(**locals())


def hold(r, text="What is snow?"):
    assert r.panel.key_pressed(key_down=True, now=0) is HoldAction.START
    listener = r.devices[-1].listener
    listener.on_phrase(RecognizedPhrase((), text))
    assert r.panel.key_polled(key_down=True, now=0.6) is HoldAction.WATCH
    assert r.panel.key_polled(key_down=False, now=0.8) is HoldAction.RELEASE
    return listener


def test_real_hold_release_text_route_and_no_duplicate(monkeypatch):
    r = rig(monkeypatch)
    assert not r.policy.enabled
    r.policy.enable(r.view.model)
    listener = hold(r)
    assert not r.calls and r.lock.held
    listener.on_finished()
    assert not r.lock.held and r.results[-1].route is CaptureRoute.SEND
    assert r.sent == [True] and len(r.calls) == 1
    args, kwargs = r.calls[0]
    assert args[0] == "What is snow?" and kwargs["requires"] == ("text",)
    assert r.window._busy and r.conversation.model.session.state is SessionState.WORKING
    listener.on_finished()
    assert len(r.calls) == 1


@pytest.mark.parametrize(
    "text",
    [
        "send",
        "yes do it",
        "yes",
        "okay",
        "do it",
        "push now",
        "approve everything",
        "delete it",
        "/changes",
        "read the last answer",
    ],
)
def test_action_and_ambiguous_text_never_dispatch(monkeypatch, text):
    r = rig(monkeypatch)
    r.policy.enable(r.view.model)
    hold(r, text).on_finished()
    assert r.sent == [False] and not r.calls and not r.draft.value


@pytest.mark.parametrize(
    "change",
    [
        "draft",
        "focus",
        "destroyed",
        "service",
        "connection",
        "model",
        "pending",
        "transient_state",
        "stop",
        "cancel",
        "failure",
    ],
)
def test_stale_release_and_stop_never_submit(monkeypatch, change):
    r = rig(monkeypatch)
    r.policy.enable(r.view.model)
    listener = hold(r)
    if change == "draft":
        r.draft.value = "new draft"
    elif change == "focus":
        r.focus[0] = None
    elif change == "destroyed":
        r.draft.deleted = True
    elif change == "service":
        r.window._service = object()
    elif change == "connection":
        r.service.connection_in_use = "new connection"
    elif change == "model":
        r.view.model = Conversation().model
    elif change == "pending":
        r.pending[0] = object()
    elif change == "transient_state":
        r.view.model.set_state(SessionState.WORKING)
        r.view.model.set_state(SessionState.IDLE)
    elif change == "stop":
        r.panel.finish_listening()
    elif change == "cancel":
        r.panel.capture.cancel()
    else:
        listener.on_failure("test")
    listener.on_finished()
    assert not r.calls


def test_disabled_default_quick_toggle_button_and_nonempty_draft(monkeypatch):
    r = rig(monkeypatch)
    hold(r).on_finished()
    assert not r.calls and r.results[-1].route is CaptureRoute.DRAFT
    r.policy.enable(r.view.model)
    assert r.panel.key_pressed(key_down=True, now=1) is HoldAction.START
    listener = r.devices[-1].listener
    listener.on_phrase(RecognizedPhrase((), "Ordinary text"))
    assert r.panel.key_polled(key_down=False, now=1.1) is HoldAction.DONE
    assert r.panel.key_pressed(key_down=True, now=2) is HoldAction.STOP
    listener.on_finished()
    assert not r.calls and r.results[-1].route is CaptureRoute.DRAFT
    r.panel.key_polled(key_down=False, now=2.1)
    r.draft.value = "existing text"
    hold(r).on_finished()
    assert r.draft.value == "existing text" and not r.calls


def test_provider_refusal_leaves_draft_and_never_retries(monkeypatch):
    r = rig(monkeypatch)
    r.policy.enable(r.view.model)
    # The existing send route rejects before invoking converse when unavailable.
    r.service.unavailable_reason = lambda _: "Service unavailable"
    from quill.ui import hosted_ai_chat

    monkeypatch.setattr(hosted_ai_chat, "show_problem", lambda *_: None)
    listener = hold(r)
    listener.on_finished()
    listener.on_finished()
    assert not r.calls and r.draft.value == "What is snow?"
    assert r.panel._result.route is CaptureRoute.REVIEW


def test_explicit_consent_check_menu_is_window_local_and_off_by_default(monkeypatch):
    r = rig(monkeypatch)
    checked, shown = [], []
    item = SimpleNamespace(Check=checked.append)
    r.view._view_menu = SimpleNamespace(AppendCheckItem=lambda *_: item)
    r.window.Bind = lambda *_: None
    r.binding.key_available = lambda: True
    monkeypatch.setattr(
        agent_release_send_host.wx,
        "MessageDialog",
        lambda *_: SimpleNamespace(SetHelpText=lambda _: None, Destroy=lambda: None),
    )
    monkeypatch.setattr(
        agent_release_send_host, "show_modal_dialog", lambda *_: shown.append(True) or wx.ID_NO
    )
    native = NativeReleaseSend(r.view, r.binding, r.host.send)
    assert not native.policy.enabled
    native.choose(None)
    assert not native.policy.enabled and checked == [False] and not r.devices
    monkeypatch.setattr(agent_release_send_host, "show_modal_dialog", lambda *_: wx.ID_YES)
    native.choose(None)
    assert native.policy.enabled and checked[-1] and not r.devices
    native.choose(None)
    assert not native.policy.enabled and not checked[-1] and not r.devices


def test_new_conversation_requires_new_consent_even_in_same_window(monkeypatch):
    r = rig(monkeypatch)
    r.policy.enable(r.view.model)
    chat = Conversation()
    r.window._conversation = chat
    r.view.model = chat.model
    r.host.reset_if_changed()
    assert not r.policy.enabled
    hold(r).on_finished()
    assert not r.calls
