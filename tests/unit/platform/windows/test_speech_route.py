"""The speech-route block in diagnostics (#2435): why an announcement went where it did."""

from __future__ import annotations

import types

import pytest

from quill.platform.windows import narrator_announce, prism_bridge, speech_route
from quill.platform.windows.prism_bridge import AnnouncementEngine


@pytest.fixture(autouse=True)
def _clean() -> None:
    speech_route.reset_for_tests()
    narrator_announce.reset_for_tests()


def _engine(monkeypatch: pytest.MonkeyPatch, *, reader: bool) -> AnnouncementEngine:
    monkeypatch.setattr(prism_bridge, "_screen_reader_active", lambda: reader)
    monkeypatch.setattr(prism_bridge.sys, "platform", "win32")
    monkeypatch.setattr(
        "quill.platform.windows.prism_bridge.import_module",
        lambda _name: (_ for _ in ()).throw(ImportError),
    )
    monkeypatch.setattr(prism_bridge, "_ao2_live_screen_reader", lambda: (None, None, None))
    return AnnouncementEngine("auto")


def _detect(name: str, source: str, found: bool = True):
    return lambda: types.SimpleNamespace(detected=found, name=name, source=source)


def test_diagnostics_environment_carries_a_speech_route_block(monkeypatch) -> None:
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: True)
    engine.announce("Saved")
    block = engine.diagnostics_environment()
    assert block["speech_route_last_route"] == "uia_notification"
    assert "reader detected" in str(block["speech_route_last_reason"])
    assert "speech_route_reader" in block
    assert block["speech_route_self_voice_while_reader"] == 0


def test_status_bar_route_is_named_when_uia_fails(monkeypatch) -> None:
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    engine.announce("Saved")
    assert speech_route.diagnostics_block()["speech_route_last_route"] == "status_bar_only"


def test_sapi_route_is_named_when_no_reader(monkeypatch) -> None:
    engine = _engine(monkeypatch, reader=False)
    monkeypatch.setattr(prism_bridge, "_tts_engine_failed", False)
    monkeypatch.setattr(prism_bridge, "_ensure_tts_worker", lambda: None)
    monkeypatch.setattr(prism_bridge, "_enqueue_tts", lambda *a, **k: None)
    engine.announce("Saved")
    block = speech_route.diagnostics_block()
    assert block["speech_route_last_route"] == "sapi_self_voice"
    assert "no screen reader" in str(block["speech_route_last_reason"])


def test_reader_name_and_source_come_from_detection() -> None:
    block = speech_route.diagnostics_block(_detect("NVDA", "nvda.exe"))
    assert block["speech_route_reader"] == "NVDA"
    assert block["speech_route_reader_source"] == "nvda.exe"
    none = speech_route.diagnostics_block(_detect("none", "", found=False))
    assert none["speech_route_reader"] == "none"


def test_a_failing_detector_degrades_instead_of_raising() -> None:
    def boom():
        raise RuntimeError("snapshot failed")

    assert speech_route.diagnostics_block(boom)["speech_route_reader"] == "unknown"


def test_self_voice_while_a_reader_runs_is_counted() -> None:
    speech_route.note_self_voice(False)
    assert speech_route.diagnostics_block()["speech_route_self_voice_while_reader"] == 0
    speech_route.note_self_voice(True)
    block = speech_route.diagnostics_block()
    assert block["speech_route_self_voice_while_reader"] == 1
    assert block["speech_route_self_voice_utterances"] == 2


def test_the_worker_counts_an_utterance_spoken_across_a_reader_starting(monkeypatch) -> None:
    # The #2435 race: the guard says "no reader", the reader starts, and the
    # next check (as Speak begins) says there is one. The count is the proof.
    answers = iter([False, True])
    monkeypatch.setattr(prism_bridge, "_screen_reader_active", lambda: next(answers))
    spoken: list[str] = []
    voice = types.SimpleNamespace(Speak=lambda msg, flags: spoken.append(msg))
    monkeypatch.setattr(prism_bridge, "_tts_voice", voice)
    monkeypatch.setattr(prism_bridge, "_build_tts_voice", lambda: voice)
    prism_bridge._tts_queue.put("hello")
    prism_bridge._tts_queue.put(None)
    prism_bridge._tts_worker_loop()
    assert spoken == ["hello"]
    assert speech_route.diagnostics_block()["speech_route_self_voice_while_reader"] == 1


def test_uia_result_is_recorded_as_s_ok_hresult_or_failure(monkeypatch) -> None:
    monkeypatch.setattr(narrator_announce.sys, "platform", "win32")
    monkeypatch.setattr(narrator_announce, "_own_window_provider", lambda: object())
    fake_dll = types.SimpleNamespace(UiaRaiseNotificationEvent=lambda *a: 0)
    monkeypatch.setattr(narrator_announce.ctypes, "WinDLL", lambda *a, **k: fake_dll, raising=False)
    assert narrator_announce.announce("hi") is True
    assert narrator_announce.last_result == "S_OK"
    assert speech_route.diagnostics_block()["speech_route_last_uia_result"] == "S_OK"

    fake_dll.UiaRaiseNotificationEvent = lambda *a: -2147220991
    assert narrator_announce.announce("hi") is False
    assert narrator_announce.last_result == "HRESULT 0x80040201"

    monkeypatch.setattr(narrator_announce, "_own_window_provider", lambda: None)
    assert narrator_announce.announce("hi") is False
    assert narrator_announce.last_result == "no window provider"
