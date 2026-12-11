"""Studio's Broadcast live: one row per program, and no leaked microphone (#2474, #2471)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.apps.studio_streaming import StudioStreamingMixin
from quill.core.demo_recording import SoundSource
from quill.core.streaming import StreamSettings, StreamSource


class _Host(StudioStreamingMixin):
    """Studio's broadcast commands on a stand-in window: speech and the lock, recorded."""

    def __init__(self) -> None:
        self.said: list[str] = []
        self.released: list[object] = []
        self._running_readers = lambda: []
        self._announce = self.said.append
        self._release_demo_microphone = self.released.append


def _host() -> _Host:
    return _Host()


def test_two_processes_of_one_program_are_one_row(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import audio_sessions

    def session(pid: int) -> SimpleNamespace:
        return SimpleNamespace(process_id=pid, name="chrome.exe", system_sounds=False)

    monkeypatch.setattr(audio_sessions, "list_sessions", lambda: [session(9001), session(9002)])
    rows, sound = StudioStreamingMixin._stream_choices(_host(), ())
    apps = [r for r in rows if r.source_id == "app-chrome.exe"]
    assert len(apps) == 1
    assert sound["app-chrome.exe"].process_id == 9001


def test_a_missing_archive_folder_releases_the_microphone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.dictation_owner as owner
    import quill.core.reported_save as reported
    import quill.platform.windows.credential_manager as creds

    class _Lock:
        def __init__(self, *_a, **_k) -> None:
            pass

        def take(self) -> str:
            return ""

    monkeypatch.setattr(owner, "MicrophoneLock", _Lock)
    monkeypatch.setattr(reported, "save_reported", lambda *_a, **_k: None)
    monkeypatch.setattr(creds, "save_generic_credential", lambda *_a, **_k: None)
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")  # a folder cannot be made under a file
    settings = StreamSettings(
        archive=True,
        archive_folder=str(blocker / "sub"),
        sources=(StreamSource("microphone", "Microphone", on=True),),
    )
    sound = {"microphone": SoundSource("microphone", "Microphone", "microphone", enabled=True)}
    host = _host()

    StudioStreamingMixin._start_stream(host, settings, "pw", sound, "ffmpeg")

    assert len(host.released) == 1
    assert host.said and host.said[-1].startswith("Could not go live")
