from threading import Event, Thread

import pytest

from quill.core.ai.agent_local_capture import AgentLocalCapture
from quill.core.ai.agent_local_readback import AgentLocalReadback
from quill.core.ai.voice_capture import CaptureRoute, ComposerTarget
from quill.core.announce.message import Announcement, Channel
from quill.core.announce.service import AnnouncementService
from quill.core.announce.sinks import BaseSink
from quill.core.lite.settings import Settings as LiteSettings
from quill.core.read_aloud import ReadAloudController, VoiceOption
from quill.core.settings import Settings
from quill.core.windows_dictation.parser import RecognizedPhrase


class Lock:
    held = False

    def take(self):
        self.held = True
        return ""

    def release(self):
        self.held = False


class Recognizer:
    def __init__(self, listener, fail=False):
        self.listener = listener
        self.fail = fail

    def start(self, _mic):
        if self.fail:
            raise RuntimeError("Unavailable")

    def finish(self):
        pass

    def discard(self):
        pass

    def stop(self):
        pass


def test_capture_default_off_fallback_stale_and_explicit_review():
    lock = Lock()
    results = []
    previews = []
    devices = []
    target = [ComposerTarget(object(), 1)]

    def factory(listener, engine, _post, _language):
        d = Recognizer(listener, engine == "nemotron")
        devices.append(d)
        return d

    bridge = AgentLocalCapture(
        microphone_lock=lock,
        post=lambda fn, *args: fn(*args),
        target=lambda: target[0],
        preview=previews.append,
        result=results.append,
        status=lambda _: None,
        factory=factory,
        candidates=lambda _: ("nemotron", "whisper"),
    )
    assert not bridge.start(enabled=False) and not lock.held
    assert bridge.start(enabled=True)
    devices[0].listener.on_phrase(RecognizedPhrase((), "old"))
    listener = devices[-1].listener
    listener.on_phrase(RecognizedPhrase((), "new"))
    assert previews == ["new"] and not results
    target[0] = ComposerTarget(target[0].identity, 2)
    assert bridge.finish()
    listener.on_finished()
    assert not lock.held and results[0].route is CaptureRoute.REVIEW
    listener.on_finished()
    assert len(results) == 1


class Sink(BaseSink):
    def __init__(self, channel):
        super().__init__()
        self.channel = channel
        self.messages = []

    def deliver(self, announcement: Announcement):
        self.messages.append(announcement.text)


class Playback(ReadAloudController):
    def __init__(self):
        self.calls = []
        self._thread = None

    def start(self, *args, **kwargs):
        self.calls.append((args, kwargs))

    def stop(self):
        pass


@pytest.mark.parametrize("kind", [Settings, LiteSettings])
def test_local_readback_off_then_explicit_no_duplicate_or_network(kind):
    speech, braille = Sink(Channel.SPEECH), Sink(Channel.BRAILLE)
    playback = Playback()
    calls = []

    def catalog():
        calls.append(True)
        return {
            "sapi5": [VoiceOption("local", "Local")],
            "elevenlabs": [VoiceOption("cloud", "Cloud")],
        }

    bridge = AgentLocalReadback(
        announcements=AnnouncementService([speech, braille]),
        post=lambda fn, *args: fn(*args),
        status=lambda _: None,
        catalog=catalog,
        factory=lambda: playback,
    )
    live = kind()
    fallback = []
    bridge.deliver(
        "First",
        live,
        agent_engine="codex",
        fallback_announce=fallback.append,
        fallback_text="Original summary",
    )
    assert not calls and fallback == ["Original summary"] and not speech.messages
    live.agent_voice_output_enabled = True
    bridge.deliver("Second", live, agent_engine="codex", fallback_announce=fallback.append)
    assert playback.calls[0][1]["engine_name"] == "sapi5" and not speech.messages
    assert braille.messages
    bridge.stop()


def test_actual_playback_worker_drains_before_listening():
    release = Event()
    worker = Thread(target=release.wait, daemon=True)
    worker.start()
    playback = Playback()
    playback._thread = worker
    bridge = AgentLocalReadback(
        announcements=AnnouncementService(),
        post=lambda fn, *a: fn(*a),
        status=lambda _: None,
        catalog=lambda: {"sapi5": [VoiceOption("local", "Local")]},
        factory=lambda: playback,
    )
    try:
        bridge.deliver("Hello", Settings(agent_voice_output_enabled=True), agent_engine="codex")
        bridge.stop()
        assert not bridge.ready_to_listen()
    finally:
        release.set()
        worker.join(timeout=2)
    assert bridge.ready_to_listen()


def test_real_engine_mapping_uses_installed_local_whisper(monkeypatch):
    from quill.core.ai.agent_local_capture import installed_local_engines
    from quill.core.windows_dictation import engines

    checked = []

    def model_dir(engine, language):
        checked.append((engine, language))
        return object() if engine == "whisper" else None

    monkeypatch.setattr(engines, "model_dir", model_dir)
    assert installed_local_engines("en") == ("whisper",)
    assert checked == [("nemotron", "en"), ("whisper", "en")]
    assert installed_local_engines("es") == ("whisper",)


def test_pending_read_only_capture_and_cues_follow_real_mic_lifecycle():
    lock = Lock()
    results, devices, cues = [], [], []
    target = ComposerTarget(object(), 1, object())

    def factory(listener, *_):
        d = Recognizer(listener)
        devices.append(d)
        return d

    bridge = AgentLocalCapture(
        microphone_lock=lock,
        post=lambda fn, *args: fn(*args),
        target=lambda: target,
        preview=lambda _: None,
        result=results.append,
        status=lambda _: None,
        factory=factory,
        candidates=lambda _: ("nemotron",),
    )
    bridge.on_listening = cues.append
    assert not bridge.start(enabled=True)
    assert not bridge.start(enabled=True, voice_mode=True)
    assert not bridge.start(
        enabled=True, voice_mode=True, pending_read_only=True, send_on_release=True
    )
    assert not lock.held and not cues and not devices
    assert bridge.start(enabled=True, voice_mode=True, pending_read_only=True)
    assert lock.held and cues == [True]
    listener = devices[-1].listener
    listener.on_phrase(RecognizedPhrase((), "next question"))
    assert bridge.finish()
    listener.on_finished()
    assert not lock.held and cues == [True, False]
    assert results[0].route is CaptureRoute.COMMAND
    bridge.cancel()
    listener.on_finished()
    assert cues == [True, False] and len(results) == 1
