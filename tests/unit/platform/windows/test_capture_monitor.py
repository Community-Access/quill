"""Drive rehearsal commands with synthetic input packets and headphone output only."""

from __future__ import annotations

import importlib.util
import os
import struct
import sys
import threading
from dataclasses import replace
from types import SimpleNamespace

import pytest

from quill.core.demo_recording import SoundSource
from quill.core.quick_capture import system_source
from quill.platform.windows import capture_monitor as monitor
from quill.platform.windows import demo_audio
from quill.platform.windows.capture_monitor_mix import BLOCK, EXCERPT, RATE, DryInput, HeadphoneMix

needs_numpy = pytest.mark.skipif(
    importlib.util.find_spec("numpy") is None, reason="numpy is optional on non-audio CI jobs"
)
MIC = SoundSource("microphone", "Headset", "mic", True, endpoint_id="A", strict_endpoint=True)
APP = SoundSource(
    "application",
    "Player",
    "app",
    True,
    process_id=33_444,
    process_name="player.exe",
    process_created=12.0,
    follow_restarts=False,
)
SYSTEM = system_source()


def _pcm(left, right, frames=BLOCK):
    return struct.pack("<hh", left, right) * frames


def _frame(data, i):
    return struct.unpack_from("<hh", data, i * 4)


class _Output:
    def __init__(self):
        self.blocks = []
        self.closed = self.active = False
        self.on_write = lambda: None

    def start(self):
        self.active = True

    def write(self, block):
        self.blocks.append(block)
        self.on_write()
        if len(self.blocks) > 500:
            raise AssertionError("Rehearsal did not stop.")

    def stop(self):
        self.active = False

    def close(self):
        self.closed = True


class _Input:
    stream = None
    failed_once = False
    closed = False

    def __init__(self, source):
        self.source = source
        self.channels = 1 if source.kind == "microphone" else 2

    def open(self, timeout):
        return ""

    def is_lost(self):
        return False

    def close(self):
        self.closed = True


@pytest.fixture
def bus(monkeypatch):
    done = threading.Event()
    outputs = []
    inputs = {}
    events = []

    def make(source, _on_event, *, studio_pid):
        assert studio_pid == os.getpid()
        inputs[source.source_id] = _Input(source)
        return inputs[source.source_id]

    def output(index):
        assert index == 42
        outputs.append(_Output())
        return outputs[-1]

    def event(kind, message):
        events.append((kind, message))
        if kind == "started":
            b.on_start()
        else:
            done.set()

    monkeypatch.setattr(demo_audio, "make_source", make)
    monkeypatch.setattr(monitor, "_default_output", lambda: ("headphones", 42))
    monkeypatch.setattr(monitor, "_headphones", output)
    monkeypatch.setitem(
        sys.modules, "psutil", SimpleNamespace(Process=lambda: SimpleNamespace(parents=lambda: []))
    )
    b = SimpleNamespace(
        inputs=inputs,
        outputs=outputs,
        events=events,
        player=monitor.CaptureMonitor(event),
        on_start=lambda: None,
        done=done,
    )
    yield b
    b.player.discard()


@pytest.mark.parametrize(
    "sources",
    [
        (),
        (replace(MIC, strict_endpoint=False),),
        (replace(MIC, enabled=False),),
        (replace(APP, process_id=0),),
        (replace(APP, process_id=os.getpid()),),
        (replace(APP, process_created=None),),
        (replace(APP, follow_restarts=True),),
        (APP, SYSTEM),
        (replace(SYSTEM, exclude_process_id=17),),
        (APP, APP),
        (SoundSource("device", "Headphones", "device", True),),
    ],
)
def test_refuse_unapproved_or_recursive_inputs_before_opening(bus, sources):
    with pytest.raises(ValueError):
        bus.player.start("live", sources, headphones_confirmed=True)
    assert not bus.inputs and not bus.outputs


def test_explicit_consent_and_no_sample_injection_into_live_audio(bus):
    with pytest.raises(ValueError):
        bus.player.start("capture", (SYSTEM,), headphones_confirmed=False)
    with pytest.raises(ValueError):
        bus.player.start("live", (SYSTEM,), headphones_confirmed=True, samples={"system": "test"})
    assert not bus.player.active and not bus.inputs and not bus.outputs


def test_input_has_exact_bounds_late_callbacks_and_mute_do_not_leak():
    sink = DryInput(2, 10.0)
    sink.write(_pcm(1, 2, 5), 10.0 - 3 / RATE)
    sink.muted = True
    sink.write(_pcm(3, 4, 1), 10.0 + 2 / RATE)
    sink.muted = False
    sink.write(_pcm(5, 6, 2), 15.0 - 1 / RATE)
    sink.finish()
    sink.write(_pcm(7, 8, 1), 10.0)
    assert sink.read(0, 3) == _pcm(1, 2, 2) + bytes(4)
    assert sink.read(EXCERPT - 1, 3) == _pcm(5, 6, 1)
    sink.clear()
    assert sink.read(0, 1) == b""


