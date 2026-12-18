"""SpotifyWebEngine state machine, driven with a fake WebView (no wx, no SDK)."""

from __future__ import annotations

import sys
from types import ModuleType

import pytest

from quill.ui.spotify.web_player import PlaybackSnapshot, SpotifyWebEngine, parse_snapshot


class FakeView:
    """A stand-in for wx.html2.WebView that only records queued scripts."""

    def __init__(self) -> None:
        self.scripts: list[str] = []

    def RunScriptAsync(self, script: str) -> None:  # noqa: N802 - matches wx API
        self.scripts.append(script)


def _engine(token: str = "tok-123") -> tuple[SpotifyWebEngine, FakeView, dict[str, object]]:
    view = FakeView()
    events: dict[str, object] = {}
    engine = SpotifyWebEngine(
        parent=None,
        token_provider=lambda: token,
        on_ready=lambda device_id: events.__setitem__("ready", device_id),
        on_error=lambda message: events.__setitem__("error", message),
        on_playback=lambda snap: events.__setitem__("playback", snap),
        view=view,
    )
    return engine, view, events


def test_page_ready_provides_token() -> None:
    engine, view, _ = _engine("secret")
    engine.receive_message({"type": "page_ready"})
    assert any("quillSpotifyProvideToken" in s and "secret" in s for s in view.scripts)


def test_missing_token_reports_error() -> None:
    engine, view, events = _engine(token="")
    engine.receive_message({"type": "token_request"})
    assert "error" in events
    assert not view.scripts


def test_device_ready_fires_callback_and_sets_device() -> None:
    engine, _, events = _engine()
    engine.receive_message({"type": "device_ready", "device_id": "dev-9"})
    assert events["ready"] == "dev-9"
    assert engine.device_id == "dev-9"


def test_play_uri_after_ready_queues_play_script() -> None:
    engine, view, _ = _engine()
    engine.receive_message({"type": "device_ready", "device_id": "dev-9"})
    view.scripts.clear()
    engine.play("spotify:episode:abc")
    assert view.scripts == ['window.quillSpotifyPlay("spotify:episode:abc");']


def test_play_uri_before_ready_is_deferred_until_device_ready() -> None:
    engine, view, _ = _engine()
    engine.play("spotify:track:xyz")  # no device yet
    assert view.scripts == []  # nothing queued
    engine.receive_message({"type": "device_ready", "device_id": "dev-1"})
    assert any("quillSpotifyPlay" in s and "xyz" in s for s in view.scripts)


def test_playback_message_updates_snapshot() -> None:
    engine, _, events = _engine()
    engine.receive_message({
        "type": "playback",
        "snapshot": {
            "is_playing": True,
            "position_ms": 12000,
            "duration_ms": 240000,
            "uri": "spotify:track:xyz",
            "name": "A Song",
            "artist": "An Artist",
        },
    })
    assert engine.is_playing() is True
    assert engine.position_ms() == 12000
    assert engine.length_ms() == 240000
    assert engine.snapshot.track_name == "A Song"
    assert isinstance(events["playback"], PlaybackSnapshot)


def test_transport_controls_queue_scripts() -> None:
    engine, view, _ = _engine()
    engine.pause()
    engine.set_volume(55)
    engine.seek(9000)
    joined = " ".join(view.scripts)
    assert "quillSpotifyPause" in joined
    assert "quillSpotifySetVolume(55)" in joined
    assert "quillSpotifySeek(9000)" in joined


def test_error_message_routes_to_callback() -> None:
    engine, _, events = _engine()
    engine.receive_message({"type": "error", "message": "account_error"})
    assert events["error"] == "account_error"


def test_close_is_idempotent_and_stops_scripts() -> None:
    engine, view, _ = _engine()
    engine.close()
    engine.close()  # no raise
    engine.pause()  # closed -> no new scripts
    assert view.scripts == []
    assert engine.is_playing() is False


def test_parse_snapshot_none() -> None:
    assert parse_snapshot(None) is None
    assert parse_snapshot({"is_playing": True}) == PlaybackSnapshot(is_playing=True)


def test_sparse_playback_snapshots_extrapolate_and_reset_on_pause_seek_and_track() -> None:
    now = [100.0]
    engine, _, _ = _engine()
    engine._clock = lambda: now[0]
    engine.receive_message({
        "type": "playback",
        "snapshot": {
            "is_playing": True,
            "position_ms": 12000,
            "duration_ms": 240000,
            "uri": "spotify:episode:a",
        },
    })
    now[0] = 102.5
    assert engine.position_ms() == 14500

    engine.pause()
    now[0] = 105.0
    assert engine.position_ms() == 14500

    engine.seek(30000)
    now[0] = 106.0
    assert engine.position_ms() == 30000

    engine.play("spotify:episode:b")
    now[0] = 107.0
    assert engine.position_ms() == 0


def test_request_state_is_a_bounded_bridge_request_and_close_stops_it() -> None:
    engine, view, _ = _engine()
    engine.request_state()
    assert view.scripts[-1] == "window.quillSpotifyRequestState();"
    engine.close()
    engine.request_state()
    assert len(view.scripts) == 1


def test_partial_webview_setup_failure_closes_host_and_view(monkeypatch) -> None:
    class FakeView:
        instances = []

        def __init__(self) -> None:
            self.destroyed = 0
            FakeView.instances.append(self)

        def SetPosition(self, _position) -> None:
            pass

        def AddScriptMessageHandler(self, _name) -> None:
            raise RuntimeError("handler setup failed")

        def Bind(self, *_args) -> None:
            pass

        def LoadURL(self, _url) -> None:
            pass

        def Destroy(self) -> None:
            self.destroyed += 1

    class FakePageHost:
        instances = []

        def __init__(self) -> None:
            self.closed = 0
            self.url = "http://127.0.0.1/player"
            FakePageHost.instances.append(self)

        def start(self) -> None:
            pass

        def close(self) -> None:
            self.closed += 1

    wx_mod = ModuleType("wx")
    wx_mod.Platform = "__WXMSW__"
    html2 = ModuleType("wx.html2")
    html2.WebViewBackendEdge = object()
    html2.WebViewBackendDefault = object()
    html2.EVT_WEBVIEW_SCRIPT_MESSAGE_RECEIVED = object()

    class FakeWebView:
        @staticmethod
        def IsBackendAvailable(_backend) -> bool:
            return True

        @staticmethod
        def New(*_args, **_kwargs):
            return FakeView()

    html2.WebView = FakeWebView
    wx_mod.html2 = html2
    monkeypatch.setitem(sys.modules, "wx", wx_mod)
    monkeypatch.setitem(sys.modules, "wx.html2", html2)
    monkeypatch.setattr(
        "quill.ui.spotify.web_player._PageHost",
        FakePageHost,
    )

    with pytest.raises(RuntimeError, match="handler setup failed"):
        SpotifyWebEngine(
            parent=object(),
            token_provider=lambda: "tok",
        )
    assert len(FakeView.instances) == 1
    assert FakeView.instances[0].destroyed == 1
    assert len(FakePageHost.instances) == 1
    assert FakePageHost.instances[0].closed == 1
