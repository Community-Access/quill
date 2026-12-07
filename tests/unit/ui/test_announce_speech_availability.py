"""The speech sink asks the engine whether it can speak (#2664).

``AnnouncementEngine`` only moves ``active_backend`` off ``status_only`` inside
``announce()`` (SAPI self-voice, Narrator UIA). A sink that gates ``announce()``
on that field therefore never lets either run. These drive a *real* engine, with
only the machine probes stubbed, through the real service.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from quill.core.announce import Channel
from quill.core.announce.adapters import SpeechSink
from quill.platform.windows import prism_bridge
from quill.ui.announce_shim import build_announcement
from quill.ui.announce_wiring import build_announcement_service

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows speech branches")


def _engine(monkeypatch, *, reader_active: bool):
    # The service's transcript sink calls the app-wide announce handler. A handler
    # left installed by an earlier test in the same worker speaks the message a
    # second time through its own engine, which made these tests order-dependent.
    from quill.platform.windows import sr_announce

    monkeypatch.setattr(sr_announce, "_handler", None)
    monkeypatch.setattr(prism_bridge, "_probe_prism_backend", lambda: (None, None, "missing"))
    monkeypatch.setattr(prism_bridge, "_ao2_live_screen_reader", lambda: (None, None, None))
    monkeypatch.setattr(prism_bridge, "_screen_reader_active", lambda: reader_active)
    monkeypatch.setattr(prism_bridge, "_tts_engine_failed", False)
    queued: list[str] = []
    monkeypatch.setattr(prism_bridge, "_ensure_tts_worker", lambda: None)
    monkeypatch.setattr(
        prism_bridge, "_enqueue_tts", lambda message, interrupt=False: queued.append(message)
    )
    engine = prism_bridge.AnnouncementEngine("auto")
    assert engine.state().active_backend == "status_only"
    return engine, queued


def _service(engine):
    host = SimpleNamespace(settings=SimpleNamespace(), _announcement_engine=engine)
    return build_announcement_service(host)


def test_sapi_self_voice_is_reachable_through_the_service(monkeypatch) -> None:
    engine, queued = _engine(monkeypatch, reader_active=False)
    report = _service(engine).announce(build_announcement("Saved"))
    assert queued == ["Saved"]
    assert Channel.SPEECH in report.delivered


def test_narrator_uia_speech_is_reachable_through_the_service(monkeypatch) -> None:
    engine, _queued = _engine(monkeypatch, reader_active=True)
    from quill.platform.windows import narrator_announce

    sent: list[str] = []
    monkeypatch.setattr(
        narrator_announce, "announce", lambda message, important=False: sent.append(message) or True
    )
    report = _service(engine).announce(build_announcement("Saved"))
    assert sent == ["Saved"]
    assert Channel.SPEECH in report.delivered


def test_failed_tts_engine_is_still_reported_unavailable(monkeypatch) -> None:
    engine, _queued = _engine(monkeypatch, reader_active=False)
    monkeypatch.setattr(prism_bridge, "_tts_engine_failed", True)
    assert engine.can_speak() is False
    sink = SpeechSink(lambda *_a: None, can_speak=engine.can_speak)
    assert sink.can_deliver() is False
    assert sink.probe().available is False


def test_sink_without_can_speak_keeps_the_backend_name_rule() -> None:
    sink = SpeechSink(lambda *_a: None, backend_name=lambda: "status_only")
    assert sink.can_deliver() is False
