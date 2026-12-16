"""Opt-in, inaudible Windows smoke test for the same mpv and Player commands."""

from __future__ import annotations

import os
import sys
import wave
from time import monotonic, sleep
from unittest.mock import Mock

import pytest

pytestmark = [
    pytest.mark.machine_global,
    pytest.mark.skipif(
        sys.platform != "win32" or os.environ.get("QUILL_NATIVE_MEDIA_TESTS") != "1",
        reason="Requires opt-in Windows audio-engine acceptance",
    ),
]


def test_player_mpv_speed_chain_and_stop_ramp(tmp_path, monkeypatch):
    import wx

    from quill.apps.player import QuillMediaPlayerFrame
    from quill.core.media.player_effects import Chain, Effect
    from quill.ui import speed_prefs
    from quill.ui.audio.mpv_engine import MpvAudioEngine, find_libmpv
    from quill.ui.media.player_transport import ListeningPanel

    dll = find_libmpv()
    if dll is None:
        pytest.skip("Optional libmpv engine is absent")
    source = tmp_path / "silent.wav"
    with wave.open(str(source), "wb") as audio:
        audio.setnchannels(2)
        audio.setsampwidth(2)
        audio.setframerate(16_000)
        audio.writeframes(bytes(4 * 16_000 * 12))

    app = wx.GetApp() or wx.App()
    frame = wx.Frame(None, title="Silent Player acceptance")
    host = QuillMediaPlayerFrame.__new__(QuillMediaPlayerFrame)
    host.frame = frame
    host._announce = Mock()
    panel = ListeningPanel.__new__(ListeningPanel)
    host._player = panel
    panel._owner = host
    panel._muted = False
    panel._volume = Mock()
    panel._volume.GetValue.return_value = 60
    panel._loaded = False
    panel._timer = Mock()
    panel._sync_play_label = Mock()
    panel._rate = Mock()
    panel._rates = (1.0, 1.5)
    monkeypatch.setattr(speed_prefs, "fastest", lambda: 5.0)
    errors = []

    def ready(_length):
        panel._loaded = True

    def until(predicate, limit=10):
        deadline = monotonic() + limit
        while not predicate() and not errors and monotonic() < deadline:
            app.ProcessPendingEvents()
            wx.YieldIfNeeded()
            sleep(0.01)
        assert not errors
        assert predicate()

    engine = None
    previous = wx.EventLoop.GetActive()
    loop = wx.GUIEventLoop()
    wx.EventLoop.SetActive(loop)
    try:
        engine = MpvAudioEngine(
            frame, on_loaded=ready, on_error=errors.append, on_finished=Mock(), dll_path=dll
        )
        panel._engine = engine
        mpv = engine._mpv
        # Fail closed before loading anything, even though the fixture is silence.
        assert mpv.set_str("ao", "null") >= 0
        assert mpv.set_str("mute", "yes") >= 0
        assert engine.load(str(source))
        until(lambda: panel._loaded)
        from quill.core.media.player_tracks import clip_index, read_options, switch

        options = read_options(mpv)
        assert len(options) == 1 and options[0].active
        switch(mpv, options[0])
        assert clip_index(mpv) == 0
        switch(mpv, None)
        assert panel.play_at(1.5) == 1.5
        assert mpv.get_double("speed") == pytest.approx(1.5)
        assert host._apply_chain(Chain((Effect("bass"),)), 0)
        assert "bass" in (mpv.get_str("af") or "")
        engine.set_volume(60)
        engine.play()
        until(lambda: engine.position_ms() > 50)
        started = monotonic()
        host._fade_to_stop()
        until(lambda: 0 < (mpv.get_double("volume") or 0) < 55, 2)
        until(lambda: host._fade is None, 4)
        assert 1.95 <= monotonic() - started < 4
        assert not engine.is_playing()
        assert mpv.get_double("volume") == pytest.approx(60)
    finally:
        host._cancel_fade()
        if engine is not None:
            engine.terminate()
        frame.Destroy()
        wx.EventLoop.SetActive(previous)
