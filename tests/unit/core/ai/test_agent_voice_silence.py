"""Actual local endpoint configuration; no microphone, model or provider is loaded."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.ai import agent_local_capture as capture_module
from quill.core.ai.agent_preferences import normalize_fields
from quill.core.ai.agent_voice_turns import (
    DEFAULT_SILENCE_TENTHS,
    VoiceTurns,
    VoiceTurnState,
    normalize_silence_tenths,
    valid_silence_seconds,
)
from quill.core.ai.voice_capture import CaptureRoute, ComposerTarget
from quill.core.windows_dictation.parser import RecognizedPhrase


class Lock:
    def __init__(self) -> None:
        self.held = False
        self.takes = 0

    def take(self):
        self.takes += 1
        self.held = True
        return ""

    def release(self):
        self.held = False


class Recorder:
    def __init__(self, listener, engine, **kwargs):
        self.listener = listener
        self.engine = engine
        self.kwargs = kwargs
        self.finishes = 0

    def start(self, _mic):
        pass

    def finish(self):
        self.finishes += 1

    def discard(self):
        pass

    def stop(self):
        pass


def _rig(monkeypatch):
    lock, devices, results, notes = Lock(), [], [], []

    def recorder(listener, engine, **kwargs):
        device = Recorder(listener, engine, **kwargs)
        devices.append(device)
        return device

    monkeypatch.setattr(capture_module, "LocalDictationRecognizer", recorder)
    target = ComposerTarget(object(), 1)
    bridge = capture_module.AgentLocalCapture(
        microphone_lock=lock,
        post=lambda fn, *args: fn(*args),
        target=lambda: target,
        preview=lambda _: None,
        result=results.append,
        status=notes.append,
        candidates=lambda _: ("cloud", "whisper"),
    )
    return SimpleNamespace(bridge=bridge, lock=lock, devices=devices, results=results, notes=notes)


@pytest.mark.parametrize("tenths", [2, 12, 27, 100])
def test_explicit_configured_silence_reaches_actual_local_recognizer_factory(monkeypatch, tenths):
    state = _rig(monkeypatch)
    bridge = state.bridge
    ended = []

    def endpoint():
        ended.append(True)
        assert bridge.finish()

    assert bridge.start(
        enabled=True, voice_mode=True, silence_seconds=tenths / 10, on_silence=endpoint
    )
    device = state.devices[-1]
    assert device.engine == "whisper"  # unknown/cloud candidate was never constructed
    assert device.kwargs["pause_seconds"] == tenths / 10
    device.listener.on_phrase(RecognizedPhrase((), "Forced chunk"))
    device.listener.on_phrase(RecognizedPhrase((), "", endpoint_silence=True))
    assert not ended and state.lock.held
    device.listener.on_phrase(RecognizedPhrase((), "Actual words", endpoint_silence=True))
    assert ended == [True] and device.finishes == 1
    # A duplicate endpoint after finalization is not a second turn.
    device.listener.on_phrase(RecognizedPhrase((), "Queued flush", endpoint_silence=True))
    assert ended == [True] and not state.results
    device.listener.on_finished()
    assert not state.lock.held and state.results[0].route is CaptureRoute.DRAFT
    device.listener.on_phrase(RecognizedPhrase((), "Late", endpoint_silence=True))
    assert ended == [True]


def test_failed_or_mixed_continuous_configuration_never_takes_microphone(monkeypatch):
    state = _rig(monkeypatch)
    bridge = state.bridge

    def callback():
        pass

    for kwargs in (
        {"silence_seconds": 1.2},
        {"on_silence": callback},
        {"silence_seconds": 1.2, "on_silence": callback, "voice_mode": False},
        {"silence_seconds": 1.2, "on_silence": callback, "send_on_release": True},
        {"silence_seconds": 1.2, "on_silence": callback, "pending_read_only": True},
        {"silence_seconds": True, "on_silence": callback},
        {"silence_seconds": 0.19, "on_silence": callback},
        {"silence_seconds": 10.1, "on_silence": callback},
        {"silence_seconds": float("nan"), "on_silence": callback},
        {"silence_seconds": float("inf"), "on_silence": callback},
        {"silence_seconds": 1.2, "on_silence": "not a callback"},
    ):
        assert not bridge.start(enabled=True, **({"voice_mode": True} | kwargs))
    assert state.lock.takes == 0 and not state.devices


def test_manual_review_and_release_do_not_inherit_conversation_pause(monkeypatch):
    state = _rig(monkeypatch)
    for release in (False, True):
        assert state.bridge.start(enabled=True, voice_mode=release, send_on_release=release)
        recorder = state.devices[-1]
        assert "pause_seconds" not in recorder.kwargs
        recorder.listener.on_phrase(RecognizedPhrase((), "ordinary", endpoint_silence=True))
        assert not recorder.finishes
        assert state.bridge.finish(released=release)
        recorder.listener.on_finished()
        assert not state.lock.held
    assert [result.route for result in state.results] == [CaptureRoute.DRAFT, CaptureRoute.SEND]


@pytest.mark.parametrize("raw", [None, False, True, "27", 27.0, -1, 1, 101, float("nan")])
def test_malformed_stored_preference_uses_default_without_starting(raw):
    assert normalize_silence_tenths(raw) == DEFAULT_SILENCE_TENTHS == 12
    assert normalize_fields({"agent_voice_silence_tenths": raw})["agent_voice_silence_tenths"] == 12


@pytest.mark.parametrize("tenths", [2, 12, 27, 100])
def test_deterministic_silence_threshold_requires_speech_and_exact_duration(tenths):
    value = tenths / 10
    assert valid_silence_seconds(value)
    assert (
        normalize_fields({"agent_voice_silence_tenths": tenths})["agent_voice_silence_tenths"]
        == tenths
    )
    turns = VoiceTurns(value)
    assert turns.start_listening() is None
    turns.enable()
    generation = turns.start_listening()
    assert generation is not None
    assert not turns.silence(generation, value)
    turns.speech_heard(generation)
    assert not turns.silence(generation, value - 0.01)
    assert turns.silence(generation, value)
    assert turns.state is VoiceTurnState.REVIEW
    assert not turns.silence(generation, value)


def test_actual_local_vad_receives_configured_silence_without_loading_model(monkeypatch):
    from pathlib import Path

    from quill.core.windows_dictation import local_recognizer

    config = SimpleNamespace(silero_vad=SimpleNamespace())
    fake_sherpa = SimpleNamespace(
        VadModelConfig=lambda: config,
        VoiceActivityDetector=lambda model, **_kwargs: model,
    )
    monkeypatch.setattr(local_recognizer, "_import_sherpa", lambda: fake_sherpa)
    monkeypatch.setattr(local_recognizer, "vad_model_path", lambda: Path("synthetic.onnx"))
    assert local_recognizer._vad(2.7) is config
    assert config.silero_vad.min_silence_duration == 2.7


def test_actual_shared_editor_settings_loader_preserves_only_valid_tenths():
    from dataclasses import asdict

    from quill.core.transcription_settings import EditorDictationSettings, editor_fields

    settings = EditorDictationSettings()
    assert settings.agent_voice_silence_tenths == 12
    settings.agent_voice_silence_tenths = 43
    loaded = EditorDictationSettings(**editor_fields(asdict(settings)))
    assert loaded.agent_voice_silence_tenths == 43
    assert not loaded.agent_voice_input_enabled and not loaded.agent_voice_output_enabled
    malformed = asdict(settings) | {"agent_voice_silence_tenths": 101}
    loaded = EditorDictationSettings(**editor_fields(malformed))
    assert loaded.agent_voice_silence_tenths == 12
