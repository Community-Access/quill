"""The app sound list in QUILL Capture: friendly names, and what is never offered.

missing.md items 1-3 (2026-12-11): JAWS's speech process (fsSynth32.exe) was
offered as an ordinary app, recording speech with no screen-reader warning;
another running Capture was offered too; and every app was shown by its
executable and process number.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows sound sessions")


class _Process:
    def __init__(self, pid, name, parents=(), children=()):
        self.pid, self._name, self._parents, self._children = pid, name, parents, children

    def name(self):
        return self._name

    def create_time(self):
        return 1.0

    def parents(self):
        return list(self._parents)

    def children(self, recursive=False):
        return list(self._children)


@pytest.fixture
def listed(monkeypatch):
    import psutil

    from quill.platform.windows import app_names, audio_sessions

    jaws = _Process(10, "jfw.exe")
    teams = _Process(20, "ms-teams.exe")
    processes = {
        10: jaws,
        11: _Process(11, "fsSynth32.exe", parents=[jaws]),
        12: _Process(12, "QuillCapture.exe"),
        13: _Process(13, "Code.exe"),
        14: _Process(14, "msedgewebview2.exe", parents=[_Process(15, "msedgewebview2.exe"), teams]),
        16: _Process(16, "vlc.exe"),
        17: _Process(17, "vlc.exe"),
    }
    names = {"Code.exe": "Visual Studio Code", "ms-teams.exe": "Microsoft Teams", "vlc.exe": "VLC"}
    monkeypatch.setattr(psutil, "Process", lambda pid: processes[pid])
    monkeypatch.setattr(
        audio_sessions,
        "list_sessions",
        lambda: [
            SimpleNamespace(process_id=p.pid, name=p.name(), system_sounds=False)
            for p in processes.values()
        ],
    )
    monkeypatch.setattr(
        app_names, "_own_name", lambda process: names.get(process.name(), process.name())
    )
    from quill.platform.windows.quick_capture import selectable_audio

    return selectable_audio()


def test_apps_are_named_as_people_know_them(listed):
    apps, _readers = listed
    labels = [app.label for app in apps]
    assert "Visual Studio Code" in labels
    assert "Microsoft Teams (web content)" in labels  # WebView2 named for its owner


def test_two_copies_of_one_program_are_told_apart_and_one_copy_is_not(listed):
    apps, _readers = listed
    labels = [app.label for app in apps]
    assert "VLC (process 16)" in labels and "VLC (process 17)" in labels
    assert "Visual Studio Code" in labels and not any("process 13" in x for x in labels)


def test_a_readers_voice_and_another_capture_are_never_ordinary_apps(listed):
    apps, readers = listed
    executables = {app.process_name for app in apps}
    assert "fssynth32.exe" not in executables  # JAWS's speech, only under its reader
    assert "quillcapture.exe" not in executables
    assert [reader.label for reader in readers] == ["JAWS"]


def test_a_program_without_a_description_keeps_its_own_name(monkeypatch):
    from quill.platform.windows import app_names

    monkeypatch.setattr(app_names, "version_name", lambda path: "")
    assert (
        app_names.friendly_app_name(
            SimpleNamespace(name=lambda: "tool.exe", exe=lambda: "C:/x/tool.exe")
        )
        == "tool"
    )
