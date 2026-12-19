"""Transfer bounds on the AI routes #4694 row 1 named.

A picture is refused before it is read when it is larger than a vision model
is sent, and the ChatGPT and hosted-gateway clients read no further into a
reply than their ceilings.
"""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest


class _Body:
    """A reply body that records how much each read asked for."""

    def __init__(self, data: bytes) -> None:
        self._data = io.BytesIO(data)
        self.asked: list[int] = []
        self.status = 200
        self.headers: dict[str, str] = {}

    def read(self, n: int = -1) -> bytes:
        self.asked.append(n)
        return self._data.read(n)

    def close(self) -> None:
        return None

    def __enter__(self) -> _Body:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


def test_describe_image_refuses_a_picture_over_the_cap_before_reading_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.ai import vision
    from quill.core.assistant_ai import AssistantConnectionSettings

    picture = tmp_path / "big.png"
    picture.write_bytes(b"\x89PNG" + b"\0" * 64)
    monkeypatch.setattr(vision, "_MAX_IMAGE_BYTES", 32)
    monkeypatch.setattr(
        Path, "read_bytes", lambda _self: pytest.fail("the oversized file was read")
    )
    monkeypatch.setattr(
        vision, "_post_chat", lambda *a, **k: pytest.fail("the oversized file was sent")
    )
    settings = AssistantConnectionSettings(
        provider="openai", host="https://api.openai.com", model="gpt-4o-mini"
    )
    text, error = vision.describe_image(settings, "key", picture)
    assert text is None
    assert error is not None and "20 MB" in error


def test_chatgpt_reply_is_read_with_a_ceiling(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.ai import chatgpt_http
    from quill.core.ai.chatgpt_errors import ChatGptError
    from quill.core.ai.response_read import MAX_RESPONSE_BYTES

    body = _Body(json.dumps({"ok": True}).encode())
    monkeypatch.setattr(chatgpt_http.urllib.request, "urlopen", lambda *a, **k: body)
    assert chatgpt_http.get_json("https://api.openai.com/x", token="t") == {"ok": True}
    assert body.asked == [MAX_RESPONSE_BYTES + 1]

    # Past the ceiling is a bad answer, said plainly, never a partial parse.
    oversized = b"{" + b" " * 40
    monkeypatch.setattr(chatgpt_http, "MAX_RESPONSE_BYTES", 8)
    with pytest.raises(ChatGptError):
        chatgpt_http.get_json(
            "https://api.openai.com/x", token="t", opener=lambda _r: (200, oversized)
        )


def test_chatgpt_error_body_is_read_with_a_ceiling(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.ai import chatgpt_http

    body = _Body(b'{"error": {"message": "no"}}')
    error = urllib.error.HTTPError("https://api.openai.com/x", 400, "", {}, body)  # type: ignore[arg-type]

    def raising(*_a: Any, **_k: Any) -> Any:
        raise error

    monkeypatch.setattr(chatgpt_http.urllib.request, "urlopen", raising)
    request = urllib.request.Request("https://api.openai.com/x")
    status, _raw, _headers = chatgpt_http._real_opener(request)  # noqa: SLF001
    assert status == 400
    assert body.asked == [chatgpt_http._MAX_ERROR_BYTES]  # noqa: SLF001


def test_gateway_error_body_is_read_with_a_ceiling() -> None:
    from quill.core.ai import gateway_client

    body = _Body(json.dumps({"status": "pending"}).encode())
    error = urllib.error.HTTPError("https://x/", 428, "", {}, body)  # type: ignore[arg-type]
    assert gateway_client._read_payload(error) == {"status": "pending"}  # noqa: SLF001
    assert body.asked == [gateway_client._MAX_ERROR_BYTES]  # noqa: SLF001
