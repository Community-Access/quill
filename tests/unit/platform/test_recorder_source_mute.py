"""Muting one app, or every app, in a recording (Capture PRD, Audio Sources)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.platform.windows.screen_recorder_transport import RecorderTransport


class _Source:
    def __init__(self, kind, source_id, label):
        self.source = SimpleNamespace(kind=kind, source_id=source_id)
        self.label = label
        self.muted = False

    def set_muted(self, muted):
        self.muted = muted

    def contributing(self):
        return not self.muted

    def is_lost(self):
        return False

    def device_name(self):
        return ""


def recorder():
    rec = RecorderTransport.__new__(RecorderTransport)
    rec.sources = [
        _Source("microphone", "microphone", "Microphone"),
        _Source("application", "app-10", "Music"),
        _Source("application", "app-20", "Browser"),
    ]
    rec.mic_muted = False
    rec.marks = []
    rec.mark = rec.marks.append
    return rec


def test_one_app_mutes_and_the_recorder_says_so():
    rec = recorder()
    assert rec.set_source_muted("app-10", True)
    assert rec.marks == ["Music muted"]
    states = {s.label: s.state for s in rec.source_states()}
    assert states == {"Microphone": "contributing", "Music": "muted", "Browser": "contributing"}
    assert not rec.set_source_muted("microphone", True)  # the microphone has its own mute


def test_mute_all_app_audio_leaves_the_microphone():
    rec = recorder()
    assert rec.set_apps_muted(True) == 2
    assert [s.muted for s in rec.sources] == [False, True, True]
    assert rec.marks == ["Every app muted"]
    rec.set_apps_muted(False)
    assert not any(s.muted for s in rec.sources)


def test_system_mute_leaves_microphone_alone_and_restores_the_same_source():
    rec = recorder()
    rec.sources = [rec.sources[0], _Source("system", "system", "All system audio")]
    assert rec.set_apps_muted(True) == 1
    assert [s.state for s in rec.source_states()] == ["contributing", "muted"]
    assert rec.set_apps_muted(False) == 1
    assert [s.state for s in rec.source_states()] == ["contributing", "contributing"]
