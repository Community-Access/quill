"""Reading WordPress ``batch/v1`` answers: a missing answer is a failure (#3864).

``WordPressApi.batch`` keeps one answer per request, in order, and puts ``{}``
where WordPress sent ``null`` (``require-all-validate`` nulls a whole chunk
that failed validation) or sent nothing at all. Every caller reads those
answers the same way through here, so none can mistake ``{}`` for success:
only an explicit 2xx ``status`` is a write the site did. Defaulting a missing
status to 200 is how Library Alt Text once reported pictures as saved when the
site had stored nothing (#3144).

No wx.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from quill.core.wordpress.api import WordPressApiError

__all__ = ["answer_body", "answer_ok", "answers_ok", "confirm_all", "failed_count"]


def answer_ok(answer: object) -> bool:
    """Whether one batch answer says the site did the write (an explicit 2xx)."""
    if not isinstance(answer, dict):
        return False
    try:
        status = int(answer.get("status") or 0)
    except (TypeError, ValueError):
        return False
    return 200 <= status < 300


def answers_ok(answers: Sequence[object], count: int) -> list[bool]:
    """Request *i*'s outcome for each of *count* requests; a missing answer is ``False``."""
    return [answer_ok(answers[i]) if i < len(answers) else False for i in range(count)]


def failed_count(answers: Sequence[object], count: int) -> int:
    """How many of *count* batched requests the site did not confirm."""
    return answers_ok(answers, count).count(False)


def confirm_all(answers: Sequence[object], count: int, what: str) -> None:
    """Raise unless the site confirmed all *count* writes; for a step that must not follow.

    For a batch whose success a destructive next step depends on (a merge
    deletes the old term only once every post has moved): *what* completes
    "N of M <what>, so nothing was deleted."
    """
    failed = failed_count(answers, count)
    if failed:
        raise WordPressApiError(f"{failed} of {count} {what}, so nothing was deleted.")


def answer_body(answer: object) -> dict[str, Any]:
    """The item WordPress sent back with a confirmed answer, else ``{}``."""
    if not answer_ok(answer):
        return {}
    assert isinstance(answer, dict)
    body = answer.get("body")
    return body if isinstance(body, dict) else {}
