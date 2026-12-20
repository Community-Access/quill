"""A whole collection for a chooser, or a plain statement that it is partial.

Shop pickers read one page of 100 customers or products, so the 101st was
simply absent from the choice, with nothing said (#4698 row 12). A chooser
now pages through up to :data:`CHOOSER_LIMIT` rows and, past that, knows it
holds only part of the list and can say so.

wx-free, strict-typed.
"""

from __future__ import annotations

from typing import Any

from quill.core.wordpress.api import WordPressApiError

__all__ = ["CHOOSER_LIMIT", "collect", "partial_note"]

#: More rows than anybody arrows through; the point is that the cut is said.
CHOOSER_LIMIT = 2000
_PAGE = 100


def collect(
    api: Any, route: str, *, limit: int | None = None, **params: object
) -> tuple[list[dict[str, Any]], bool]:
    """Up to *limit* (default :data:`CHOOSER_LIMIT`) items of *route*, and whether more exist."""
    limit = CHOOSER_LIMIT if limit is None else limit
    rows: list[dict[str, Any]] = []
    page = 1
    while len(rows) <= limit:
        try:
            found = api.get(route, per_page=_PAGE, page=page, **params)
        except WordPressApiError as exc:
            # Asking one page past the end is a 400, not a failure.
            if page > 1 and exc.wp_code == "rest_post_invalid_page_number":
                break
            raise
        batch = [r for r in found if isinstance(r, dict)] if isinstance(found, list) else []
        rows.extend(batch)
        if len(batch) < _PAGE:
            break
        page += 1
    return rows[:limit], len(rows) > limit


def partial_note(what: str, shown: int, partial: bool) -> str:
    """A sentence saying the list holds only the first *shown*, or "" when whole."""
    if not partial:
        return ""
    return f"Only the first {shown} {what} are listed; search the site for the rest."
