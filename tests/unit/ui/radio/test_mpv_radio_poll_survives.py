"""#3808: one failing host callback no longer stops Radio's mpv poll for good."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.radio import mpv_radio_engine as me


def _engine(**callbacks: object) -> SimpleNamespace:
    stopped: list[bool] = []
    engine = SimpleNamespace(
        _loaded=False,
        _finish_fired=False,
        _buffering=False,
        _mpv=SimpleNamespace(get_flag=lambda _name: False),
        _timer=SimpleNamespace(Stop=lambda: stopped.append(True)),
        _on_loaded=lambda _ms: None,
        _on_error=lambda _m: None,
        _on_finished=lambda: None,
        _on_buffering=None,
        live_extras=SimpleNamespace(on_poll=lambda **_k: None),
        _host_call=me.MpvRadioEngine._host_call,
        stopped=stopped,
    )
    for name, value in callbacks.items():
        setattr(engine, name, value)
    return engine


def test_a_raising_loaded_callback_keeps_the_poll_running(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(_ms: int) -> None:
        raise RuntimeError("announcement failed")

    engine = _engine(_on_loaded=boom)
    monkeypatch.setattr(me, "next_poll_action", lambda **_k: me.ACTION_LOADED)
    me.MpvRadioEngine._on_poll(engine, None)
    assert engine._loaded is True
    assert engine.stopped == []


def test_libmpv_failing_stops_the_poll_and_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    said: list[str] = []
    engine = _engine(_on_error=said.append)

    def broken(_name: str) -> bool:
        raise OSError("libmpv went away")

    engine._mpv = SimpleNamespace(get_flag=broken)
    me.MpvRadioEngine._on_poll(engine, None)
    assert engine.stopped == [True]
    assert said == ["Playback stopped responding."]
