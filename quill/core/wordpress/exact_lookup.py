"""Find the one term or person a typed name means, or say that it is not one (#4689).

WordPress's ``search`` is a "contains" match, newest or most-used first, a
page at a time. Three places took its first row as the answer: a filter for
``category:new`` listed News, a batch "by Sam" moved Samuel's drafts, and a
name only found on the second page did not exist. :func:`named` reads every
page of the search and keeps only the rows whose name *is* the text, so the
caller can tell none from one from several, and refuse the last.

Wx-free. One read per page of matches, through the site's own client.
"""

from __future__ import annotations

import html
from collections.abc import Mapping, Sequence
from typing import Any

from quill.core.wordpress.api import WordPressApi

__all__ = ["MAX_PAGES", "named", "one_id", "several_words"]

MAX_PAGES = 10
"""Pages of a hundred matches read for one name: a thousand rows that contain it."""


def _same(value: Any, text: str, *, exact_case: bool = False) -> bool:
    # REST escapes a term's name for HTML ("Q&amp;A"); a person types "Q&A".
    have = html.unescape(str(value or "")).strip()
    return have == text if exact_case else have.casefold() == text.casefold()


def named(
    api: WordPressApi,
    route: str,
    text: str,
    *,
    fields: Sequence[str] = ("name",),
    max_pages: int = MAX_PAGES,
) -> list[dict[str, Any]]:
    """Every row on *route* one of whose *fields* is exactly *text*, case ignored.

    When several differ only by case and one is written exactly as typed, that
    one alone is the answer ("news" beside "News"). Rows come back with
    ``id`` and the fields asked for.
    """
    wanted = text.strip()
    if not wanted:
        return []
    asked: dict[str, object] = {"search": wanted, "_fields": ",".join(("id", *fields))}
    found: dict[int, dict[str, Any]] = {}
    for raw in api.iter_collection(route, asked, per_page=100, max_pages=max_pages):
        if any(_same(raw.get(f), wanted) for f in fields):
            found.setdefault(int(raw.get("id", 0) or 0), dict(raw))
    rows = [row for ident, row in found.items() if ident]
    as_typed = [r for r in rows if any(_same(r.get(f), wanted, exact_case=True) for f in fields)]
    return as_typed if len(as_typed) == 1 else rows


def several_words(rows: Sequence[Mapping[str, Any]]) -> str:
    """ "numbers 3 and 9": the ids of the rows a name matched, for a refusal to name."""
    ids = [str(r.get("id", "")) for r in rows]
    if len(ids) <= 1:
        return f"number {''.join(ids)}"
    return f"numbers {', '.join(ids[:-1])} and {ids[-1]}"


def one_id(rows: Sequence[Mapping[str, Any]]) -> int:
    """The id when *rows* is exactly one row; 0 for none **and** for several."""
    return int(rows[0].get("id", 0) or 0) if len(rows) == 1 else 0
