"""A 429 that means "no credit left" says so, instead of "wait a moment".

Found by the QUILL Scan live run on 2026-12-08: OpenAI answers 429 both when
requests come too fast and when the account has no credit, and QUILL said
"Rate limited ... Wait a moment and try again." for both, so a person with an
empty account waited, tried again and got the same sentence.
"""

import pytest

from quill.core.assistant_ai import _message_for_category


@pytest.mark.parametrize(
    "detail",
    [
        "You exceeded your current quota, please check your plan and billing details.",
        "You have no credits remaining. Add credits to continue using the API.",
        "insufficient_quota",
    ],
)
def test_a_quota_429_says_the_account_is_out_of_credit(detail):
    said = _message_for_category("rate_limited", endpoint="https://api.example.test", detail=detail)
    assert said.startswith("The AI provider says the account is out of credit or quota")
    assert detail in said and "Wait a moment" not in said


@pytest.mark.parametrize("detail", [None, "", "Rate limit reached for requests per minute."])
def test_a_real_rate_limit_still_says_wait(detail):
    said = _message_for_category("rate_limited", endpoint="https://api.example.test", detail=detail)
    assert said == "Rate limited by the AI provider. Wait a moment and try again."
