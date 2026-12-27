"""Fake local device, actual capture policy and actual native text send route."""

import os
import sys
from types import MethodType, SimpleNamespace

import pytest
import wx

from quill.core.ai import agent_voice_turns
from quill.core.ai.agent_local_capture import AgentLocalCapture
from quill.core.ai.agent_release_send import ReleaseSend
from quill.core.ai.agent_voice_review_buffer import PriorVoiceReview
from quill.core.ai.conversation_model import SessionState
from quill.core.ai.hosted_chat import Conversation
from quill.core.ai.voice_capture import CaptureRoute
from quill.core.lite.settings import Settings as LiteSettings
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


def rig(monkeypatch, *, future=True):
    # Exercise the retained future path only when explicitly enabled in tests.
    if future:
        monkeypatch.setattr(agent_voice_turns, "AUTOMATIC_VOICE_RELEASED", True)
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


def test_stable_hold_release_reviews_even_with_stale_automatic_consent(monkeypatch):
    r = rig(monkeypatch, future=False)
    assert not agent_voice_turns.automatic_voice_released()
    r.policy.enable(r.view.model)
    hold(r).on_finished()
    assert r.results[-1].route is CaptureRoute.DRAFT
    assert r.panel._result.text == "What is snow?"
    assert not r.calls and not r.lock.held
    assert not r.host.submit("Automatic request")
    assert not submit_text_only(r.window)
    r.window._send(continuous=True)
    assert not r.calls and not r.draft.value
    assert not r.panel.start_listening(silence_seconds=1.2, on_silence=lambda: None)


def test_explicit_text_only_send_does_not_use_held_voice_or_local_setup(monkeypatch):
    r = rig(monkeypatch, future=False)

    def forbidden_setup(*_args):
        pytest.fail("Text-only send must not start local setup.")

    monkeypatch.setattr("quill.ui.cloud_transcription_setup.offer_setup_in_ask", forbidden_setup)
    r.draft.value = "Reviewed text."
    r.window._send(local_commands=False, continuous=True, local_setup=False)
    assert not r.calls and r.draft.value == "Reviewed text."
    r.window._send(local_commands=False, local_setup=False)
    assert len(r.calls) == 1 and r.calls[0][0][0] == "Reviewed text."


def test_stable_direct_install_and_start_refuse_without_menu_or_capture():
    from quill.ui.agent_release_send_host import install_release_send
    from quill.ui.agent_voice_conversation_host import (
        NativeVoiceConversation,
        install_voice_conversation,
    )

    panel = SimpleNamespace(release_send=None, capture=SimpleNamespace())
    binding = SimpleNamespace(panel=panel, continuous=None)
    # No menu, native composer, provider or microphone is accessible: held
    # direct routes must return before inspecting or activating any of them.
    view = SimpleNamespace()

    def send():
        pytest.fail("automatic send")

    install_voice_conversation(view, binding, send)
    install_release_send(view, binding, send)
    assert binding.continuous is None and panel.release_send is None
    assert not hasattr(binding, "release_send_host")
    direct = NativeReleaseSend(view, binding, send)
    direct.choose(None)
    assert not direct.policy.enabled and not direct.submit("Automatic request")
    assert direct.current() is None
    conversation = NativeVoiceConversation(view, binding, send=send)
    conversation.start()
    conversation.begin_confirmed(1.2)
    conversation.pause_resume()
    assert not conversation.active and not conversation.key()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="real native wx menu requires a display",
)
def test_stable_native_menu_has_no_automatic_voice_items(wx_session_app):
    from quill.ui.agent_release_send_host import install_release_send
    from quill.ui.agent_voice_conversation_host import (
        NativeVoiceConversation,
        install_voice_conversation,
    )

    window = wx.Frame(None)
    bar = wx.MenuBar()
    menu = wx.Menu()
    menu.Append(wx.ID_ANY, "Agent voice controls...")
    bar.Append(menu, "View")
    window.SetMenuBar(bar)
    view = SimpleNamespace(window=window, _view_menu=menu)
    panel = SimpleNamespace(release_send=None, capture=SimpleNamespace())
    binding = SimpleNamespace(panel=panel, continuous=None)
    try:
        install_voice_conversation(view, binding, lambda: pytest.fail("automatic send"))
        install_release_send(view, binding, lambda: pytest.fail("automatic send"))
        assert binding.continuous is None and panel.release_send is None
        assert not hasattr(binding, "release_send_host")
        assert [item.GetItemLabelText() for item in menu.GetMenuItems()] == [
            "Agent voice controls..."
        ]
        direct = NativeReleaseSend(view, binding, lambda: pytest.fail("automatic send"))
        assert direct.item is None and panel.release_send is None
        direct.choose(None)
        assert not direct.policy.enabled and not direct.submit("Automatic request")
        conversation = NativeVoiceConversation(
            view, binding, send=lambda: pytest.fail("automatic send")
        )
        conversation.start()
        conversation.begin_confirmed(1.2)
        conversation.pause_resume()
        assert not conversation.active and not conversation.key()
    finally:
        window.Destroy()


@pytest.mark.parametrize("app", ["quill", "lite"])
def test_legacy_hosted_dictation_stays_manual_even_with_saved_ai_pause(monkeypatch, app):
    from quill.ui import agent_voice_host, windows_dictation_tools

    r = rig(monkeypatch, future=False)
    if app == "lite":
        r.panel.settings = LiteSettings()
    r.panel.settings.windows_dictation_ai_send = "pause"
    bound = []
    frame = SimpleNamespace(message_box=r.draft, on_reply=None)
    frame.send_dictated = MethodType(AiChatFrame.send_dictated, r.window)
    host = SimpleNamespace(
        settings=r.panel.settings,
        app=app,
        cmd_dictation_into=lambda *_: None,
        _dictation_mute_for_reply=lambda *_: pytest.fail("automatic re-listen"),
    )
    monkeypatch.setattr(
        windows_dictation_tools, "bind_field_dictation", lambda *args: bound.append(args)
    )
    agent_voice_host._talk_to_it(frame, host)
    assert bound == [(frame, [r.draft], host)]
    assert not hasattr(r.draft, "_quill_dictation_profile")
    assert not hasattr(r.draft, "_quill_dictation_after_phrase")
    assert frame.on_reply is None
    r.draft.value = "Reviewed text"
    frame.send_dictated()
    assert not r.calls and r.draft.value == "Reviewed text"
    r.window._send(local_commands=False)
    assert len(r.calls) == 1 and r.calls[0][0][0] == "Reviewed text"
