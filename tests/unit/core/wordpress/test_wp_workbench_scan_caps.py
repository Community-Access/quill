"""A scan that stops at its page cap says so, as a limit, not as an empty list (#4708 row 25)."""

from __future__ import annotations

from typing import Any

from quill.core.wordpress.workbench_across import _all


class _Api:
    def __init__(self, count: int) -> None:
        self.count = count
        self.max_pages_asked = 0

    def iter_collection(self, route: str, params: Any = None, **kw: Any):
        self.max_pages_asked = kw.get("max_pages", 0)
        return iter([{"id": n} for n in range(self.count)])


def test_more_rows_than_the_cap_is_recorded_as_a_deliberate_limit() -> None:
    unread: list[str] = []
    rows = _all(_Api(250), "wp/v2/posts", {}, 2, unread)  # type: ignore[arg-type]

    assert len(rows) == 200
    assert unread == ["wp/v2/posts: only the first 200 rows were read, a limit QUILL sets"]


def test_exactly_the_cap_is_not_called_partial() -> None:
    unread: list[str] = []
    api = _Api(200)
    rows = _all(api, "wp/v2/posts", {}, 2, unread)  # type: ignore[arg-type]

    assert len(rows) == 200 and unread == []
    assert api.max_pages_asked == 3  # one more page is asked for, to know there is more
