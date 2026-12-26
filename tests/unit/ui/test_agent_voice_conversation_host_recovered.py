"""Actual native chat send/reply methods, real capture/readback, fake devices only."""

from queue import Empty, Queue
from threading import Event, Thread
from types import SimpleNamespace

from quill.core.ai.agent_local_capture import AgentLocalCapture
from quill.core.ai.agent_local_readback import AgentLocalReadback
from quill.core.ai.agent_voice_turns import VoiceTurnState
from quill.core.ai.hosted_chat import Conversation
from quill.core.ai.voice_capture import ComposerTarget
from quill.core.announce.service import AnnouncementService
from quill.core.read_aloud import ReadAloudController, VoiceOption
from quill.core.settings import Settings
from quill.core.windows_dictation.parser import RecognizedPhrase
from quill.ui import agent_voice_conversation_host as native
from quill.ui.agent_voice_host import AgentVoiceBinding, AgentVoiceHooks
from quill.ui.hosted_ai_chat import AiChatFrame
from quill.ui.hosted_ai_chat_replies import ChatRepliesMixin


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
    notes, devices, players, provider = [], [], [], []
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
    binding.hooks = AgentVoiceHooks(settings, lambda: None, AnnouncementService([]), "quill")
    binding.composer = lambda: chat._message
    binding.pending = lambda: None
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

    assert not devices and not provider
    continuous.begin_confirmed(1.2)
    assert lock.held and len(devices) == 1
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
    assert len(devices) == 2 and lock.held
    continuous.stop()
    assert not lock.held and not continuous.active
    assert view.model.turns[-1].instruction == "What is snow?"
