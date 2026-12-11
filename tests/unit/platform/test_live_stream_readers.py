"""Listeners never hear a screen reader through system sound, and hearing the broadcast.

drop.md B2 (the reader guard), G3 (Hear the broadcast) and the saved copy's
loudness. Fixture readers and fake captures only: no process is started, no
sound card is opened and nothing leaves the machine.
"""

from __future__ import annotations

import threading
import time
from dataclasses import replace

import pytest

from quill.core.demo_recording import SoundSource
from quill.core.streaming import StreamSettings
from quill.platform.windows import live_stream_monitor
from quill.platform.windows.live_stream import LiveStream
from quill.platform.windows.live_stream_readers import ReaderGuard

np = pytest.importorskip("numpy")  # the mixer's extra
pytestmark = pytest.mark.timeout(60)

SYSTEM = SoundSource(
    "system",
    "System sound, without the screen reader",
    "system",
    enabled=True,
    exclude_process_id=100,
    exclude_name="nvda.exe",
)


class _Capture:
    def __init__(self, source: SoundSource) -> None:
        self.source = source
        self.closed = False
        self.stream = None

    def close(self) -> None:
        self.closed = True


class _Stream:
    """The parts of LiveStream the guard reads, with a real mixer."""

    def __init__(self, source: SoundSource = SYSTEM, *, reopen_ok: bool = True) -> None:
        from quill.platform.windows.live_stream_mix import StreamMixer

        self.mixer = StreamMixer({"system": 0.0, "microphone": 0.0}, [])
        self._captures = [_Capture(source)]
        self._stop = threading.Event()
        self.events: list[tuple[str, bool]] = []
        self.reopen_ok = reopen_ok
        self.reopened: list[SoundSource] = []

    def on_event(self, text: str, failure: bool) -> None:
        self.events.append((text, failure))

    def _reopen(self, capture, source):
        self.reopened.append(source)
        if not self.reopen_ok:
            return None
        fresh = _Capture(source)
        self._captures = [fresh if c is capture else c for c in self._captures]
        return fresh


def _burst() -> bytes:
    return np.full(4800 * 2, 1000, dtype=np.int16).tobytes()


def _guard(stream, readers):
    return ReaderGuard(stream, list_readers=lambda: list(readers))


def test_the_reader_left_out_running_alone_changes_nothing():
    stream = _Stream()
    _guard(stream, [("nvda.exe", 100)]).check()
    assert not stream.mixer.held and not stream.events


def test_a_second_reader_holds_system_sound_at_once_and_says_so_once():
    stream = _Stream()
    stream.mixer.push("system", _burst(), 2)
    guard = _guard(stream, [("nvda.exe", 100), ("narrator.exe", 200)])
    guard.check()
    guard.check()
    assert stream.mixer.held == {"system"}
    assert stream.mixer.sources["system"].size == 0  # queued sound thrown away
    stream.mixer.push("system", _burst(), 2)
    assert stream.mixer.sources["system"].size == 0  # and nothing new taken
    spoken = [text for text, failure in stream.events if failure]
    assert spoken == [
        "System sound is silent for listeners: Narrator is "
        "running and only NVDA can be left out of it. It comes back when Narrator closes."
    ]


def test_system_sound_comes_back_when_the_other_reader_closes():
    stream = _Stream()
    readers = [("nvda.exe", 100), ("narrator.exe", 200)]
    guard = ReaderGuard(stream, list_readers=lambda: list(readers))
    guard.check()
    readers.pop()
    guard.check()
    assert not stream.mixer.held
    assert stream.events[-1] == ("System sound is back for listeners.", False)


def test_a_restart_of_the_left_out_reader_is_left_to_mx_184():
    stream = _Stream()
    _guard(stream, [("nvda.exe", 555)]).check()  # same reader, new process
    assert not stream.mixer.held and not stream.events


def test_a_reader_started_after_going_live_is_adopted_and_left_out():
    plain = replace(SYSTEM, label="System sound", exclude_process_id=0, exclude_name="")
    stream = _Stream(plain)
    _guard(stream, [("nvda.exe", 300)]).check()
    assert stream.reopened[0].exclude_process_id == 300
    assert stream.reopened[0].exclude_name == "nvda.exe"
    assert stream._captures[0].source.label == "System sound, without the screen reader"
    assert not stream.mixer.held
    assert stream.events[-1] == ("NVDA started; system sound now leaves it out.", False)


def test_a_late_reader_that_cannot_be_left_out_keeps_system_sound_held():
    plain = replace(SYSTEM, label="System sound", exclude_process_id=0, exclude_name="")
    stream = _Stream(plain, reopen_ok=False)
    _guard(stream, [("nvda.exe", 300)]).check()
    assert stream.mixer.held == {"system"}
    assert stream.events[-1][1] is True
    assert "only one screen reader can be left out of it" in stream.events[-1][0]


def test_two_late_readers_are_never_adopted():
    plain = replace(SYSTEM, label="System sound", exclude_process_id=0, exclude_name="")
    stream = _Stream(plain)
    _guard(stream, [("nvda.exe", 300), ("jfw.exe", 400)]).check()
    assert not stream.reopened and stream.mixer.held == {"system"}


