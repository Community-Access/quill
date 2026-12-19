"""The speech-route block in diagnostics (#2435): why an announcement went where it did."""

from __future__ import annotations

import queue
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


@pytest.mark.parametrize(
    "checks, expected, overlap",
    [
        ([True], [], 0),
        ([False, True], [], 0),
        ([False, False, True], ["hello"], 1),
        ([False, False, False], ["hello"], 0),
    ],
)
def test_the_worker_counts_an_utterance_spoken_across_a_reader_starting(
    monkeypatch, checks, expected, overlap
) -> None:
    # A reader already detected before Speak must suppress delivery. A reader
    # starting during a synchronous utterance still appears in diagnostics.
    answers = iter(checks)
    monkeypatch.setattr(prism_bridge, "_tts_queue", queue.Queue())
    monkeypatch.setattr(prism_bridge, "_screen_reader_active", lambda: next(answers))
    spoken: list[str] = []
    voice = types.SimpleNamespace(Speak=lambda msg, flags: spoken.append(msg))
    monkeypatch.setattr(prism_bridge, "_tts_voice", voice)
    monkeypatch.setattr(prism_bridge, "_build_tts_voice", lambda: voice)
    prism_bridge._tts_queue.put("hello")
    prism_bridge._tts_queue.put(None)
    prism_bridge._tts_worker_loop()
    assert spoken == expected
    assert prism_bridge._tts_queue.unfinished_tasks == 0
    block = speech_route.diagnostics_block()
    assert block["speech_route_self_voice_utterances"] == len(expected)
    assert block["speech_route_self_voice_while_reader"] == overlap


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


def test_notification_failure_can_recover_without_restarting(monkeypatch):
    clock = [50.0]
    calls = []
    monkeypatch.setattr(narrator_announce, "sys", types.SimpleNamespace(platform="win32"))
    monkeypatch.setattr(narrator_announce, "monotonic", lambda: clock[0], raising=False)
    monkeypatch.setattr(narrator_announce, "_own_window_provider", lambda: object())

    def notify(*args):
        calls.append(args[3].value)
        if len(calls) == 1:
            raise OSError("temporary failure")
        return 0

    api = types.SimpleNamespace(UiaRaiseNotificationEvent=notify)
    monkeypatch.setattr(narrator_announce.ctypes, "WinDLL", lambda *a, **kw: api, raising=False)
    assert not narrator_announce.announce("first")
    assert narrator_announce.last_result == "raised OSError"
    assert not narrator_announce.available()
    assert not narrator_announce.announce("during cooldown")
    clock[0] += 30.0
    assert narrator_announce.available()
    assert narrator_announce.announce("next")
    assert calls == ["first", "next"]
    assert narrator_announce.last_result == "S_OK"


# -- #2588: a running but unreachable reader never gets a second voice ------------- #


@pytest.mark.parametrize("force_speech", [False, True])
def test_an_unreachable_reader_never_gets_a_windows_voice_over_it(
    monkeypatch, force_speech
) -> None:
    """JAWS or NVDA runs, but neither Prism, accessible_output2 nor UIA reaches it."""
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(prism_bridge, "_tts_engine_failed", False)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    spoken: list[str] = []
    monkeypatch.setattr(prism_bridge, "_ensure_tts_worker", lambda: None)
    monkeypatch.setattr(prism_bridge, "_enqueue_tts", lambda message, **_k: spoken.append(message))
    assert engine.announce("Reply ready", force_speech=force_speech) is None
    assert spoken == []
    block = speech_route.diagnostics_block()
    assert block["speech_route_last_route"] == "status_bar_only"
    assert block["speech_route_self_voice_utterances"] == 0


def test_each_route_and_reason_is_logged_once(caplog) -> None:
    caplog.set_level("INFO", logger=speech_route.__name__)
    for _ in range(3):
        speech_route.record("status_bar_only", "reader detected, UIA failed")
    speech_route.record("uia_notification", "reader detected, no bridge")
    speech_route.record("status_bar_only", "reader detected, UIA failed")
    lines = [r.getMessage() for r in caplog.records if r.name == speech_route.__name__]
    assert lines == [
        "Speech route: status_bar_only (reader detected, UIA failed).",
        "Speech route: uia_notification (reader detected, no bridge).",
    ]
    assert speech_route.diagnostics_block()["speech_route_last_route"] == "status_bar_only"


def test_the_route_line_never_carries_what_was_announced(monkeypatch, caplog) -> None:
    caplog.set_level("DEBUG")
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    engine.announce("Dear Sam, the diagnosis is confidential")
    assert "confidential" not in caplog.text
    assert "confidential" not in repr(engine.diagnostics_environment())
    assert "Speech route: status_bar_only" in caplog.text
