"""Actual native chat send/reply methods, real capture/readback, fake devices only."""

from queue import Empty, Queue
from threading import Event, Thread
from types import SimpleNamespace

import pytest

from quill.core.ai import agent_voice_turns
from quill.core.ai.agent_local_capture import AgentLocalCapture
from quill.core.ai.agent_local_readback import AgentLocalReadback
from quill.core.ai.agent_voice_turns import VoiceTurnState
from quill.core.ai.hosted_chat import Conversation
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute, ComposerTarget
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent
from quill.core.announce.service import AnnouncementService
from quill.core.read_aloud import ReadAloudController, VoiceOption
from quill.core.settings import Settings
from quill.core.windows_dictation.parser import RecognizedPhrase
from quill.ui import agent_voice_conversation_host as native
from quill.ui.agent_voice_host import AgentVoiceBinding, AgentVoiceHooks
from quill.ui.hosted_ai_chat import AiChatFrame
from quill.ui.hosted_ai_chat_replies import ChatRepliesMixin


@pytest.fixture(autouse=True)
def future_automatic_voice(monkeypatch):
    # Preserve the future implementation's synthetic acceptance coverage.
    monkeypatch.setattr(agent_voice_turns, "AUTOMATIC_VOICE_RELEASED", True)


class Field:
    value = ""

    def GetValue(self):
        return self.value

    def SetValue(self, value):
        self.value = value

    def IsEnabled(self):
        return True

    def IsEditable(self):
        return True

    def SetInsertionPointEnd(self):
        pass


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

    def start(self, _mic):
        pass

    def finish(self):
        self.listener.on_finished()

    def discard(self):
        pass

    def stop(self):
        pass


class Playback(ReadAloudController):
    def __init__(self):
        self.speak = Event()
        self.idle_callback = Event()
        self.drain = Event()
        self._thread = None

    def start(self, *args, **kwargs):
        def work():
            self.speak.wait(2)
            kwargs["on_state_change"]("idle")
            self.idle_callback.set()
            self.drain.wait(2)

        self._thread = Thread(target=work, daemon=True)
        self._thread.start()

    def stop(self):
        self.speak.set()
        self.drain.set()


class Chat(ChatRepliesMixin):
    _send = AiChatFrame._send
    _reply = AiChatFrame._reply

    def IsActive(self):
        return self.active

    def _ceiling(self):
        return 10000

    def _save_exchange(self, *_):
        pass


