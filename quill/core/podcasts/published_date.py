"""One reading of an episode's published date, for every podcast decision (#3257, #3859).

Feeds write dates two ways: RSS as RFC 2822 ("Mon, 05 Jan 2026 10:00:00
+0000") and Atom, local imports and QUILL's own stamps as ISO 8601. Each
caller used to pick one: retention read only ISO, so every RFC 2822 download
looked older than any age limit and was deleted on the first sweep; the
episode sort read only RFC 2822; and keep-last-N, backfill, the queue and the
republish check compared the raw strings, which sorts RFC 2822 by weekday
name. Everything now asks here.

wx-free, strict-typed.
"""

from __future__ import annotations

from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from functools import lru_cache

__all__ = ["parse_published", "published_key"]


@lru_cache(maxsize=16_384)
def parse_published(published: str) -> datetime | None:
    """*published* as an aware datetime (UTC when it names no zone), or ``None``."""
    text = (published or "").strip()
    if not text:
        return None
    try:
        parsed: datetime | None = datetime.fromisoformat(text)
    except ValueError:
        try:
            parsed = parsedate_to_datetime(text)
        except (TypeError, ValueError, IndexError):
            return None
    if parsed is None:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def published_key(published: str) -> float:
    """A sortable timestamp for *published*; an unreadable date sorts oldest (0.0)."""
    parsed = parse_published(published)
    if parsed is None:
        return 0.0
    try:
        return parsed.timestamp()
    except (OverflowError, OSError, ValueError):
        return 0.0
