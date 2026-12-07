"""AI client replies: bounded, every failure coded (#3845: #2642, #3033, #3650)."""

from __future__ import annotations

import http.client
import io
import json
from typing import Any

import pytest

from quill.core import ai_chat, assistant_ai
from quill.core.ai import gateway_client, response_read


class _Reply(io.BytesIO):
    headers: dict[str, str] = {}

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *_a: object) -> None:
        self.close()


def test_read_json_refuses_past_the_ceiling() -> None:
    with pytest.raises(json.JSONDecodeError):
        response_read.read_json(_Reply(b'{"a": "' + b"x" * 64 + b'"}'), max_bytes=16)
    assert response_read.read_json(_Reply(b'{"a": 1}')) == {"a": 1}


# --- #2642: a dropped connection is a friendly error, not a traceback --------


@pytest.mark.parametrize(
    "error",
    [ConnectionResetError("reset"), http.client.RemoteDisconnected("gone"), OSError("tls")],
)
def test_assistant_post_chat_catches_dropped_connections(
    error: BaseException, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_a: object, **_k: object) -> Any:
        raise error

    monkeypatch.setattr(assistant_ai, "urlopen", fail)
    text, problem = assistant_ai._post_chat(
        "https://api.example/v1/chat", {}, b"{}", "openai", timeout_seconds=1
    )
    assert text is None
    assert problem is not None and problem.category == "unreachable"
    models, problem = assistant_ai._fetch_models_from_endpoint(
        "https://api.example/v1/models", {}, timeout_seconds=1, max_models=5
    )
    assert models == [] and problem is not None and problem.category == "unreachable"


# --- #3033: non-object JSON and missing keys are coded errors ----------------


@pytest.mark.parametrize("body", [b"[]", b'"text"', b"42", b"null"])
def test_ai_chat_non_object_reply_is_a_provider_error(
    body: bytes, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ai_chat, "no_downgrade_urlopen", lambda *_a, **_k: _Reply(body))
    with pytest.raises(ai_chat.AIChatProviderError):
        ai_chat.send_prompt("ollama_local", "m", "hi")


@pytest.mark.parametrize(
    "payload",
    [
        {"choices": [None]},
        {"choices": ["x"]},
        {"choices": [{"message": "x"}]},
        {"choices": "nope"},
    ],
)
def test_ai_chat_odd_choices_never_raise_raw(
    payload: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    body = json.dumps(payload).encode()
    monkeypatch.setattr(ai_chat, "no_downgrade_urlopen", lambda *_a, **_k: _Reply(body))
    try:
        result = ai_chat.send_prompt("openai", "m", "hi", api_key="k")
    except ai_chat.AIChatError:
        return
    assert result == ""


def test_ai_chat_model_lists_skip_malformed_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    body = json.dumps({"models": [{"name": "a"}, {"size": 1}, "junk", {"name": 5}]}).encode()
    monkeypatch.setattr(ai_chat, "no_downgrade_urlopen", lambda *_a, **_k: _Reply(body))
    assert [m.id for m in ai_chat.list_models("ollama_local")] == ["a"]
    body2 = json.dumps({"data": [{"id": "b"}, None, {"id": 3}]}).encode()
    monkeypatch.setattr(ai_chat, "no_downgrade_urlopen", lambda *_a, **_k: _Reply(body2))
    assert [m.id for m in ai_chat.list_models("openai", api_key="k")] == ["b"]


# --- #3650 (verified) plus its read: bounded, non-object is {} ---------------


def test_gateway_reply_not_an_object_reads_as_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        gateway_client.urllib.request, "urlopen", lambda *_a, **_k: _Reply(b"[1, 2]")
    )
    assert gateway_client._urlopen_json("https://gateway.example/v1/x") == {}


def test_gateway_disconnect_is_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_a: object, **_k: object) -> Any:
        raise http.client.RemoteDisconnected("gone")

    monkeypatch.setattr(gateway_client.urllib.request, "urlopen", fail)
    with pytest.raises(gateway_client.GatewayError):
        gateway_client._urlopen_json("https://gateway.example/v1/x")


def test_gateway_bearer_is_kept_off_redirects(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Any] = []

    def capture(request: Any, **_k: object) -> _Reply:
        seen.append(request)
        return _Reply(b"{}")

    monkeypatch.setattr(gateway_client.urllib.request, "urlopen", capture)
    gateway_client._urlopen_json("https://gateway.example/v1/x", token="secret")
    request = seen[0]
    assert "Authorization" not in request.headers
    assert request.unredirected_hdrs.get("Authorization") == "Bearer secret"
