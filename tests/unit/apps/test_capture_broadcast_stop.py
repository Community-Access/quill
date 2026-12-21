"""Capture's Go Live and Stop commands with a stalled, entirely synthetic retry."""

from __future__ import annotations

import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.capture_broadcast import CaptureBroadcastMixin
from quill.core.streaming import StreamSettings
from quill.platform.windows.live_stream import LiveStream
from quill.platform.windows.live_stream_air import StreamRefused
from quill.platform.windows.live_stream_readers import ReaderGuard
from quill.ui import studio_go_live, studio_live_status


@pytest.fixture
def host(monkeypatch, quill_data_dir, delay):
    """Keep the command and stream lifecycle, without devices, credentials or windows."""
    pytest.importorskip("numpy")  # the stream mixer's optional dependency
    app = CaptureBroadcastMixin()
    app.frame = object()
    app._folder = quill_data_dir
    app._announce = Mock()
    app._enable_controls = Mock()
    app._broadcast_quiet = Mock()
    app._broadcast_ffmpeg = lambda: "fake-encoder"
    kind = "icecast" if delay == "icecast" else "shoutcast"
    app._stream_settings = lambda: StreamSettings(host="test.invalid", kind=kind)
    app._with_microphone = lambda settings: settings
    app._stream_choices = lambda sources: ([], {})
    app._stream_password = lambda settings: ""
    app._stream_passwords = lambda settings: {}
    app._save_stream_passwords = lambda *_args: ""
    app._broadcast_microphones = app._broadcast_outputs = list
    app._show_modal_dialog = lambda *_args: wx.ID_OK
    app._task_manager = SimpleNamespace(
        submit=lambda name, work, on_success, **_kw: on_success(name, work())
    )
    dialog = Mock(checked=(app._stream_settings(), ""), extra_passwords={})
    monkeypatch.setattr(studio_go_live, "GoLiveDialog", Mock(return_value=dialog))
    monkeypatch.setattr(studio_live_status, "LiveStatusFrame", Mock())
    monkeypatch.setattr(ReaderGuard, "start", lambda self: None)
    monkeypatch.setattr(LiveStream, "_first_wait", 0)
    monkeypatch.setattr(LiveStream, "_tick", 0.01)
    yield app
    if getattr(app, "_live", None) is not None:
        app.stop_broadcast()


@pytest.mark.parametrize("delay", ["login", "encoder", "icecast", "refusal"])
def test_stop_during_reconnect_disposes_late_resources(host, monkeypatch, delay, wx_call_after):
    entered, resume = threading.Event(), threading.Event()
    sockets, processes, watchers = [], [], []
    events = Mock()
    wx_call_after(events)

    def stall():
        watchers.append(threading.current_thread())
        entered.set()
        assert resume.wait(5)

    def login(self):
        if sockets and delay != "encoder":
            stall()
            if delay == "refusal":
                raise StreamRefused("Server unavailable")
        sockets.append(Mock())
        return sockets[-1]

    def launch(self, command, **kwargs):
        if processes and delay == "encoder":
            stall()
        process = Mock(stderr=None, stdout=None)
        process.poll.return_value = None if processes else 1  # first connection drops
        processes.append(process)
        return process

    monkeypatch.setattr(LiveStream, "_shoutcast_login", login)
    monkeypatch.setattr(LiveStream, "_popen", launch)
    try:
        host.broadcast_live()
        connection = host._live.connections[0]
        assert entered.wait(3)
        host.stop_broadcast()
        assert not host._broadcasting()
        host._announce.assert_called_with("Broadcast ended.")
        events.reset_mock()
    finally:
        resume.set()
        for watcher in watchers:
            watcher.join(3)
            assert not watcher.is_alive()
    # Icecast logs in on Studio's own socket now (#4715 E1-8), so its stalled retry is
    # the login's, like SHOUTcast's, and the encoder is never started a second time.
    assert len(processes) == (2 if delay == "encoder" else 1)
    for process in processes:
        process.kill.assert_called_once()
        process.wait.assert_called_once()
    for sock in sockets:
        sock.close.assert_called_once()
    assert connection._encoder is connection._socket is None
    assert not connection.connected and not connection.on_air
    events.assert_not_called()
