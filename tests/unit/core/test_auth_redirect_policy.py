"""Credentials stay on their host and off plain http (#2466, #2480, #3033)."""

from __future__ import annotations

import http.client
from typing import Any
from urllib.request import Request

import pytest

from quill.core import ai_chat
from quill.core.wordpress import api as wpapi
from quill.core.wordpress import site_space


def test_ai_chat_refuses_a_key_over_plain_http_to_a_remote_host() -> None:
    with pytest.raises(ai_chat.AIChatCredentialError):
        ai_chat._check_keyed_endpoint("http://api.example.com/v1/models", {"Authorization": "x"})


@pytest.mark.parametrize(
    "url",
    ["https://api.example.com/v1", "http://127.0.0.1:11434/v1", "http://localhost:1234/v1"],
)
def test_ai_chat_allows_https_and_loopback(url: str) -> None:
    ai_chat._check_keyed_endpoint(url, {"Authorization": "x"})


def test_ai_chat_without_a_key_may_use_http() -> None:
    ai_chat._check_keyed_endpoint("http://ollama.example.com/api/tags", {})


def test_ai_chat_refusal_happens_before_any_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_a: Any, **_k: Any) -> Any:
        raise AssertionError("network reached")

    monkeypatch.setattr(ai_chat, "no_downgrade_urlopen", boom)
    with pytest.raises(ai_chat.AIChatCredentialError):
        ai_chat.send_prompt("openai", "m", "hi", api_key="k", base_url="http://evil.example/v1")


def test_wordpress_https_site_uses_the_no_downgrade_opener(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    def fake(request: Request, **_k: Any) -> Any:
        seen["unredirected"] = dict(request.unredirected_hdrs)
        seen["headers"] = dict(request.headers)
        return "ok"

    monkeypatch.setattr(wpapi, "no_downgrade_urlopen", fake)
    request = Request("https://site.example/wp-json/", headers={"Authorization": "Basic s"})
    assert wpapi.send_to_site(request, timeout=1) == "ok"
    assert "Authorization" in seen["unredirected"]
    assert "Authorization" not in seen["headers"]


class _CutShort:
    def __call__(self, request: Request, **_k: Any) -> Any:
        raise http.client.IncompleteRead(b"partial")


def _api() -> wpapi.WordPressApi:
    return wpapi.WordPressApi(
        wpapi.SiteAddress("https://site.example"),
        wpapi.SiteAuth("app_password", "u", "s"),
        opener=_CutShort(),
    )


def test_wordpress_cut_short_reply_is_a_coded_error() -> None:
    with pytest.raises(wpapi.WordPressApiError):
        _api().request("GET", "/wp/v2/posts")


def test_wordpress_design_download_cut_short_is_a_coded_error() -> None:
    with pytest.raises(wpapi.WordPressApiError):
        site_space.fetch_bytes(_api(), site_space.EXPORT)
