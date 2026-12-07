"""The QuillSync client refuses plain http and POSTs the magic-link token (#2412)."""

from __future__ import annotations

import pytest

from quill.apps.beacon.server_client import ServerClient


def test_plain_http_is_refused_but_loopback_is_allowed() -> None:
    with pytest.raises(ValueError):
        ServerClient("http://sync.example.com", "tok")
    with pytest.raises(ValueError):
        ServerClient.verify_magic_link("http://sync.example.com", "secret")
    with pytest.raises(ValueError):
        ServerClient.request_magic_link("http://sync.example.com", "a@b.com")
    ServerClient("http://127.0.0.1:8751", "tok")


def test_verify_posts_the_token_in_the_body() -> None:
    seen: dict = {}

    class _Resp:
        def raise_for_status(self) -> None:
            pass

        def json(self) -> dict:
            return {"device_token": "t"}

    class _Session:
        def post(self, url: str, **kw: object) -> _Resp:
            seen["url"], seen["kw"] = url, kw
            return _Resp()

        def get(self, *a: object, **kw: object) -> _Resp:  # pragma: no cover
            raise AssertionError("token sent in a query string")

    ServerClient.verify_magic_link("https://sync.example.com", "secret", session=_Session())
    assert seen["url"].endswith("/auth/verify")
    assert seen["kw"]["json"]["token"] == "secret"
    assert "params" not in seen["kw"]