def test_live_queue_drops_stale_packets_and_clears_on_mute():
    sink = DryInput(2, None)
    sink.write(_pcm(2, 1, RATE), 0)
    sink.write(_pcm(1, 2), 1)
    assert sink.read(0, RATE).endswith(bytes(BLOCK * 4))
    sink.write(_pcm(3, 4), 2)
    sink.muted = True
    sink.muted = False
    assert sink.read(0, BLOCK) == bytes(BLOCK * 4)


@needs_numpy
def test_capture_five_seconds_then_replay_same_isolated_material_and_forget(bus, monkeypatch):
    clock = SimpleNamespace(now=0)
    monkeypatch.setattr(
        monitor, "time", SimpleNamespace(time=lambda: 10.0, monotonic=lambda: clock.now)
    )

    def feed():
        bus.inputs["mic"].stream.write(struct.pack("<h", 2400) * BLOCK, 10.02)
        bus.inputs["app"].stream.write(_pcm(4000, 2000), 10.04)
        clock.now = 5.1

    bus.on_start = feed
    bus.player.start("capture", (MIC, APP), headphones_confirmed=True)
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "captured"
    assert not bus.player.active and bus.player.has_excerpt and not bus.outputs
    assert all(i.closed and i.stream is None for i in bus.inputs.values())
    with pytest.raises(ValueError):
        bus.player.start(
            "replay", (MIC, replace(APP, process_created=13.0)), headphones_confirmed=True
        )
    bus.on_start = lambda: None
    for mic_pan, app_level, mic, app in [
        (-100, 0.0, (1200, 0), (2000, 1000)),
        (100, -6.0, (0, 1200), (1002, 501)),
    ]:
        bus.done.clear()
        bus.player.start(
            "replay",
            (replace(MIC, pan=mic_pan), replace(APP, level_db=app_level)),
            volume=100,
            headphones_confirmed=True,
        )
        assert bus.done.wait(2)
        assert bus.events[-1][0] == "stopped"
        out = b"".join(bus.outputs[-1].blocks)
        assert len(out) == 5 * RATE * 4
        assert _frame(out, 0) == _frame(out, 3 * BLOCK) == (0, 0)
        assert _frame(out, BLOCK) == mic
        assert _frame(out, 2 * BLOCK) == app
        assert bus.outputs[-1].closed
    assert all(i.closed and i.stream is None for i in bus.inputs.values())
    assert bus.player.discard() and not bus.player.has_excerpt
    with pytest.raises(ValueError):
        bus.player.start("replay", (MIC, APP), headphones_confirmed=True)


@needs_numpy
def test_live_mute_and_stop_without_opening_a_muted_source(bus):
    muted = replace(MIC, enabled=False)

    def start():
        bus.inputs["system"].stream.write(_pcm(2400, 1200), 1)
        assert set(bus.inputs) == {"system"}
        bus.outputs[0].on_write = write

    def write():
        if len(bus.outputs[0].blocks) == 1:
            bus.player.update((replace(SYSTEM, enabled=False), muted))
            bus.inputs["system"].stream.write(_pcm(2500, 5000), 2)
        else:
            bus.player.stop()

    bus.on_start = start
    bus.player.start("live", (SYSTEM, muted), headphones_confirmed=True, volume=100)
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "stopped"
    assert _frame(bus.outputs[0].blocks[0], BLOCK - 1) == (1200, 600)
    assert not any(bus.outputs[0].blocks[1])
    assert bus.outputs[0].closed and bus.inputs["system"].closed
    assert not bus.player.has_excerpt


def test_no_partial_excerpt_when_second_input_fails(bus, monkeypatch):
    monkeypatch.setattr(
        _Input, "open", lambda self, timeout: "private filename" if self.source == APP else ""
    )
    bus.player.start("capture", (MIC, APP), headphones_confirmed=True)
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "error" and "private" not in bus.events[-1][1]
    assert all(v.closed for v in bus.inputs.values())
    assert not bus.outputs and not bus.player.has_excerpt


@needs_numpy
def test_samples_never_open_live_sources_and_rewind_without_reopening(bus):
    def start():
        bus.outputs[0].on_write = write

    def write():
        if len(bus.outputs[0].blocks) == 3:
            bus.player.restart()

    bus.on_start = start
    bus.player.start("samples", (SYSTEM,), samples={"system": "test"}, headphones_confirmed=True)
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "stopped"
    assert not bus.inputs and len(bus.outputs) == 1
    blocks = bus.outputs[0].blocks
    assert any(blocks[0]) and blocks[0] == blocks[4]
    assert sum(len(b) for b in blocks[4:]) == 60_000 * 4
    assert bus.outputs[0].closed


