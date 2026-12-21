"""Role lists read every page, or say they could not, before stating a negative (#4708 row 18)."""

from __future__ import annotations

from typing import Any

from quill.core.github import role_reports as rr
from quill.core.github.rest_transport import RestResponse

REPO = "acme/web"


class _PagedApi:
    host = "github.com"

    def __init__(self, pages: dict[str, list[list[dict[str, Any]]]], link_host: str) -> None:
        self.pages = pages
        self.link_host = link_host

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> RestResponse:
        pages = self.pages.get(path, [[]])
        page = int((query or {}).get("page", "1"))
        headers = {}
        if page < len(pages):
            headers["link"] = (
                f'<https://{self.link_host}{path}?per_page=100&page={page + 1}>; rel="next"'
            )
        return RestResponse(200, headers, pages[page - 1])


def _holders(link_host: str) -> _PagedApi:
    first = [{"login": "a", "role_name": "write"}]
    second = [{"login": "b", "role_name": "write"}]
    return _PagedApi({f"/repos/{REPO}/collaborators": [first, second]}, link_host)


def test_role_holders_include_people_past_the_first_page() -> None:
    found, why = rr.role_holders(_holders("api.github.com"), REPO)  # type: ignore[arg-type]

    assert why == ""
    assert found == {"write": ["a", "b"]}


def test_a_partial_role_list_is_not_turned_into_nobody() -> None:
    found, why = rr.role_holders(_holders("evil.example.com"), REPO)  # type: ignore[arg-type]

    assert found == {}
    assert why.startswith(f"QUILL could not read everyone with access to {REPO}")


def test_the_view_as_role_report_says_unknown_rather_than_nobody() -> None:
    text = rr.role_report(_holders("evil.example.com"), "write", REPO)  # type: ignore[arg-type]

    assert "could not read everyone" in text
    assert "nobody has write" not in text