def test_actual_chat_request_reply_and_local_playback_drain(monkeypatch):
    settings = Settings(agent_voice_input_enabled=True, agent_voice_output_enabled=True)
    lock = Lock()
    notes, devices, players, provider, saves = [], [], [], [], []
    owner = SimpleNamespace(settings=settings)
    callbacks = Queue()
    chat = Chat()
    chat.active = True
    chat._conversation = Conversation()
    chat._session = None
    chat._generation = 0
    chat._busy = False
    chat._context = None
    chat._told_set_aside = False
    chat.on_reply = None
    chat._message = Field()
    chat._status = Field()
    chat._send_button = SimpleNamespace(Enable=lambda: None, Disable=lambda: None)
    chat._announce = notes.append
    chat._service = SimpleNamespace(
        unavailable_reason=lambda _: "",
        connection_in_use="fake",
        converse=lambda *args, **kwargs: provider.append((args, kwargs)),
    )

    def factory(listener, *_):
        result = Recorder(listener)
        devices.append(result)
        return result

    def playback_factory():
        result = Playback()
        players.append(result)
        return result

    readback = AgentLocalReadback(
        announcements=AnnouncementService([]),
        post=lambda fn, *args: callbacks.put((fn, args)),
        status=notes.append,
        catalog=lambda: {"sapi5": [VoiceOption("local", "Local")]},
        factory=playback_factory,
    )
    panel = SimpleNamespace(
        settings=settings,
        readback=readback,
        IsShown=lambda: True,
        _status=notes.append,
        append_continuous=lambda text: chat._message.SetValue(text) or True,
    )
    capture = AgentLocalCapture(
        microphone_lock=lock,
        post=lambda fn, *args: fn(*args),
        target=lambda: ComposerTarget(chat._message, 1),
        preview=lambda _: None,
        result=lambda result: panel.continuous_result(result, True),
        status=notes.append,
        factory=factory,
        candidates=lambda _: ("whisper",),
    )
    panel.capture = capture
    panel.start_listening = lambda **kw: capture.start(enabled=True, voice_mode=True, **kw)
    panel.finish_listening = capture.finish
    panel.cancel_listening = lambda **_: capture.cancel()
    panel.composer_changed = lambda: None
    binding = AgentVoiceBinding.__new__(AgentVoiceBinding)
    binding.closed = False
    binding.window = chat
    binding.panel = panel
    binding.hooks = AgentVoiceHooks(
        settings,
        lambda: saves.append(settings.agent_voice_silence_tenths),
        AnnouncementService([]),
        "quill",
        owner=owner,
    )
    binding.composer = lambda: chat._message
    binding.pending = lambda: None
    binding._attach_output_privacy()
    view = SimpleNamespace(window=chat, model=chat._conversation.model)
    continuous = native.NativeVoiceConversation(
        view, binding, send=lambda: native.submit_text_only(chat)
    )
    binding.continuous = continuous
    chat._views = SimpleNamespace(
        composer_changed=binding.composer_changed,
        deliver_local_reply=lambda *args, **kwargs: binding.deliver_reply(*args, **kwargs),
    )
    view.model.subscribe(lambda _: binding.pending_changed())
    monkeypatch.setattr(native, "microphone_holder", lambda: "quill" if lock.held else None)
    monkeypatch.setattr(native, "installed_local_engines", lambda _: ("whisper",))
    monkeypatch.setattr(
        native, "installed_agent_voices", lambda _: {"sapi5": [VoiceOption("local", "Local")]}
    )

    assert not devices and not provider
    continuous._begin_selected(binding.hooks, view.model, chat._message, 27)
    assert saves == [27] and settings.agent_voice_silence_tenths == 27
    assert lock.held and len(devices) == 1 and capture.silence_seconds == 2.7
    devices[-1].listener.on_phrase(RecognizedPhrase((), "What is"))
    assert lock.held and not provider  # forced/unknown endpoint is not auto-submitted
    devices[-1].listener.on_phrase(RecognizedPhrase((), "snow?", endpoint_silence=True))
    assert not lock.held and len(provider) == 1 and chat._busy
    provider[-1][1]["on_done"]("Frozen water.", None, 0)
    assert continuous.loop.turns.state is VoiceTurnState.SPEAKING
    receipt = continuous.loop.last_receipt
    assert receipt is not None and receipt.session_id == view.model.session.id
    assert view.model.record(receipt.user_record_id).full_text == "What is snow?"
    assert view.model.record(receipt.answer_record_id).full_text == "Frozen water."
    assert len(players) == 1 and len(devices) == 1 and not lock.held
    players[-1].speak.set()
    assert players[-1].idle_callback.wait(1)
    assert len(devices) == 1 and not lock.held
    try:
        callbacks.get_nowait()
    except Empty:
        pass
    else:
        raise AssertionError("Playback completion reported before actual worker drained")
    players[-1].drain.set()
    fn, args = callbacks.get(timeout=2)
    fn(*args)
    assert len(devices) == 2 and lock.held and capture.silence_seconds == 2.7
    assert continuous.key()  # explicit Ctrl+F9 finish works with no elapsed silence
    assert not lock.held and len(provider) == 1
    continuous.stop()
    assert not lock.held and not continuous.active
    assert view.model.turns[-1].instruction == "What is snow?"


