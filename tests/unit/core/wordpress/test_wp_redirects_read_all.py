"""Redirect export, import and compare read every page, or say they did not (#4695 C226).

``read_pages`` stopped after five pages of 200 and returned no sign that it
had, so an export of a site with 1,500 redirects silently held 1,000, and an
import's "already there" check missed the rest and made duplicates.
"""

from __future__ import annotations

from typing import Any

from quill.core.wordpress import workbench_redirects as wr
from quill.core.wordpress.workbench_across_more import _redirects


class _Inventory:
    """A fake Redirection plugin holding *count* redirects, 200 a page."""

    def __init__(self, count: int, *, say_total: bool = True) -> None:
        self.rows = [
            {"id": i, "url": f"/old-{i}/", "action_data": {"url": "/new/"}} for i in range(count)
        ]
        self.say_total = say_total
        self.pages: list[int] = []

    def get(self, route: str, **params: Any) -> Any:
        assert route == "redirection/v1/redirect"
        page = int(params["page"])
        self.pages.append(page)
        size = int(params["per_page"])
        items = self.rows[page * size : (page + 1) * size]
        return {"items": items, "total": len(self.rows)} if self.say_total else {"items": items}


def test_more_than_five_pages_are_all_read() -> None:
    site = _Inventory(1_450)
    listed = wr.read_list(site, "redirect")
    assert len(listed.items) == 1_450 and listed.complete and listed.shortfall == ""
    assert site.pages == list(range(8))
    assert [r["url"] for r in listed.items][-1] == "/old-1449/"


def test_an_exact_multiple_of_a_page_stops_at_the_total() -> None:
    site = _Inventory(1_200)
    assert len(wr.read_list(site, "redirect").items) == 1_200
    assert site.pages == list(range(6))


def test_without_a_total_it_reads_until_an_empty_page() -> None:
    site = _Inventory(400, say_total=False)
    listed = wr.read_list(site, "redirect")
    assert len(listed.items) == 400 and listed.complete
    assert site.pages == [0, 1, 2]


def test_a_list_past_the_bound_is_labelled_partial() -> None:
    site = _Inventory(700)
    listed = wr.read_list(site, "redirect", max_pages=2)
    assert len(listed.items) == 400 and not listed.complete
    assert listed.shortfall == "QUILL read only the first 400 of 700; there are more on the site."


def test_compare_names_a_partial_read_as_unread(monkeypatch) -> None:
    import quill.core.wordpress.workbench_across_more as across

    real_read = wr.read_list
    monkeypatch.setattr(across, "_offers", lambda _api, _ns: True)
    monkeypatch.setattr(
        wr, "read_list", lambda api, route, max_pages=0: real_read(api, route, max_pages=1)
    )
    unread: list[str] = []
    found = _redirects(_Inventory(450), "radio", unread)  # type: ignore[arg-type]
    assert len(found) == 200
    assert unread == [
        "redirection/v1/redirect: QUILL read only the first 200 of 450; there are more on the site."
    ]
