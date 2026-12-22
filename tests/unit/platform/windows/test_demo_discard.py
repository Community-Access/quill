"""Demonstration discard uses only fake capture devices and temporary files."""

from __future__ import annotations

import shutil
from types import SimpleNamespace

import pytest

from quill.core.demo_recording import DemoPlan, DemoRecordingError, SoundSource
from quill.core.demo_recording_ffmpeg import Capabilities
from quill.core.demo_recording_session import SESSION_FILE
from quill.platform.windows import screen_recorder


class Process:
    def __init__(self, calls, name, *, stuck=False):
        self.calls = calls
        self.name = name
        self.stuck = stuck
        self.running = True

    def kill(self):
        self.calls.append(f"{self.name} kill")
        if self.stuck:
            raise OSError("fake process did not terminate")

    def stop(self, *, timeout):
        self.calls.append(f"{self.name} wait")
        assert timeout == 2
        if not self.stuck:
            self.running = False


class Source:
    def __init__(self, calls, label):
        self.calls = calls
        self.label = label
        self.fail_end = False
        self.fail_close = False

    def end_segment(self, _stop_at):
        self.calls.append(f"{self.label} end")
        if self.fail_end:
            raise OSError("fake audio writer could not finish")

    def close(self):
        self.calls.append(f"{self.label} close")
        if self.fail_close:
            raise OSError("fake audio device could not close")


@pytest.fixture
def demo(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(screen_recorder, "_hide", lambda _folder: None)
    monkeypatch.setattr(
        screen_recorder, "make_source", lambda source, *_a, **_k: Source(calls, source.label)
    )
    recorder = screen_recorder.DemoRecorder(
        DemoPlan(
            target_kind="display",
            target_label="Synthetic display",
            bounds=(0, 0, 10, 10),
            screen=False,
            folder=str(tmp_path),
            sources=(
                SoundSource("microphone", "Mic", "mic", enabled=True),
                SoundSource("application", "Tone", "tone", enabled=True),
            ),
        ),
        ffmpeg="unused",
        caps=Capabilities(),
        on_event=lambda *_args: None,
    )
    recorder.state = "recording"
    recorder._screen = Process(calls, "screen")
    recorder._camera = Process(calls, "camera")
    recorder._faces = SimpleNamespace(stop=lambda: calls.append("faces stop"))
    recorder._save()
    (recorder.work / "fake.wav").write_bytes(b"synthetic media")
    return recorder, calls


def test_discard_releases_every_source_after_independent_failures(demo):
    recorder, calls = demo
    recorder._screen.stuck = True
    recorder.sources[0].fail_end = True
    recorder.sources[0].fail_close = True
    before = (recorder.work / SESSION_FILE).read_bytes()

    with pytest.raises(DemoRecordingError, match="screen, Mic"):
        recorder.discard()

    assert recorder._stop_monitor.is_set()
    assert recorder.state == "discard_failed"
    assert calls == [
        "screen kill",
        "screen wait",
        "camera kill",
        "camera wait",
        "Mic end",
        "Mic close",
        "Tone end",
        "Tone close",
        "faces stop",
    ]
    assert (recorder.work / SESSION_FILE).read_bytes() == before
    assert (recorder.work / "fake.wav").read_bytes() == b"synthetic media"


def test_discard_keeps_files_if_a_process_cannot_be_confirmed_stopped(demo):
    recorder, calls = demo
    recorder._screen.stuck = True
    recorder._screen.kill = lambda: calls.append("screen kill")

    with pytest.raises(DemoRecordingError, match="screen"):
        recorder.discard()

    assert recorder._screen.running
    assert (recorder.work / "fake.wav").exists()
    assert "Tone close" in calls and calls[-1] == "faces stop"


def test_discard_reports_directory_removal_failure(demo, monkeypatch):
    recorder, calls = demo

    def refuse(path, *, ignore_errors=False):
        assert path == recorder.work
        assert calls[-1] == "faces stop"
        if ignore_errors:
            return
        raise PermissionError("fixture: locked working directory")

    monkeypatch.setattr("shutil.rmtree", refuse)
    with pytest.raises(DemoRecordingError, match="Some files may remain"):
        recorder.discard()

    assert recorder.state == "discard_failed"
    assert (recorder.work / SESSION_FILE).exists()


def test_successful_discard_does_not_let_a_late_failure_recreate_the_folder(demo):
    recorder, calls = demo
    recorder.discard()
    recorder._source_event("Late synthetic packet failure.", True, stream="Mic")

    assert recorder.state == "discarded"
    assert not recorder.work.exists()
    assert [recorder._screen, recorder._camera, recorder._faces] == [None, None, None]
    assert "Tone close" in calls and calls[-1] == "faces stop"


def test_discard_treats_an_already_absent_work_folder_as_removed(demo):
    recorder, _calls = demo
    shutil.rmtree(recorder.work)

    recorder.discard()

    assert recorder.state == "discarded"
    assert not recorder.work.exists()
