"""OpenAI dictation: bounded reads, classified errors, sturdy readers (#4694).

Rows 33, 48, 51 and 52 of #4694. No network: every answer is a fake.
"""

from __future__ import annotations

import http.client
import io
import json
import sys
import threading
import types
from typing import Any

import pytest

from quill.core.windows_dictation import file_transcribe, openai_models, openai_transcribe
from quill.core.windows_dictation.openai_transcribe import (
    KeyRefusedError,
    LiveTranscription,
    ModelGoneError,
    OpenAIDictationError,
    OutOfCreditError,
    RateLimitedError,
)

_KEY = "sk-test-not-a-real-key-0123456789abcdef"


class _Response(io.BytesIO):
    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: Any) -> None:
        self.close()


class _Body(io.BytesIO):
    """An error body that records how much it was asked for."""

    def __init__(self, data: bytes) -> None:
        super().__init__(data)
        self.asked: list[int] = []

    def read(self, size: int | None = -1) -> bytes:  # type: ignore[override]
        self.asked.append(-1 if size is None else size)
        return super().read(size)


def _http_error(status: int, body: bytes, headers: dict[str, str] | None = None) -> Any:
    from email.message import Message
    from urllib.error import HTTPError

    message = Message()
    for name, value in (headers or {}).items():
        message[name] = value
    return HTTPError("https://api.openai.com/v1/x", status, "x", message, _Body(body))


# -- row 33: the model list ----------------------------------------------------- #


def test_the_model_list_is_read_with_a_ceiling(monkeypatch) -> None:
    import urllib.request

    from quill.core.ai.response_read import MAX_RESPONSE_BYTES

    class Recorded(_Response):
        asked: list[int] = []

        def read(self, size: int | None = -1) -> bytes:  # type: ignore[override]
            Recorded.asked.append(-1 if size is None else size)
            return super().read(size)

    body = json.dumps({"data": [{"id": "gpt-transcribe", "created": 1}]}).encode()
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: Recorded(body))
    models, error = openai_models.list_transcription_models(_KEY)
    assert models == ["gpt-transcribe"] and error == ""
    assert Recorded.asked == [MAX_RESPONSE_BYTES + 1]


def test_a_dropped_connection_listing_models_is_a_sentence_not_a_crash(monkeypatch) -> None:
    import urllib.request

    def dropped(*_args: Any, **_kwargs: Any) -> Any:
        raise http.client.RemoteDisconnected("gone")

    monkeypatch.setattr(urllib.request, "urlopen", dropped)
    models, error = openai_models.list_transcription_models(_KEY)
    assert models == [] and "could not be reached" in error


# -- rows 33 and 51: the phrase endpoint ---------------------------------------- #


def test_the_error_body_is_read_with_a_ceiling(monkeypatch) -> None:
    pytest.importorskip("numpy")
    import urllib.request

    error = _http_error(500, b"x" * 10)

    def fail(*_args: Any, **_kwargs: Any) -> Any:
        raise error

    monkeypatch.setattr(urllib.request, "urlopen", fail)
    with pytest.raises(OpenAIDictationError):
        openai_transcribe.transcribe_phrase(_KEY, "gpt-transcribe", [0.0] * 160)
    assert error.fp.asked and all(0 < size <= 64 * 1024 for size in error.fp.asked)


def test_a_runaway_streamed_answer_stops_at_the_ceiling(monkeypatch) -> None:
    pytest.importorskip("numpy")
    import urllib.request

    monkeypatch.setattr(openai_transcribe, "_MAX_ANSWER_BYTES", 256)
    endless = b"".join(b'data: {"type": "x.delta", "delta": "word "}\n\n' for _ in range(100))
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: _Response(endless))
    with pytest.raises(OpenAIDictationError, match="larger than QUILL reads"):
        openai_transcribe.transcribe_phrase(_KEY, "gpt-transcribe", [0.0] * 160)


def test_a_dropped_stream_is_a_dictation_error(monkeypatch) -> None:
    pytest.importorskip("numpy")
    import urllib.request

    class Dropped(_Response):
        def readline(self, *_args: Any) -> bytes:  # type: ignore[override]
            raise http.client.IncompleteRead(b"")

    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: Dropped(b""))
    with pytest.raises(OpenAIDictationError, match="could not be reached"):
        openai_transcribe.transcribe_phrase(_KEY, "gpt-transcribe", [0.0] * 160)


def test_a_non_object_plain_answer_is_empty_text(monkeypatch) -> None:
    pytest.importorskip("numpy")
    import urllib.request

    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: _Response(b"[1, 2]"))
    assert openai_transcribe.transcribe_phrase(_KEY, "gpt-transcribe", [0.0] * 160) == ""


def test_the_websocket_message_size_is_capped(monkeypatch) -> None:
    seen: dict[str, Any] = {}

    def connect(url: str, **kwargs: Any) -> str:
        seen.update(kwargs)
        return "socket"

    client = types.ModuleType("websockets.sync.client")
    client.connect = connect  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "websockets.sync.client", client)
    assert openai_transcribe.create_connection("wss://example.invalid", _KEY) == "socket"
    assert seen["max_size"] == openai_transcribe.MAX_MESSAGE_BYTES
    assert seen["max_size"] is not None


# -- row 48: classified by kind ------------------------------------------------- #


def _classified(status: int, body: dict[str, Any], **headers: str) -> OpenAIDictationError:
    return openai_transcribe._sentence(
        status,
        json.dumps(body),
        "gpt-transcribe",
        openai_transcribe.retry_after_seconds(headers),
    )