def test_native_pause_dialog_remembers_only_accepted_current_owner_choice(
    monkeypatch, wx_call_after
):
    import wx

    settings = Settings(
        agent_voice_input_enabled=True,
        agent_voice_output_enabled=True,
        agent_voice_silence_tenths=37,
    )
    owner = SimpleNamespace(settings=settings)
    model = Conversation().model
    notes, saved, starts, queued, number_dialogs = [], [], [], [], []
    composer = Field()
    window = SimpleNamespace(IsActive=lambda: True, _busy=False)
    panel = SimpleNamespace(
        settings=settings,
        capture=SimpleNamespace(active=False),
        readback=SimpleNamespace(ready_to_listen=lambda: True),
        _status=notes.append,
    )
    binding = SimpleNamespace(
        closed=False,
        output_held=lambda: False,
        hooks=AgentVoiceHooks(
            settings,
            lambda: saved.append(settings.agent_voice_silence_tenths),
            AnnouncementService([]),
            "quill",
            owner=owner,
        ),
        composer=lambda: composer,
        pending=lambda: None,
        panel=panel,
    )
    view = SimpleNamespace(window=window, model=model)
    continuous = native.NativeVoiceConversation(view, binding, send=lambda: False)
    continuous.begin_confirmed = starts.append  # isolate accepted UI route from recorder
    monkeypatch.setattr(native, "microphone_holder", lambda: None)
    monkeypatch.setattr(native, "installed_local_engines", lambda _: ("whisper",))
    monkeypatch.setattr(
        native, "installed_agent_voices", lambda _: {"sapi5": [VoiceOption("local", "Local")]}
    )
    chosen = [54]
    responses = []

    class Dialog:
        def SetHelpText(self, _text):
            pass

        def Destroy(self):
            pass

        def GetValue(self):
            return chosen[0]

    def number_dialog(*args):
        number_dialogs.append(args[-3:])
        return Dialog()

    monkeypatch.setattr(native.wx, "MessageDialog", lambda *_: Dialog())
    monkeypatch.setattr(native.wx, "NumberEntryDialog", number_dialog)
    monkeypatch.setattr(native, "show_modal_dialog", lambda *_: responses.pop(0))
    wx_call_after(lambda fn, *args: queued.append((fn, args)))

    responses[:] = [wx.ID_NO]
    continuous.start()
    assert not number_dialogs and not queued and not saved
    responses[:] = [wx.ID_YES, wx.ID_CANCEL]
    continuous.start()
    assert number_dialogs[-1] == (37, 2, 100) and not queued and not saved

    responses[:] = [wx.ID_YES, wx.ID_OK]
    continuous.start()
    owner.settings = Settings()  # owner changed while callback was queued
    fn, args = queued.pop()
    fn(*args)
    assert settings.agent_voice_silence_tenths == 37 and not saved and not starts
    owner.settings = settings

    responses[:] = [wx.ID_YES, wx.ID_OK]
    continuous.start()
    view.model = Conversation().model
    fn, args = queued.pop()
    fn(*args)
    assert not saved and not starts
    view.model = model

    responses[:] = [wx.ID_YES, wx.ID_OK]
    continuous.start()
    fn, args = queued.pop()
    fn(*args)
    assert settings.agent_voice_silence_tenths == 54 and saved == [54] and starts == [5.4]

    def fail_save():
        raise OSError("Synthetic save failure")

    binding.hooks = AgentVoiceHooks(
        settings, fail_save, AnnouncementService([]), "quill", owner=owner
    )
    chosen[0] = 68
    responses[:] = [wx.ID_YES, wx.ID_OK]
    continuous.start()
    assert number_dialogs[-1] == (54, 2, 100)
    fn, args = queued.pop()
    fn(*args)
    assert settings.agent_voice_silence_tenths == 54 and starts == [5.4]


