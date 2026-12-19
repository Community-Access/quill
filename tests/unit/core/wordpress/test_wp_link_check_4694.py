"""#4694 row 53: Check Every Link keeps a busy or erring site apart from a
broken link, pauses when the site asks, and keeps what it found when the
account is refused part-way."""

from __future__ import annotations

from typing import Any

from quill.core.wordpress import link_targets as lt
from quill.core.wordpress import workbench_link_check as lk
from quill.core.wordpress.api import WordPressApiError


class _Api:
    def __init__(self, answers: dict[str, list[object]]) -> None:
        self.answers = answers
        self.asked: list[str] = []

    def get(self, route: str, **params: Any) -> object:
        url = params["url"]
        self.asked.append(url)
        queue = self.answers[url]
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, BaseException):
            raise answer
        return answer


def _holders(*urls: str) -> dict[str, list[lk.Holder]]:
    return {url: [lk.Holder(1, "post", "Hello", "https://site/hello")] for url in urls}


def _err(status: int, wp_code: str = "") -> WordPressApiError:
    return WordPressApiError(f"HTTP {status}.", status=status, wp_code=wp_code)


def test_busy_erring_and_unreached_are_not_broken() -> None:
    api = _Api({
        "https://a": [_err(503)],
        "https://b": [_err(0)],
        "https://c": [_err(404, "no_response")],
        "https://d": [{"title": "Fine"}],
    })
    result = lk.check_links(api, _holders("https://a", "https://b", "https://c", "https://d"))
    assert [b.url for b in result.broken] == ["https://c"]
    assert sorted(b.url for b in result.unchecked) == ["https://a", "https://b"]
    sentence = lk.outcome("Site", result)
    assert "1 of 4 links on Site lead nowhere" in sentence
    assert "2 could not be checked just now" in sentence


def test_a_429_pauses_and_asks_again() -> None:
    api = _Api({"https://a": [_err(429), {"title": "Fine"}]})
    pauses: list[float] = []
    result = lk.check_links(api, _holders("https://a"), sleep=pauses.append)
    assert pauses == [5.0]
    assert api.asked == ["https://a", "https://a"]
    assert result.broken == [] and result.unchecked == []


def test_a_refusal_part_way_keeps_the_partial_result() -> None:
    api = _Api({
        "https://a": [_err(404, "no_response")],
        "https://b": [_err(403, "rest_forbidden")],
        "https://c": [{"title": "never asked"}],
    })
    result = lk.check_links(api, _holders("https://a", "https://b", "https://c"))
    assert result.stopped and result.refused
    assert result.checked == 1
    assert [b.url for b in result.broken] == ["https://a"]
    assert "https://c" not in api.asked
    assert "stopped the check after 1 of 3" in lk.outcome("Site", result)


def test_dead_links_leaves_out_links_that_could_not_be_checked() -> None:
    api = _Api({"https://a": [_err(502)], "https://b": [_err(404, "no_response")]})
    dead = lt.dead_links(api, ["https://a", "https://b"])  # type: ignore[arg-type]
    assert [d.url for d in dead] == ["https://b"]
    target = lt.read_target(api, "https://a")  # type: ignore[arg-type]
    assert target.unchecked and "could not be checked" in target.spoken()
