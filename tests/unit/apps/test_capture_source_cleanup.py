"""Capture's source lifetime using synthetic processes, audio and transport."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.apps.capture_broadcast import CaptureBroadcastMixin
from quill.core.demo_recording import SoundSource
from quill.core.streaming import StreamSettings, StreamSource
from quill.platform.windows import capture_health, demo_audio
from quill.platform.windows.live_stream import LiveStream, StreamConnection


def test_capture_uses_a_private_handle_width_binding(monkeypatch):
    api = Mock()
    load = Mock(return_value=api)
    monkeypatch.setattr(ctypes, "WinDLL", load, raising=False)
    assert capture_health._kernel32.__wrapped__() is api
    load.assert_called_once_with("kernel32", use_last_error=True)
    assert api.OpenProcess.restype is wintypes.HANDLE
    assert api.OpenProcess.argtypes == [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    assert api.GetExitCodeProcess.argtypes == [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    assert api.CloseHandle.argtypes == [wintypes.HANDLE]


@pytest.mark.parametrize("code,expected", [(5, 31), (87, 73)])
def test_source_keeps_its_process_if_status_is_inaccessible(monkeypatch, code, expected):
    api = Mock()
    api.OpenProcess.return_value = None
    api.GetLastError.side_effect = AssertionError("stale process status")
    monkeypatch.setattr(capture_health, "_kernel32", lambda: api)
    monkeypatch.setattr(ctypes, "get_last_error", lambda: code, raising=False)
    lookup = Mock(return_value=73)
    monkeypatch.setattr(demo_audio, "find_process", lookup)
    assert demo_audio.live_pid("music.exe", 31) == expected
    assert lookup.call_count == int(expected == 73)
    api.CloseHandle.assert_not_called()


@pytest.mark.parametrize("bad_close", [False, True])
def test_cannot_go_live_releases_all_sources_and_finishes_archive(
    monkeypatch, quill_data_dir, bad_close
):
    pytest.importorskip("numpy")
    app = CaptureBroadcastMixin()
    app._announce = Mock()
    app._save_stream_passwords = lambda *_: ""
    app._broadcast_lifetime = lambda: None
    app._broadcast_changed = Mock()
    app._broadcast_settled = Mock()

    def submit(name, work, on_failure, **kwargs):
        try:
            work()
        except Exception as exc:
            on_failure(name, exc)
        else:
            pytest.fail("stream should have been refused")

    app._task_manager = SimpleNamespace(submit=submit)
    archive = Mock()
    captures = [Mock(channels=2), Mock(channels=2)]
    for capture in captures:
        capture.open.return_value = ""
    if bad_close:
        captures[0].close.side_effect = OSError("device lost")
    launch = Mock(return_value=archive)
    monkeypatch.setattr(LiveStream, "_popen", launch)
    monkeypatch.setattr(demo_audio, "make_source", Mock(side_effect=captures))
    monkeypatch.setattr(StreamConnection, "open", Mock(side_effect=OSError("source unavailable")))
    sources = {key: SoundSource("app", key, key, enabled=True) for key in ("one", "two")}
    settings = StreamSettings(
        host="example.invalid",
        archive=True,
        archive_folder=str(quill_data_dir),
        sources=tuple(StreamSource(key, key, on=True) for key in sources),
    )
    app._start_stream(settings, "", sources, "test-encoder")
    assert not app._live_starting
    launch.assert_called_once()
    for capture in captures:
        capture.close.assert_called_once()
    archive.stdin.close.assert_called_once()
    archive.wait.assert_called_once()
    assert "source unavailable" in app._announce.call_args.args[0]


def test_process_handle_is_passed_intact_and_closed_once(monkeypatch):
    handle = (1 << 34) + 9
    api = Mock()
    api.OpenProcess.return_value = handle

    def active(received, code):
        assert received == handle
        code._obj.value = 259
        return 1

    api.GetExitCodeProcess.side_effect = active
    monkeypatch.setattr(capture_health, "_kernel32", lambda: api)
    assert capture_health.alive(17)
    api.CloseHandle.assert_called_once_with(handle)


def test_windows_recognizes_the_running_capture_test_process():
    import os

    if os.name != "nt":
        pytest.skip("Native Windows process handle")
    assert capture_health._kernel32() is not None
    assert capture_health.alive(os.getpid())


def test_partial_source_open_releases_the_new_device_and_the_earlier_one(monkeypatch):
    pytest.importorskip("numpy")
    first, second = Mock(channels=2), Mock(channels=2)
    first.open.return_value = ""
    second.open.side_effect = OSError("device lost")
    monkeypatch.setattr(demo_audio, "make_source", Mock(side_effect=[first, second]))
    stream = LiveStream(
        StreamSettings(host="example.invalid"),
        "",
        ffmpeg="test-encoder",
        sources=[SoundSource("app", key, key, enabled=True) for key in ("one", "two")],
        on_event=Mock(),
    )
    monkeypatch.setattr(
        stream, "_open_connections", Mock(side_effect=AssertionError("no connection"))
    )
    with pytest.raises(OSError, match="device lost"):
        stream.start()
    stream.stop()
    first.close.assert_called_once()
    second.close.assert_called_once()
