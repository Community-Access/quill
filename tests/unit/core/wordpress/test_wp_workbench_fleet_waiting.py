"""The Fleet's comments-waiting number is the site's total, or says it is a floor (#4689 row 48).

It was the length of the first page, so a site with 2,400 comments held for
approval read "100 comments waiting".
"""

from __future__ import annotations

from typing import Any

from quill.core.wordpress import workbench_across as across
from quill.core.wordpress.workbench_fleet import fleet_fact, fleet_rows


class _Response:
    def __init__(self, total: int | None) -> None:
        self.payload: list[Any] = []
        self.total = total


class Api:
    """A site with *held* comments waiting; *total* is the header it sends (None: stripped)."""

    def __init__(self, held: int, *, header: bool = True) -> None:
        self.held = held
        self.header = header
        self.asked: list[tuple[str, dict[str, Any]]] = []

    def request(self, method: str, route: str, *, params: Any = None) -> _Response:
        self.asked.append((route, dict(params or {})))
        return _Response(self.held if self.header else None)

    def iter_collection(self, route: str, params: Any = None, *, max_pages: int = 1000, **_kw: Any):
        self.asked.append((route, dict(params or {})))
        yield from ({"id": n} for n in range(min(self.held, 100 * max_pages)))

    def get(self, route: str, **_params: Any) -> Any:
        return {}


def test_the_count_is_the_sites_own_total_not_the_first_page() -> None:
    api = Api(2400)
    fact = fleet_fact(api, "6.9", ["wp/v2"], now=1000.0)
    assert fact["waiting"] == 2400 and fact["waiting_or_more"] is False
    assert api.asked == [("wp/v2/comments", {"status": "hold", "_fields": "id", "per_page": 1})]
    row = fleet_rows([("Radio", fact)], now=1000.0)[0]
    assert "2400 comments waiting" in row.cell("state")
    assert "or more" not in row.detail


def test_a_site_that_strips_the_total_gets_a_labelled_floor() -> None:
    fact = fleet_fact(Api(2400, header=False), "6.9", ["wp/v2"], now=1000.0)
    assert fact["waiting"] == 100 and fact["waiting_or_more"] is True
    for rows in (fleet_rows([("Radio", fact)], now=1000.0), across.fleet_rows([("Radio", fact)])):
        said = rows[0].cell("state")
        assert "100 or more comments waiting (only the first 100 were counted)" in said


def test_a_short_page_without_a_total_is_still_exact() -> None:
    fact = fleet_fact(Api(7, header=False), "6.9", ["wp/v2"], now=1000.0)
    assert fact["waiting"] == 7 and fact["waiting_or_more"] is False
    assert "7 comments waiting" in fleet_rows([("Radio", fact)], now=1000.0)[0].cell("state")
