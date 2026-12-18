"""Time-limited matching for Cast episode titles and feed text."""

from __future__ import annotations

import re
from collections.abc import Callable
from functools import lru_cache
from time import monotonic

from quill.core.error_codes import CodedError

# Matching runs during redraw. One slow pattern should not consume another
# full time slice on each of the next several thousand rows.
_MATCH_SECONDS = 0.02
_RETRY_SECONDS = 2.0


class MatchUnavailable(CodedError):
    """An undecided test must never hide an episode, even in Keep matching."""

    code = "QUILL-PODCASTS-FILTER-MATCH"
    user_hint = "Simplify the episode filter or try again later."


@lru_cache(maxsize=128)
def matcher(source: str, flags: int, *, whole: bool) -> Callable[[str], bool]:
    """Keep compiled patterns and their retry time, never the episode text."""
    import regex

    try:
        pattern = regex.compile(source, flags | regex.VERSION0)
    except (regex.error, re.error, ValueError, OverflowError, RecursionError) as exc:
        raise MatchUnavailable from exc
    operation = pattern.fullmatch if whole else pattern.search
    retry_at = 0.0

    def match(text: str) -> bool:
        nonlocal retry_at
        if monotonic() < retry_at:
            raise MatchUnavailable
        try:
            return operation(text, timeout=_MATCH_SECONDS) is not None
        except TimeoutError as exc:
            retry_at = monotonic() + _RETRY_SECONDS
            raise MatchUnavailable from exc

    return match
