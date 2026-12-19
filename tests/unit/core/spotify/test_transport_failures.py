"""#4694 rows 44 and 45: Spotify honours a 429's Retry-After, reports every
transport failure as its own error, bounds reads, and distrusts a non-finite
stored expiry. Publishing maps ``http.client`` failures like any other drop."""

from __future__ import annotations

import http.client
import io
import json
import urllib.error
from typing import Any

import pytest

from quill.core.spotify import auth
from quill.core.spotify import client as spotify_client
from quill.core.spotify.client import SpotifyClient, SpotifyClientError
from quill.core.spotify.token_store import TokenBundle

_NOW = 1000.0


def _client() -> SpotifyClient:
    tokens = TokenBundle(access_token="a", refresh_token="r", expires_at=_NOW + 3600)
    return SpotifyClient(tokens, "cid", time_fn=lambda: _NOW)


class _Ok:
    status = 200

    def __init__(self, body: bytes) -> None:
        self._body = io.BytesIO(body)
        self.headers: dict[str, str] = {}

    def read(self, size: int = -1) -> bytes:
        return self._body.read(size)

    def __enter__(self) -> _Ok:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def _rate_limited(retry_after: str) -> urllib.error.HTTPError:
    headers = http.client.HTTPMessage()
    headers["Retry-After"] = retry_after
    return urllib.error.HTTPError(
        "https://api.spotify.com/v1/me", 429, "Too Many", headers, io.BytesIO(b"{}")
    )


def _serve(monkeypatch: pytest.MonkeyPatch, *answers: Any) -> list[float]:
    queue = list(answers)
    slept: list[float] = []

    def _urlopen(*_a: Any, **_k: Any) -> Any:
        answer = queue.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    monkeypatch.setattr(spotify_client.urllib.request, "urlopen", _urlopen)
    monkeypatch.setattr(spotify_client, "_sleep", slept.append)
    return slept


def test_a_short_retry_after_is_waited_out_once(monkeypatch: pytest.MonkeyPatch) -> None:
    slept = _serve(monkeypatch, _rate_limited("2"), _Ok(json.dumps({"id": "u1"}).encode()))
    assert _client().get_me()["id"] == "u1"
    assert slept == [2.0]


def test_a_long_retry_after_is_reported_not_slept(monkeypatch: pytest.MonkeyPatch) -> None:
    slept = _serve(monkeypatch, _rate_limited("600"))
    with pytest.raises(SpotifyClientError, match="limiting requests.*600 seconds"):
        _client().get_me()
    assert slept == []


def test_a_second_429_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    slept = _serve(monkeypatch, _rate_limited("1"), _rate_limited("1"))
    with pytest.raises(SpotifyClientError, match="limiting requests"):
        _client().get_me()
    assert slept == [1.0]


@pytest.mark.parametrize(
    "failure",
    [http.client.RemoteDisconnected("gone"), http.client.BadStatusLine("x"), ValueError("bad")],
)
def test_http_client_failures_are_a_client_error(
    monkeypatch: pytest.MonkeyPatch, failure: BaseException
) -> None:
    _serve(monkeypatch, failure)
    with pytest.raises(SpotifyClientError, match="Could not reach Spotify"):
        _client().get_me()


def test_a_reply_past_the_cap_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(spotify_client, "_MAX_REPLY_BYTES", 8)
    _serve(monkeypatch, _Ok(b'{"id": "u1", "padding": "................"}'))
    with pytest.raises(SpotifyClientError, match="too large"):
        _client().get_me()


def test_the_token_exchange_maps_http_client_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    def _urlopen(*_a: Any, **_k: Any) -> Any:
        raise http.client.IncompleteRead(b"x")

    monkeypatch.setattr(auth.urllib.request, "urlopen", _urlopen)
    with pytest.raises(auth.SpotifyAuthError):
        auth.refresh("r", "cid")


@pytest.mark.parametrize("stored", ["Infinity", "NaN", "-Infinity"])
def test_a_non_finite_stored_expiry_is_treated_as_expired(stored: str) -> None:
    raw = '{"access_token": "a", "refresh_token": "r", "expires_at": ' + stored + "}"
    assert TokenBundle.from_json(raw).expires_at == 0.0


# -- publishing clients ----------------------------------------------------------


@pytest.mark.parametrize(
    "failure",
    [
        http.client.RemoteDisconnected("closed"),
        ConnectionResetError(10054, "reset"),
        TimeoutError("timed out"),
    ],
)
def test_publishing_request_maps_transport_failures(
    monkeypatch: pytest.MonkeyPatch, failure: BaseException
) -> None:
    from quill.core import publishing_clients

    def _urlopen(*_a: Any, **_k: Any) -> Any:
        raise failure

    monkeypatch.setattr(publishing_clients, "urlopen", _urlopen)
    with pytest.raises(publishing_clients._PublishingRequestError) as caught:
        publishing_clients._request_json(
            "https://blog.example.com/wp-json/wp/v2/posts",
            account_identifier="me",
            secret="secret",
            timeout_seconds=5,
        )
    message = str(caught.value)
    assert "timed out" in message or "Could not reach" in message
