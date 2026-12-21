"""Events lists that outrun the read cap say so (#4708 row 26)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.core.wordpress import workbench_events as we


class _Api:
    def __init__(self, total_pages: int) -> None:
        self.total_pages = total_pages
        self.calls: list[dict[str, Any]] = []

    def get(self, route: str, **kw: Any) -> dict[str, Any]:
        self.calls.append(kw)
        page = kw["page"]
        return {"events": [{"id": page}], "total_pages": self.total_pages}


def test_a_route_with_more_pages_than_the_cap_is_reported_capped() -> None:
    rows, capped = we.collect_capped(_Api(we._PAGES + 3), "events", {})
    assert len(rows) == we._PAGES and capped is True


def test_a_route_that_fits_is_not_capped() -> None:
    rows, capped = we.collect_capped(_Api(2), "events", {})
    assert len(rows) == 2 and capped is False


def test_the_capped_row_names_the_limit() -> None:
    row = we.capped_row("Radio", 300, "events")
    assert row.kind == "unread" and "first 300 events" in row.detail


def test_load_events_inserts_the_row_and_asks_the_past_newest_first() -> None:
    api = _Api(we._PAGES + 1)
    ctx = SimpleNamespace(api=api, name="Radio", info=SimpleNamespace(namespaces=(we.NAMESPACE,)))
    rows = we.load_events(ctx, "past", {})
    assert rows[0].kind == "unread"
    assert api.calls[0]["order"] == "DESC"
