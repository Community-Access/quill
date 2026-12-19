"""#4694 row 2: every GraphQL door shares request_json's pacing, observation and cap."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import pytest

from quill.core.github import discussions, project_transport, rest_transport, review_graphql
from quill.core.github.rate_limits import RATE_LIMITS


class _Response:
    def __init__(self, body: bytes, headers: dict[str, str] | None = None) -> None:
        self.status = 200
        self._body = body
        self.headers = headers or {}

    def read(self, limit: int) -> bytes:
        return self._body[:limit]

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


class _Opener:
    def __init__(self, response: _Response) -> None:
        self.response = response
        self.sent = 0

    def open(self, _request: Any, *, timeout: int) -> _Response:
        self.sent += 1
        return self.response


_DOORS: list[Callable[[], object]] = [
    lambda: discussions._request("tok", "query { x }", {}),
    lambda: project_transport.request_graphql("tok", "query { x }", {}),
    lambda: review_graphql._request("tok", "query { x }", {}),
]


@pytest.fixture
def opener(monkeypatch) -> Callable[[_Response], _Opener]:
    def install(response: _Response) -> _Opener:
        made = _Opener(response)
        monkeypatch.setattr(rest_transport, "build_opener", lambda *_a: made)
        return made

    return install


@pytest.mark.parametrize("door", _DOORS)
def test_a_secondary_wait_stops_graphql_before_the_network(door, opener) -> None:
    sent = opener(_Response(b'{"data": {}}'))
    RATE_LIMITS.observe_secondary(60)
    with pytest.raises(Exception) as stopped:
        door()
    assert sent.sent == 0
    assert "GitHub asked QUILL to wait" in str(stopped.value)


@pytest.mark.parametrize("door", _DOORS)
def test_graphql_replies_report_their_allowance(door, opener) -> None:
    opener(
        _Response(
            json.dumps({"data": {}}).encode(),
            {
                "X-RateLimit-Limit": "5000",
                "X-RateLimit-Remaining": "4321",
                "X-RateLimit-Resource": "graphql",
            },
        )
    )
    door()
    bucket = RATE_LIMITS.bucket("graphql")
    assert bucket is not None and bucket.remaining == 4321


@pytest.mark.parametrize("door", _DOORS)
def test_an_oversized_graphql_reply_is_refused(door, opener) -> None:
    opener(_Response(b" " * (rest_transport._MAX_RESPONSE_BYTES + 10)))
    with pytest.raises(Exception, match="larger than QUILL reads"):
        door()
