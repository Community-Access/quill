"""Reading a Codex turn error: is it a sign-in problem, or just text that says 401?"""

from __future__ import annotations

import json
import re
from typing import Any

#: Codex's own wording, not the plain ChatGPT plan's (codex.md 10A.5).
SIGNED_OUT = (
    "Your Codex sign-in (ChatGPT plan) has ended. Nothing was sent. "
    "Sign in again in Choose Your AI."
)

#: The sign-in stopped being accepted after a step had already run. The turn is
#: never sent again -- that would run the step a second time (#2527) -- so the
#: sentence cannot say "Nothing was sent".
ACTED_THEN_SIGNED_OUT = (
    "Your Codex sign-in (ChatGPT plan) stopped being accepted part way through the "
    "task. The steps already taken were not run again. Sign in again in Choose Your "
    "AI if it asks, then send what is left of the task."
)

_HTTP_401 = re.compile(r"\b(?:http|status|code)\b[^0-9\n]{0,12}\b401\b")
_STATUS_KEYS = ("status", "statuscode", "status_code", "httpstatuscode", "http_status", "code")


def is_unauthorized(error: object, raw: str) -> bool:
    """Whether the error is an HTTP 401 or a sign-in refusal, not any number 401 in text.

    A turn error that merely mentions 401 (a line number, a count, a file name) is
    not a sign-in problem, and telling the person to sign in again would send them
    away from the real fault.
    """
    if "unauthorized" in raw:
        return True
    pending: list[object] = [error]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            for key, value in item.items():
                name = str(key).lower().replace("-", "_")
                if name in _STATUS_KEYS and str(value).strip() == "401":
                    return True
                pending.append(value)
        elif isinstance(item, list):
            pending.extend(item)
        elif isinstance(item, str) and _HTTP_401.search(item.lower()):
            return True
    return False


def turn_outcome(turn: dict[str, Any], limit_sentence: str) -> tuple[str, str]:
    """``(outcome, message)`` for a ``turn/completed`` turn."""
    status = str(turn.get("status", ""))
    if status == "completed":
        return "completed", ""
    error = turn.get("error")
    raw = json.dumps(error).lower() if error is not None else ""
    if "usagelimitexceeded" in raw or "usage_limit_exceeded" in raw:
        return "limit", limit_sentence
    if is_unauthorized(error, raw):
        return "unauthorized", SIGNED_OUT
    message = error.get("message") if isinstance(error, dict) else None
    return status or "failed", str(message or "The Codex engine reported an error.")
