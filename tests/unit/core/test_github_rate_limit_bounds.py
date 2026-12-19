"""#4694 rows 3 and 4: a used-up allowance is refused locally, waits are bounded,
and one host's limit does not stop another's requests."""

from __future__ import annotations

import io
import json
from email.message import Message
from typing import Any
from urllib.error import HTTPError

import pytest

from quill.core.github import hosts
from quill.core.github.rate_limits import (
    MAX_WAIT_SECONDS,
    RATE_LIMITS,
    RateLimitTracker,
    is_wait_message,
    resource_for_path,
    secondary_wait_seconds,
    tracker_for_host,
)
from quill.core.github.rest_transport import GitHubRestError, request_json


class _Response:
    def __init__(self, body: object = None, headers: dict[str, str] | None = None) -> None:
        self.status = 200
        self._body = json.dumps(body or {}).encode()
        self.headers = headers or {}

    def read(self, _limit: int) -> bytes:
        return self._body

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


class _Opener:
    def __init__(self, *outcomes: object) -> None:
        self.outcomes = list(outcomes)
        self.requests: list[Any] = []

    def open(self, request: Any, timeout: int) -> object:
        self.requests.append(request)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


def _http_error(code: int, body: dict[str, object], **headers: str) -> HTTPError:
    message = Message()
    for key, value in headers.items():
        message[key.replace("_", "-")] = value
    return HTTPError(
        "https://api.github.com/x", code, "e", message, io.BytesIO(json.dumps(body).encode())
    )


@pytest.fixture(autouse=True)
def _clear_bindings() -> Any:
    yield
    hosts.forget_bindings()
    RATE_LIMITS.reset()


# -- Row 3: the primary allowance ---------------------------------------------


def test_a_used_up_allowance_refuses_later_requests_before_the_network() -> None:
    tracker = RateLimitTracker(wall=lambda: 1000.0)
    opener = _Opener(
        _http_error(
            403,
            {"message": "API rate limit exceeded"},
            X_RateLimit_Limit="5000",
            X_RateLimit_Remaining="0",
            X_RateLimit_Reset="1600",
        )
    )
    with pytest.raises(GitHubRestError):
        request_json("tok", "GET", "/repos/o/r/issues", opener=opener, tracker=tracker)
    second = _Opener(_Response())
    with pytest.raises(GitHubRestError) as refused:
        request_json("tok", "GET", "/repos/o/r/pulls", opener=second, tracker=tracker)
    assert second.requests == []
    assert is_wait_message(str(refused.value.args[0]))
    assert tracker.exhausted_seconds() == 600


def test_the_refusal_ends_when_the_allowance_resets() -> None:
    now = [1000.0]
    tracker = RateLimitTracker(wall=lambda: now[0])
    tracker.observe({
        "X-RateLimit-Limit": "5000",
        "X-RateLimit-Remaining": "0",
        "X-RateLimit-Reset": "1100",
    })
    now[0] = 1101.0
    opener = _Opener(_Response())
    request_json("tok", "GET", "/user", opener=opener, tracker=tracker)
    assert len(opener.requests) == 1


def test_a_used_up_search_allowance_does_not_stop_core_requests() -> None:
    tracker = RateLimitTracker(wall=lambda: 1000.0)
    tracker.observe({
        "X-RateLimit-Limit": "30",
        "X-RateLimit-Remaining": "0",
        "X-RateLimit-Reset": "1060",
        "X-RateLimit-Resource": "search",
    })
    with pytest.raises(GitHubRestError):
        request_json("tok", "GET", "/search/issues", opener=_Opener(), tracker=tracker)
    opener = _Opener(_Response())
    request_json("tok", "GET", "/user", opener=opener, tracker=tracker)
    assert len(opener.requests) == 1


def test_the_rate_limit_readout_still_goes_while_the_allowance_is_used_up() -> None:
    tracker = RateLimitTracker(wall=lambda: 1000.0)
    tracker.observe({
        "X-RateLimit-Limit": "5000",
        "X-RateLimit-Remaining": "0",
        "X-RateLimit-Reset": "1600",
    })
    opener = _Opener(_Response({"resources": {}}))
    request_json("tok", "GET", "/rate_limit", opener=opener, tracker=tracker)
    assert len(opener.requests) == 1


def test_paths_name_the_allowance_they_draw_on() -> None:
    assert resource_for_path("/graphql") == "graphql"
    assert resource_for_path("/search/code") == "code_search"
    assert resource_for_path("/search/issues") == "search"
    assert resource_for_path("/repos/o/r") == "core"


# -- Row 4: bounded waits, one tracker per host --------------------------------


def test_a_huge_retry_after_is_capped() -> None:
    assert secondary_wait_seconds(429, {"Retry-After": "99999999"}) == MAX_WAIT_SECONDS
    assert (
        secondary_wait_seconds(403, {"Retry-After": "86400"}, "secondary rate limit")
        == MAX_WAIT_SECONDS
    )
    tracker = RateLimitTracker(clock=lambda: 0.0)
    tracker.observe_secondary(10**9)
    assert tracker.wait_seconds() == MAX_WAIT_SECONDS


def test_a_reset_far_ahead_is_capped() -> None:
    tracker = RateLimitTracker(wall=lambda: 0.0)
    tracker.observe({
        "X-RateLimit-Limit": "5000",
        "X-RateLimit-Remaining": "0",
        "X-RateLimit-Reset": "999999",
    })
    assert tracker.exhausted_seconds() == MAX_WAIT_SECONDS


def test_a_refusal_that_only_mentions_abuse_is_not_a_wait() -> None:
    assert secondary_wait_seconds(403, {}, "Repository access blocked due to abuse report") is None
    assert secondary_wait_seconds(403, {}, "You have triggered an abuse detection mechanism") == 60


def test_an_enterprise_wait_does_not_stop_github_com() -> None:
    hosts.bind_token("ghe-token", "ghe.example.com")
    blocked = _Opener(_http_error(429, {"message": "secondary rate limit"}, Retry_After="120"))
    with pytest.raises(GitHubRestError):
        request_json("ghe-token", "GET", "/user", opener=blocked)
    assert tracker_for_host("ghe.example.com").wait_seconds() > 0
    assert RATE_LIMITS.wait_seconds() == 0
    opener = _Opener(_Response())
    request_json("dotcom-token", "GET", "/user", opener=opener)
    assert len(opener.requests) == 1
    with pytest.raises(GitHubRestError):
        request_json("ghe-token", "GET", "/user", opener=_Opener())


def test_resetting_github_com_forgets_every_host() -> None:
    tracker_for_host("ghe.example.com").observe_secondary(60)
    RATE_LIMITS.reset()
    assert tracker_for_host("ghe.example.com").wait_seconds() == 0
    assert tracker_for_host("api.github.com") is RATE_LIMITS
