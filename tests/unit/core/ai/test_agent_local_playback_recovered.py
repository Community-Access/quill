import wave
from queue import Queue
from threading import Event, Thread

from quill.core import read_aloud
from quill.core.ai import agent_local_voice_runtime as runtime
from quill.core.ai.agent_local_playback import AgentLocalPlaybackController, PrivateWavPlayback
from quill.core.ai.agent_local_readback import AgentLocalReadback
from quill.core.announce.service import AnnouncementService
from quill.core.lite.settings import Settings as LiteSettings
from quill.core.settings import Settings


class Stream:
    def __init__(self):
        self.written = Event()
        self.drain_started = Event()
        self.drain_release = Event()
        self.aborted = Event()
        self.closed = Event()

    def start(self):
        pass

    def write(self, _data):
        self.written.set()

    def stop(self):
        self.drain_started.set()
        self.drain_release.wait(2)

    def abort(self):
        self.aborted.set()
        self.drain_release.set()

    def close(self):
        self.closed.set()


def wav(_text, path, **_):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(b"\x01\x00" * 1024)


def test_private_output_drains_and_stop_never_purges_another_stream(tmp_path):
    path = tmp_path / "voice.wav"
    wav("", path)
    first, second = Stream(), Stream()
    a = PrivateWavPlayback(lambda **_: first)
    b = PrivateWavPlayback(lambda **_: second)
    stopped_a = Event()
    stopped_b = Event()
    thread_a = Thread(target=a.play, args=(path, stopped_a.is_set), daemon=True)
    thread_b = Thread(target=b.play, args=(path, stopped_b.is_set), daemon=True)
    thread_a.start()
    thread_b.start()
    assert first.drain_started.wait(1) and second.drain_started.wait(1)
    stopped_a.set()
    a.stop()
    thread_a.join(1)
    assert first.aborted.is_set() and first.closed.is_set()
    assert not second.aborted.is_set() and thread_b.is_alive()
    second.drain_release.set()
    thread_b.join(1)
    assert second.closed.is_set() and not thread_b.is_alive()


def test_actual_readback_waits_for_owned_hardware_stream_drain(monkeypatch):
    stream = Stream()
    posted = Queue()
    done = []
    monkeypatch.setattr(read_aloud, "sapi5_available", lambda: True)
    monkeypatch.setattr(read_aloud, "synthesize_to_file_with_sapi5", wav)

    adapter = AgentLocalReadback(
        announcements=AnnouncementService([]),
        post=lambda fn, *args: posted.put((fn, args)),
        status=lambda _: None,
        catalog=lambda: {"sapi5": [read_aloud.VoiceOption("voice", "Voice")]},
        factory=lambda: AgentLocalPlaybackController(player=PrivateWavPlayback(lambda **_: stream)),
    )
    assert adapter.deliver(
        "One answer.",
        Settings(agent_voice_output_enabled=True),
        agent_engine="codex",
        on_complete=done.append,
    )
    assert stream.drain_started.wait(1)
    assert posted.empty() and not adapter.ready_to_listen()
    stream.drain_release.set()
    fn, args = posted.get(timeout=2)
    fn(*args)
    assert done == [True] and stream.closed.is_set() and adapter.ready_to_listen()


def test_only_installed_local_voices_and_engine_arguments(monkeypatch):
    monkeypatch.setattr(runtime, "local_audio_stack_available", lambda: True)
    monkeypatch.setattr(read_aloud, "sapi5_available", lambda: True)
    monkeypatch.setattr(read_aloud, "macos_say_available", lambda: False)
    monkeypatch.setattr(read_aloud, "kokoro_engine_ready", lambda: False)
    monkeypatch.setattr(read_aloud, "list_voices", lambda: [read_aloud.VoiceOption("sapi", "SAPI")])
    monkeypatch.setattr(
        read_aloud,
        "list_phonon_voices",
        lambda: [
            read_aloud.VoiceOption("ready", "Ready"),
            read_aloud.VoiceOption("missing", "Missing", installed=False),
        ],
    )
    for engine in ("piper", "dectalk", "espeak"):
        monkeypatch.setattr(read_aloud, f"discover_{engine}_executable", lambda *_: None)
    for settings in (Settings(), LiteSettings()):
        voices = runtime.installed_agent_voices(settings)
        assert set(voices) == {"sapi5", "phonon"}
        assert [row.id for row in voices["phonon"]] == ["ready"]
        args = runtime.playback_arguments(runtime.LocalVoice("phonon", "ready"), settings)
        assert args["phonon_voice"] == "ready" and args["engine_name"] == "phonon"
        assert not any("api_key" in key for key in args)
