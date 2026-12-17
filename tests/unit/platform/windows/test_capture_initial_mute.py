"""Capture must never write pre-muted samples, even as a new WAV becomes visible."""

from __future__ import annotations

import time
import wave
from types import SimpleNamespace

import pytest

from quill.core.capture_app_identity import waiting_app
from quill.core.demo_recording_ffmpeg import Capabilities
from quill.core.quick_capture import QuickCaptureRequest, system_source
from quill.platform.windows import demo_audio, quick_capture
from quill.platform.windows.capture_waiting import WaitingAppSource

pytest.importorskip("numpy")

PACKET = b"\x55\x11\x22\x44" * 480
#: 480 stereo 16-bit frames at the capture rate: how much time one PACKET covers.
PACKET_SECONDS = 480 / demo_audio.RATE


def _read(path):
    with wave.open(str(path), "rb") as audio:
        return audio.readframes(audio.getnframes())


def _inject_on_publication(monkeypatch):
    """Deliver a packet synchronously at the first possible moment, including resume.

    Returns the capture time of every packet delivered, so a test can send the
    next one where a device would: straight after it, not "whenever the test
    gets there". WavStream fills a real gap in capture times with silence, so a
    packet stamped with the wall clock after a slow step (a loaded CI runner
    took more than GAP_FILL_S between the two) lands after that silence.
    """
    delivered = []

    def publish(self, name, value):
        object.__setattr__(self, name, value)
        if name == "stream" and value is not None:
            delivered.append(time.monotonic())
            self._sink(PACKET, delivered[-1])

    monkeypatch.setattr(demo_audio._Source, "__setattr__", publish)
    return delivered


def test_mute_is_applied_before_publishing_the_new_segment(monkeypatch, tmp_path):
    _inject_on_publication(monkeypatch)
    source = demo_audio.make_source(system_source(), lambda *_: None, studio_pid=7)
    source.set_muted(True)
    source.begin_segment(tmp_path / "first.wav")
    source.end_segment(time.time())
    data = _read(tmp_path / "first.wav")
    assert len(data) >= len(PACKET) and not any(data)


def test_preflight_does_not_save_muted_audio_even_temporarily(monkeypatch, tmp_path):
    _inject_on_publication(monkeypatch)
    inspected = []

    def check(self, _label):
        inspected.append(_read(self.path))
        return SimpleNamespace(digital_silence=False, peak_dbfs=-12)

    monkeypatch.setattr(demo_audio.LoopbackSource, "open", lambda self: "")
    monkeypatch.setattr(demo_audio.WavStream, "level", check)
    demo_audio.probe_source(system_source(), studio_pid=7, folder=tmp_path, seconds=0, muted=True)
    assert len(inspected[0]) >= len(PACKET) and not any(inspected[0])
    assert not list(tmp_path.glob("*.wav"))


def test_session_mutes_first_packet_and_resume_until_explicit_unmute(monkeypatch, tmp_path):
    delivered = _inject_on_publication(monkeypatch)
    path = tmp_path / "player.exe"
    path.write_bytes(b"synthetic application")
    source = waiting_app(str(path))
    request = QuickCaptureRequest(
        "audio",
        tmp_path,
        application_audio=(source,),
        muted_source_ids=frozenset({source.source_id}),
    )
    monkeypatch.setattr(quick_capture, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(quick_capture, "find_ffmpeg", lambda: "unused")
    monkeypatch.setattr(quick_capture, "probe_capabilities", lambda _: Capabilities())
    opened = []

    def fake_open(self):
        opened.append(self.muted)
        return ""

    monkeypatch.setattr(WaitingAppSource, "open", fake_open)
    session = quick_capture.QuickCaptureSession(request)
    from quill.platform.windows import focus_guard, readiness, screen_recorder_check

    monkeypatch.setattr(focus_guard, "dnd_state", lambda: None)
    monkeypatch.setattr(readiness, "power", lambda: None)
    monkeypatch.setattr(readiness, "restart_pending", lambda: False)
    monkeypatch.setattr(screen_recorder_check, "free_bytes", lambda _: 10**12)
    monkeypatch.setattr(
        screen_recorder_check,
        "probe_source",
        lambda target, **opts: demo_audio.probe_source(target, seconds=0, **opts),
    )
    session.start(lambda *_: None, lambda *_: None)
    recorder = session._recorder
    try:
        assert opened == [True, True]  # the spoken check, then the actual take
        assert session.source_states()[0].state == "muted"
        session.pause()
        session.resume()
        assert session.mute_source(source.source_id, False)
        # The next packet of the same audio: contiguous with the one resume got.
        recorder.sources[0]._sink(PACKET, delivered[-1] + PACKET_SECONDS)
    finally:
        recorder.stop_capture()
    first, second = sorted(recorder.work.glob("seg-*/*.wav"))
    data = _read(first)
    assert len(data) >= len(PACKET) and not any(data)
    assert _read(second).startswith(bytes(len(PACKET)) + PACKET)