def test_billing_and_speed_are_told_apart() -> None:
    credit = _classified(429, {"error": {"code": "insufficient_quota", "message": "quota"}})
    assert isinstance(credit, OutOfCreditError) and credit.fatal
    slow = _classified(
        429, {"error": {"code": "rate_limit_exceeded", "message": "slow"}}, **{"Retry-After": "7"}
    )
    assert isinstance(slow, RateLimitedError) and not slow.fatal and slow.retry_after == 7.0
    capped = _classified(429, {"error": {}}, **{"Retry-After": "99999"})
    assert isinstance(capped, RateLimitedError) and capped.retry_after == 60.0


def test_a_message_naming_a_model_is_not_a_gone_model() -> None:
    # "model" and "not" in one message used to mean 404 on the live path.
    error = _classified(
        0,
        {
            "code": "rate_limit_exceeded",
            "message": "Rate limit reached for model gpt-live-transcribe; do not retry yet.",
        },
    )
    assert isinstance(error, RateLimitedError)
    assert isinstance(_classified(0, {"code": "model_not_found"}), ModelGoneError)
    assert isinstance(_classified(401, {}), KeyRefusedError)


def test_the_recogniser_keeps_listening_when_asked_to_slow_down(monkeypatch) -> None:
    from quill.core.windows_dictation import openai_recognizer
    from quill.core.windows_dictation.openai_recognizer import OpenAIDictationRecognizer

    problems: list[tuple[str, bool]] = []

    class Listener:
        def on_engine_problem(self, message: str, fatal: bool) -> None:
            problems.append((message, fatal))

    engine = OpenAIDictationRecognizer(
        Listener(), post=lambda f, *a: f(*a), model="gpt-transcribe", consent=True
    )
    engine._running.set()

    def slow(*_args: Any, **_kwargs: Any) -> str:
        raise RateLimitedError("OpenAI says QUILL is sending too fast.")

    monkeypatch.setattr(openai_recognizer, "transcribe_phrase", slow)
    assert engine._transcribe_healing([0.0]) == ""
    assert problems[-1][1] is False and engine._running.is_set()

    def broke(*_args: Any, **_kwargs: Any) -> str:
        raise OutOfCreditError("OpenAI says the account is out of credit.")

    monkeypatch.setattr(openai_recognizer, "transcribe_phrase", broke)
    engine._transcribe_healing([0.0])
    assert problems[-1][1] is True and not engine._running.is_set()


def test_file_pieces_back_off_and_honour_retry_after(monkeypatch) -> None:
    from quill.core.windows_dictation import cloud_files

    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files, "openai_switched_off", lambda: False)
    monkeypatch.setattr(cloud_files, "supported_model", lambda _model: True)
    waits: list[float] = []
    monkeypatch.setattr(file_transcribe, "_pause", waits.append)
    calls: list[int] = []

    def reply(*_args: Any, **_kwargs: Any) -> str:
        calls.append(1)
        if len(calls) == 1:
            raise RateLimitedError("slow down", retry_after=9.0)
        if len(calls) == 2:
            raise OpenAIDictationError("OpenAI could not be reached.")
        return "third time"

    monkeypatch.setattr(openai_transcribe, "transcribe_phrase", reply)
    recognise = file_transcribe.openai_engine(
        "gpt-transcribe", "en", (), credential=_KEY, permitted=lambda: True
    )
    assert recognise([0.0]) == "third time"
    assert waits == [9.0, 4.0]

    calls.clear()
    waits.clear()

    def broke(*_args: Any, **_kwargs: Any) -> str:
        calls.append(1)
        raise OutOfCreditError("out of credit")

    monkeypatch.setattr(openai_transcribe, "transcribe_phrase", broke)
    recognise = file_transcribe.openai_engine(
        "gpt-transcribe", "en", (), credential=_KEY, permitted=lambda: True
    )
    with pytest.raises(file_transcribe.FileTranscribeError):
        recognise([0.0])
    assert len(calls) == 1 and waits == []


# -- row 52: the live reader survives odd messages ------------------------------ #


class _RawSocket:
    """Answers each commit with the raw strings it was given."""

    def __init__(self, replies: list[str]) -> None:
        self.replies = replies
        self._pending: list[str] = []
        self._ready = threading.Event()
        self.closed = False

    def send(self, message: str) -> None:
        if json.loads(message)["type"] == "input_audio_buffer.commit":
            self._pending = list(self.replies)
            self._ready.set()

    def recv(self) -> str:
        while not self._pending:
            if self.closed:
                raise OSError("closed")
            self._ready.wait(0.01)
        return self._pending.pop(0)

    def close(self) -> None:
        self.closed = True


def test_odd_live_messages_do_not_end_the_reader() -> None:
    socket = _RawSocket([
        "[1, 2, 3]",
        '"just a string"',
        "null",
        json.dumps({
            "type": "conversation.item.input_audio_transcription.completed",
            "transcript": "Still here.",
        }),
    ])
    live = LiveTranscription(_KEY, "gpt-live-transcribe", connect=lambda _u, _k: socket)
    live.open()
    assert live.commit(timeout=2) == "Still here."
    live.close()


def test_an_event_that_breaks_handling_is_reported_not_silent() -> None:
    socket = _RawSocket([
        json.dumps({"type": "conversation.item.input_audio_transcription.delta", "delta": "x"}),
    ])

    def explode(_text: str) -> None:
        raise RuntimeError("listener bug")

    live = LiveTranscription(
        _KEY, "gpt-live-transcribe", connect=lambda _u, _k: socket, on_delta=explode
    )
    live.open()
    with pytest.raises(OpenAIDictationError, match="could not read"):
        live.commit(timeout=2)
    live.close()