def test_other_sources_are_never_held():
    mic = SoundSource("microphone", "Microphone", "microphone", enabled=True)
    stream = _Stream(mic)
    _guard(stream, [("narrator.exe", 200)]).check()
    assert not stream.mixer.held


# -- LiveStream: the guard starts with the show; hearing it; the copy's loudness ---------


def _stream(tmp_path=None, **kw) -> LiveStream:
    archive = str(tmp_path / "show.flac") if tmp_path is not None else ""
    return LiveStream(
        StreamSettings(host="a.example", **kw),
        "pw",
        ffmpeg="ffmpeg",
        sources=[],
        on_event=lambda *a: None,
        archive_path=archive,
    )


def test_the_saved_copy_gets_the_streams_loudness(tmp_path):
    command = _stream(tmp_path, loudness="talk")._archive_command()
    at = command.index("-af")
    assert command[at + 1].startswith("loudnorm=I=-16.0")
    assert "-af" not in _stream(tmp_path)._archive_command()


class _Player:
    def __init__(self) -> None:
        self.blocks: list[bytes] = []
        self.closed = False

    def write(self, block: bytes) -> None:
        self.blocks.append(block)

    def stop(self) -> None:
        self.closed = True

    def close(self) -> None:
        self.closed = True


def test_hearing_the_broadcast_is_a_public_output_and_follows_mute(monkeypatch):
    player = _Player()
    real = live_stream_monitor.BroadcastMonitor
    monkeypatch.setattr(
        live_stream_monitor,
        "BroadcastMonitor",
        lambda device: real(device, open_stream=lambda _d: player),
    )
    stream = _stream()
    assert stream.set_monitor("Headphones") == ""
    assert stream.monitoring == "Headphones"
    monitor = stream._monitor
    assert monitor.put in stream.mixer.outputs and monitor.put not in stream.mixer.private_outputs
    for _ in range(20):
        stream.mixer.push("loop", _burst(), 2)
    stream.mixer.public_muted = True
    stream.mixer._tick()
    deadline = time.monotonic() + 5
    while not player.blocks and time.monotonic() < deadline:
        time.sleep(0.01)
    assert player.blocks and not np.frombuffer(player.blocks[0], dtype=np.int16).any()
    assert "heard on Headphones" in stream.status_line()
    assert stream.set_monitor("") == "" and stream.monitoring == ""
    assert player.closed and monitor.put not in stream.mixer.outputs


def test_a_device_that_will_not_open_is_said_and_nothing_is_added(monkeypatch):
    def refuse(_device):
        raise OSError("the output Headphones is not connected")

    real = live_stream_monitor.BroadcastMonitor
    monkeypatch.setattr(
        live_stream_monitor,
        "BroadcastMonitor",
        lambda device: real(device, open_stream=refuse),
    )
    stream = _stream()
    assert stream.set_monitor("Headphones") == "the output Headphones is not connected"
    assert stream.monitoring == "" and not stream.mixer.outputs


def test_the_monitor_plays_only_on_the_named_device(monkeypatch):
    class _SD:
        @staticmethod
        def query_hostapis():
            return [{"name": "MME"}, {"name": "Windows WASAPI"}]

        @staticmethod
        def query_devices():
            return [
                {"name": "Speakers (Realtek)", "max_output_channels": 2, "hostapi": 1},
                {"name": "Headphones (USB Audio Device Pr", "max_output_channels": 2, "hostapi": 0},
                {
                    "name": "Headphones (USB Audio Device Pro)",
                    "max_output_channels": 2,
                    "hostapi": 1,
                },
                {"name": "Microphone (USB Audio Device)", "max_output_channels": 0, "hostapi": 1},
            ]

    monkeypatch.setattr(live_stream_monitor, "_sd", lambda: _SD)
    assert live_stream_monitor.find_output("Headphones (USB Audio Device Pro)") == [
        (2, "Windows WASAPI"),
        (1, "MME"),
    ]
    assert live_stream_monitor.find_output("Headphones (Bluetooth)") == []


def test_the_first_look_at_go_live_holds_but_does_not_repeat_the_checks_warning():
    """The check has just said it; a second sentence would talk over focus speech."""
    stream = _Stream()
    guard = _guard(stream, [("nvda.exe", 100), ("narrator.exe", 200)])
    guard.check(quiet=True)
    assert stream.mixer.held == {"system"} and not stream.events
    guard.check()  # the same readers: still nothing new to say
    assert not stream.events


def test_recoveries_are_spoken_while_live_like_the_faults_they_end():
    from quill.platform.windows.live_stream_readers import RECOVERED

    for sentence in (
        "System sound is back for listeners.",
        "NVDA started; system sound now leaves it out.",
        "Microphone has sound again.",
        "Microphone reconnected and recording.",
    ):
        assert sentence.endswith(RECOVERED)


def test_a_new_reader_is_found_before_its_sound_leaves_the_mixer_queue():
    """The guard looks at least as often as a system-sound queue is deep, so a hold
    throws away everything captured since the last look ("at once" in the guides)."""
    from quill.platform.windows import live_stream_mix
    from quill.platform.windows.live_stream_readers import READER_POLL_S

    queue_seconds = live_stream_mix.PRIME / (live_stream_mix.RATE * live_stream_mix.CHANNELS)
    assert READER_POLL_S <= queue_seconds
