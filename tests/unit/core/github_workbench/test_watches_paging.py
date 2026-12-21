"""Comment and review watches read every page, or say they could not (#4708 row 19)."""

from __future__ import annotations

from typing import Any

from quill.core.github.rest_transport import RestResponse
from quill.core.github.watches import Watch, check_watch


class _PagedApi:
    host = "github.com"

    def __init__(
        self, pages: list[list[dict[str, Any]]], link_host: str = "api.github.com"
    ) -> None:
        self.pages = pages
        self.link_host = link_host

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> RestResponse:
        page = int((query or {}).get("page", "1"))
        headers = {}
        if page < len(self.pages):
            headers["link"] = (
                f'<https://{self.link_host}{path}?per_page=100&page={page + 1}>; rel="next"'
            )
        return RestResponse(200, headers, self.pages[page - 1])


def _comments(start: int, count: int) -> list[dict[str, Any]]:
    return [{"id": n, "user": {"login": "ada"}} for n in range(start, start + count)]


def test_a_comment_past_the_first_hundred_is_seen() -> None:
    api = _PagedApi([_comments(1, 100), _comments(101, 1)])
    watch = Watch(
        "w", "comment", "o/r", number=5, primed=True, seen=tuple(str(n) for n in range(1, 101))
    )

    updated, said = check_watch(api, watch, now=lambda: 1.0)  # type: ignore[arg-type]

    assert said == ["ada commented on #5 in o/r."]
    assert "101" in updated.seen


def test_a_review_list_that_cannot_be_followed_is_reported_not_trusted() -> None:
    api = _PagedApi([_comments(1, 2), _comments(3, 2)], link_host="evil.example.com")
    watch = Watch("w", "review", "o/r", number=5, primed=True, seen=("1",))

    updated, said = check_watch(api, watch, now=lambda: 1.0)  # type: ignore[arg-type]

    assert said == []
    assert updated.last_result.startswith("Could not check: Could not read every row.")
    assert updated.seen == ("1",)  # nothing marked seen from a partial read