@needs_numpy
def test_cancellation_is_bounded_and_blocks_overlap_until_cleanup(bus, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    monkeypatch.setattr(monitor, "_DRAIN_SECONDS", 0.01)

    def blocked():
        entered.set()
        release.wait(2)

    bus.on_start = blocked
    bus.player.start("live", (MIC,), headphones_confirmed=True)
    assert entered.wait(2)
    try:
        with pytest.raises(ValueError):
            bus.player.update((replace(MIC, endpoint_id="another"),))
        assert not bus.player.discard()
        assert bus.player.active
        with pytest.raises(RuntimeError):
            monitor.CaptureMonitor(lambda *_: None).start("live", (MIC,), headphones_confirmed=True)
    finally:
        release.set()
    assert bus.done.wait(2)
    assert bus.player.discard() and bus.outputs[0].closed and bus.inputs["mic"].closed


@needs_numpy
def test_disconnect_ends_loop_and_closes_all_devices(bus):
    def start():
        bus.outputs[-1].active = False

    bus.on_start = start
    bus.player.start("live", (MIC,), headphones_confirmed=True)
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "error"
    assert bus.outputs[0].closed and bus.inputs["mic"].closed


@needs_numpy
def test_inactivity_stops_an_unattended_loop(bus, monkeypatch):
    monkeypatch.setattr(monitor, "_IDLE_SECONDS", 0)
    bus.player.start(
        "samples", (APP,), headphones_confirmed=True, samples={"app": "test"}, loop=True
    )
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "stopped" and bus.outputs[0].closed


@needs_numpy
def test_mono_pan_smoothing_and_headroom():
    mix = HeadphoneMix()
    frames = {"app": _pcm(8000, 4000), "mic": struct.pack("<h", 30000) * BLOCK}

    def render(*sources, mono=False):
        return mix.render(sources, frames, BLOCK, volume=100, mono=mono)

    first = render(APP)
    assert _frame(first, 0) == (0, 0)
    second = render(replace(APP, pan=100))
    assert _frame(second, 0) == _frame(first, BLOCK - 1)
    assert _frame(second, BLOCK - 1) == (0, 3000)
    mono = render(APP, mono=True)
    assert _frame(mono, BLOCK - 1) == (3000, 3000)
    loud = render(replace(APP, level_db=12), replace(MIC, level_db=12))
    assert max(struct.unpack(f"<{BLOCK * 2}h", loud)) == 16384


@needs_numpy
def test_unplugging_headphones_during_capture_cannot_replay_on_speakers(bus, monkeypatch):
    clock = SimpleNamespace(now=0)
    monkeypatch.setattr(
        monitor, "time", SimpleNamespace(time=lambda: 10.0, monotonic=lambda: clock.now)
    )

    def finish():
        clock.now = 5.1

    bus.on_start = finish
    bus.player.start("capture", (SYSTEM,), headphones_confirmed=True)
    assert bus.done.wait(2) and bus.player.has_excerpt
    bus.done.clear()
    monkeypatch.setattr(monitor, "_default_output", lambda: ("speakers", 42))
    bus.player.start("replay", (SYSTEM,), headphones_confirmed=True)
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "error" and not bus.outputs


@needs_numpy
def test_stopping_sample_preparation_opens_no_devices(bus, monkeypatch):
    from quill.core import capture_rehearsal_samples

    def sample(_kind):
        bus.player.stop()
        return SimpleNamespace(frames=RATE)

    monkeypatch.setattr(capture_rehearsal_samples, "SampleLoop", sample)
    bus.player.start("samples", (APP,), headphones_confirmed=True, samples={"app": "test"})
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "stopped" and not bus.inputs and not bus.outputs


def test_input_loss_discards_partial_audio(bus):
    def lost():
        bus.inputs["mic"].failed_once = True

    bus.on_start = lost
    bus.player.start("capture", (MIC,), headphones_confirmed=True)
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "error" and not bus.player.has_excerpt
    assert bus.inputs["mic"].closed and not bus.outputs


def test_reject_parent_process_loopback_before_opening_input(bus, monkeypatch):
    parent = SimpleNamespace(pid=APP.process_id)
    monkeypatch.setitem(
        sys.modules,
        "psutil",
        SimpleNamespace(Process=lambda: SimpleNamespace(parents=lambda: [parent])),
    )
    bus.player.start("live", (APP,), headphones_confirmed=True)
    assert bus.done.wait(2)
    assert bus.events[-1][0] == "error" and not bus.inputs and not bus.outputs


@needs_numpy
def test_low_headphone_volume_caps_even_a_loud_combined_mix():
    sources = (replace(APP, level_db=12), replace(MIC, level_db=12))
    blocks = {"app": _pcm(30000, 30000), "mic": struct.pack("<h", 30000) * BLOCK}
    rendered = HeadphoneMix().render(sources, blocks, BLOCK, volume=10, mono=False)
    assert max(struct.unpack(f"<{BLOCK * 2}h", rendered)) == 1638