@pytest.mark.parametrize("boundary", ["review", "playback", "paused"])
@pytest.mark.parametrize("changed", ["owner", "settings", "hooks", "model", "composer"])
def test_actual_native_loop_exact_current_consent(monkeypatch, boundary, changed):
    settings = Settings(agent_voice_input_enabled=True, agent_voice_output_enabled=True)
    owner = SimpleNamespace(settings=settings)
    chat = Conversation()
    window = SimpleNamespace(IsActive=lambda: True, _busy=False)
    source = SimpleNamespace(composer=Field())
    captures, stopped, submitted, played, notes = [], [], [], [], []
    panel = SimpleNamespace(
        settings=settings,
        capture=SimpleNamespace(active=False),
        readback=SimpleNamespace(
            ready_to_listen=lambda: True,
            stop=lambda: stopped.append(True),
            deliver=lambda _text, _settings, **kwargs: played.append(kwargs["on_complete"]) or True,
        ),
        IsShown=lambda: True,
        _status=notes.append,
        start_listening=lambda **kwargs: captures.append(kwargs) or True,
        finish_listening=lambda: True,
        cancel_listening=lambda **_: None,
        append_continuous=lambda text: submitted.append(text) or True,
    )
    hooks = AgentVoiceHooks(settings, lambda: None, AnnouncementService([]), "quill", owner=owner)
    binding = SimpleNamespace(
        closed=False,
        output_held=lambda: False,
        hooks=hooks,
        composer=lambda: source.composer,
        pending=lambda: None,
        panel=panel,
    )
    view = SimpleNamespace(window=window, model=chat.model)
    continuous = native.NativeVoiceConversation(view, binding, send=lambda: True)
    monkeypatch.setattr(native, "microphone_holder", lambda: None)
    continuous.begin_confirmed(1.2)
    assert continuous.active and len(captures) == 1
    assert continuous.loop is not None
    loop = continuous.loop
    assert loop.finish_now()
    request = CaptureResult(
        CaptureRoute.DRAFT,
        "Original request",
        VoiceIntent(VoiceCommand.DICTATE, "Original request"),
    )
    if boundary == "playback":
        assert continuous._captured(request, True)
        chat.add("user", "Original request")
        chat.add("assistant", "Original answer")
        from quill.core.ai.conversation_model import SessionState

        chat.model.set_state(SessionState.DONE)
        assert continuous.reply("Original answer") and len(played) == 1
    elif boundary == "paused":
        continuous.pause_resume()
    if changed == "owner":
        binding.hooks = AgentVoiceHooks(
            settings,
            lambda: None,
            AnnouncementService([]),
            "quill",
            owner=SimpleNamespace(settings=settings),
        )
    elif changed == "settings":
        owner.settings = Settings()
    elif changed == "hooks":
        binding.hooks = AgentVoiceHooks(
            settings, lambda: None, AnnouncementService([]), "quill", owner=owner
        )
    elif changed == "model":
        view.model = Conversation().model
    else:
        source.composer = Field()
    if boundary == "review":
        assert not continuous._captured(request, True)
    elif boundary == "playback":
        played[0](True)
    continuous.pause_resume()  # explicit key/menu resume is still refused for stale scope
    assert loop.turns.state is VoiceTurnState.PAUSED
    assert len(captures) == 1
    assert submitted == (["Original request"] if boundary == "playback" else [])
    continuous.stop()
    assert not continuous.active


def test_protected_hosted_reply_skips_raw_callback_without_voice_binding():
    from quill.core.ai.agent_presenting import Presenting

    chat = Chat()
    chat.active = True
    chat._conversation = Conversation()
    chat._session = None
    chat._generation = 0
    chat._busy = True
    chat._told_set_aside = False
    chat._message = Field()
    chat._status = Field()
    chat._send_button = SimpleNamespace(Enable=lambda: None)
    chat._views = None
    chat._presentation_policy = Presenting(True)
    said, replies = [], []
    chat._announce = said.append
    chat.on_reply = replies.append
    chat._reply("question", "private answer", None, 0)
    assert not chat._busy
    assert chat._conversation.model.records[-1].full_text == "private answer"
    assert not replies and not said
