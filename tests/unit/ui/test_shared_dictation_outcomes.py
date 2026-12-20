"""Dictation session boundaries with no device, model or connected service."""

import threading
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from quill.core.speech.dictation.controller import DictationController
from quill.core.speech.dictation.session import InsertionContext
from quill.core.speech.dictation.states import DictationState
from quill.core.windows_dictation import local_recognizer as local
from quill.core.windows_dictation.cloud.ws_base import (
    CloudSpeechError,
    SocketAdapter,
    SocketSession,
)
from quill.ui.dictation_live_services import _LiveDictationServices
from tests.unit.core.speech.dictation.test_controller import FakeServices


@pytest.mark.parametrize("phase", ["open", "start", "failure"])
def test_stop_during_reconnect_releases_just_the_candidate(monkeypatch, phase):
    post = Mock()
    recognizer = local.LocalDictationRecognizer(Mock(), "fixture", post=post)
    recognizer._running.set()
    candidate = Mock()

    def opened():
        if phase == "open":
            recognizer.stop()
        return candidate

    def started():
        if phase != "open":
            recognizer.stop()
        if phase == "failure":
            raise OSError("offline")

    candidate.start.side_effect = started
    monkeypatch.setattr(local, "_RETRY_SECONDS", 0)
    monkeypatch.setattr(recognizer, "_open_stream", opened)
    monkeypatch.setattr(threading, "Thread", lambda target, **kw: NS(start=target, join=Mock()))
    recognizer._lose_microphone()
    candidate.close.assert_called_once()
    assert recognizer._stream is None
    assert [c.args[1] for c in post.call_args_list] == ["on_microphone_lost"]


def test_failed_handshake_releases_socket_and_allows_retry(monkeypatch):
    adapter = SocketAdapter()
    monkeypatch.setattr(adapter, "opening", lambda: ["hello"])
    first, second = Mock(), Mock()
    first.send.side_effect = OSError("offline")
    session = SocketSession(adapter, Mock(side_effect=[first, second]))
    monkeypatch.setattr(threading, "Thread", Mock())
    with pytest.raises(CloudSpeechError):
        session.open()
    first.close.assert_called_once()
    assert session._socket is None
    session.open()
    assert not session._closed.is_set()
    second.send.assert_called_once_with("hello")
    session.close()
    second.close.assert_called_once()


def test_unreadable_message_before_commit_needs_no_additional_wait(monkeypatch):
    adapter = SocketAdapter()
    monkeypatch.setattr(adapter, "hear_json", Mock(side_effect=ValueError("fixture")))
    session = SocketSession(adapter, Mock())
    socket = Mock()
    session._socket = socket

    def receive():
        session._socket = None
        return "{}"

    socket.recv.side_effect = receive
    session._read()
    waited = Mock()
    monkeypatch.setattr(session._settled, "wait", waited)
    with pytest.raises(CloudSpeechError, match="could not read"):
        session.commit()
    waited.assert_not_called()


@pytest.mark.parametrize("when", ["trim", "during", "queued", "normal"])
def test_editor_cancellation_wins_until_delivery(monkeypatch, tmp_path, when):
    from quill.core.speech.dictation_profile import DictationProfile

    svc = FakeServices(wav=tmp_path / "sample.wav")
    ctrl = DictationController(svc)
    ctrl.start_hold(InsertionContext())
    ctrl.release_hold()
    session = svc.transcribed[-1]
    pending = []
    provider = Mock()
    provider.list_installed_models.return_value = ["fixture"]
    frame = Mock()
    frame._live_dictation = ctrl
    frame._dictation_provider.return_value = provider
    frame._default_model_id.return_value = "fixture"
    frame._wx.CallAfter.side_effect = lambda fn, *args, **kwargs: pending.append((fn, args, kwargs))
    progress = Mock()
    monkeypatch.setattr("quill.ui.ai_transcribe_dialog.AIProgressDialog", progress)
    monkeypatch.setattr("quill.core.speech.dictation_profile.load_profile", DictationProfile)
    monkeypatch.setattr(threading, "Thread", lambda target, **kw: NS(start=target))

    def cancel():
        progress.call_args.kwargs["on_cancel"]()

    def trim(path, _dest):
        if when == "trim":
            cancel()
        return NS(silent=False, path=path)

    def transcribe(*args):
        if when == "during":
            cancel()
        return NS(full_text="fresh text")

    engine = Mock(side_effect=transcribe)
    monkeypatch.setattr("quill.core.speech.speech_vad.trim_for_transcription", trim)
    monkeypatch.setattr("quill.core.transcription.service.transcribe_provider", engine)
    _LiveDictationServices(frame).transcribe(session)
    if when == "queued":
        cancel()
    for fn, args, kwargs in pending:
        fn(*args, **kwargs)
    progress.return_value.close.assert_called_once()
    assert ctrl.state is DictationState.IDLE
    if when == "normal":
        assert svc.inserted_text[0].strip() == "fresh text"
    else:
        assert not svc.inserted_text
        assert session.error == "Transcription cancelled."
        if when == "trim":
            engine.assert_not_called()
