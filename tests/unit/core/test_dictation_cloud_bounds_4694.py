"""Cloud dictation: bounded reads and a reader that survives odd messages (#4694).

Rows 51 and 52 of #4694 for the shared cloud layer
(``quill.core.windows_dictation.cloud``). No network: every answer is a fake.
"""

from __future__ import annotations

import io
import json
import sys
import types
from typing import Any
from urllib.error import HTTPError

import pytest
from cloud_speech_fakes import FakeResponse, FakeSocket

from quill.core.windows_dictation.cloud import amazon, google, transport
from quill.core.windows_dictation.cloud.errors import CloudSpeechError
from quill.core.windows_dictation.cloud.ws_base import Heard, SocketAdapter, SocketSession


class _Body(io.BytesIO):
    """A body that records how much it was asked for."""

    def __init__(self, data: bytes) -> None:
        super().__init__(data)
        self.asked: list[int] = []

    def read(self, size: int | None = -1) -> bytes:  # type: ignore[override]
        self.asked.append(-1 if size is None else size)
        return super().read(size)


# -- row 51: HTTP and WebSocket reads are bounded ------------------------------- #


def test_the_websocket_message_size_is_capped(monkeypatch) -> None:
    seen: dict[str, Any] = {}

    def connect(url: str, **kwargs: Any) -> str:
        seen.update(kwargs)
        return "socket"

    client = types.ModuleType("websockets.sync.client")
    client.connect = connect  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "websockets.sync.client", client)
    assert transport.create_connection("wss://example.invalid") == "socket"
    assert seen["max_size"] == transport.MAX_MESSAGE_BYTES
    assert seen["max_size"] is not None


def test_a_json_answer_past_the_ceiling_is_refused(monkeypatch) -> None:
    monkeypatch.setattr(transport, "MAX_ANSWER_BYTES", 32)
    with pytest.raises(CloudSpeechError, match="larger than QUILL reads"):
        transport.read_json(FakeResponse({"text": "x" * 100}))
    assert transport.read_json(FakeResponse({"text": "ok"})) == {"text": "ok"}


def test_a_json_answer_is_read_with_a_ceiling() -> None:
    body = _Body(json.dumps({"text": "hello"}).encode("utf-8"))
    assert transport.read_json(body) == {"text": "hello"}
    assert body.asked == [transport.MAX_ANSWER_BYTES + 1]


def _error(status: int, body: _Body) -> HTTPError:
    return HTTPError("https://example.invalid", status, "refused", {}, body)  # type: ignore[arg-type]


def test_provider_error_bodies_are_read_with_a_ceiling() -> None:
    amazon_body = _Body(json.dumps({"__type": "x#ExpiredTokenException"}).encode())
    problem = amazon._http_problem(_error(400, amazon_body), "Key")
    assert "expired" in str(problem).lower()
    assert amazon_body.asked == [transport.MAX_ERROR_BYTES]

    google_body = _Body(b"SERVICE_DISABLED" + b" " * (transport.MAX_ERROR_BYTES * 2))
    assert google._google_problem(_error(403, google_body)) is not None
    assert google_body.asked == [transport.MAX_ERROR_BYTES]


# -- row 52: one odd message never silently ends the reader --------------------- #


class _Fussy(SocketAdapter):
    """Breaks on a message saying "boom"; otherwise each message is a final."""

    name = "Fussy"
    settle_seconds = 2.0

    def hear(self, message: str | bytes) -> Heard:
        text = message.decode() if isinstance(message, bytes) else message
        if text == "boom":
            raise KeyError("an adapter bug")
        return Heard(final=text, settled=True)


def test_a_message_the_adapter_cannot_read_is_reported_and_reading_goes_on() -> None:
    socket = FakeSocket()
    session = SocketSession(_Fussy(), lambda: socket)
    session.open()
    try:
        socket.push("boom")
        with pytest.raises(CloudSpeechError, match="could not read"):
            session.commit(timeout=2)
        # The reader is still alive: the next phrase arrives as before.
        socket.push("Still here.")
        assert session.commit(timeout=2) == "Still here."
    finally:
        session.close()
