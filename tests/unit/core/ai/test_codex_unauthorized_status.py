"""Codex: only a real HTTP 401 or sign-in refusal means "sign in again" (#4708 row 13)."""

from __future__ import annotations

import pytest

from quill.core.ai.harness import codex
from quill.core.ai.harness.codex_errors import turn_outcome


def _turn(error: object) -> dict[str, object]:
    return {"status": "failed", "error": error}


@pytest.mark.parametrize(
    "error",
    [
        {"message": "HTTP 401 from the server"},
        {"message": "request failed with status 401"},
        {"message": "401 Unauthorized"},
        {"message": "x", "httpStatusCode": 401},
        {"message": "x", "details": {"status_code": "401"}},
        {"message": "x", "codexErrorInfo": "unauthorized"},
    ],
)
def test_a_real_authorization_failure_asks_to_sign_in(error: object) -> None:
    outcome, _message = turn_outcome(_turn(error), codex.LIMIT_SENTENCE)
    assert outcome == "unauthorized"


@pytest.mark.parametrize(
    "error",
    [
        {"message": "The tool failed at line 401 of build.log"},
        {"message": "Read 401 files before the disk filled up"},
        {"message": "Port 4010 is busy"},
    ],
)
def test_an_unrelated_number_401_is_not_a_sign_in_problem(error: object) -> None:
    outcome, message = turn_outcome(_turn(error), codex.LIMIT_SENTENCE)
    assert outcome == "failed"
    assert message == error["message"]  # type: ignore[index]
