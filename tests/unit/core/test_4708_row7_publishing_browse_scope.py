"""Publishing Browse: matching statuses, and incomplete lists named (#4708 row 7).

Every request goes to a fake ``urlopen``; no site is contacted.
"""

from __future__ import annotations

import json
from urllib.parse import parse_qs, urlparse

import pytest

from quill.core import publishing, publishing_browse_scope, publishing_clients
from quill.core.publishing import AUTH_METHOD_APP_PASSWORD, PublishingConnectionProfile


class _Response:
    def __init__(self, payload: object, headers: dict[str, str] | None = None) -> None:
        self._payload = payload
        self.headers = headers or {}

    def read(self, *_a: object) -> bytes:
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


def _profile() -> PublishingConnectionProfile:
    return PublishingConnectionProfile(
        id="pub-one",
        label="Site one",
        provider_id="wordpress",
        site_url="https://example.com",
        auth_method=AUTH_METHOD_APP_PASSWORD,
        account_identifier="writer",
    )


def _rows(start: int, count: int, status: str = "publish") -> list[dict]:
    return [
        {
            "id": n,
            "link": f"https://example.com/?p={n}",
            "title": {"rendered": f"Post {n}"},
            "status": status,
            "modified_gmt": f"2026-06-08T04:{n % 60:02d}:00",
            "type": "post",
        }
        for n in range(start, start + count)
    ]


class _Site:
    """A fake WordPress collection endpoint with ``total`` posts."""

    def __init__(self, total: int, *, send_total: bool = True, status: str = "publish") -> None:
        self.total = total
        self.send_total = send_total
        self.status = status
        self.calls: list[dict[str, list[str]]] = []

    def urlopen(self, request, **_kwargs):
        query = parse_qs(urlparse(request.full_url).query)
        self.calls.append(query)
        page = int(query["page"][0])
        size = int(query["per_page"][0])
        first = (page - 1) * size + 1
        count = max(0, min(size, self.total - first + 1))
        headers = {"X-WP-Total": str(self.total)} if self.send_total else {}
        return _Response(_rows(first, count, self.status), headers)


def _browse(monkeypatch, site: _Site, **kwargs):
    monkeypatch.setattr(publishing_clients, "urlopen", site.urlopen)
    return publishing.browse_publishing_content(
        _profile(), "secret", content_kinds=("post",), **kwargs
    )


# -- statuses ---------------------------------------------------------------- #


@pytest.mark.parametrize("status", ["future", "pending", "private"])
def test_a_requested_status_is_the_status_asked_of_the_site(monkeypatch, status) -> None:
    site = _Site(2, status=status)

    ok, _message, items = _browse(monkeypatch, site, statuses=(status,))

    assert ok is True
    assert site.calls[0]["status"] == [status]
    assert {item.status for item in items} == {status}


def test_an_unsupported_status_is_refused_not_swapped_for_the_default(monkeypatch) -> None:
    site = _Site(2)

    ok, message, items = _browse(monkeypatch, site, statuses=("trash",))

    assert ok is False and items == []
    assert site.calls == []  # nothing was fetched under a different question
    assert message.startswith("Cannot browse by status trash.")
    assert "scheduled" in message and "pending review" in message


def test_no_status_named_still_means_published_and_draft(monkeypatch) -> None:
    site = _Site(1)
    _browse(monkeypatch, site)
    assert site.calls[0]["status"] == ["publish,draft"]


# -- completeness ------------------------------------------------------------ #


def test_a_list_longer_than_one_page_is_followed_to_its_end(monkeypatch) -> None:
    site = _Site(120)

    ok, message, items = _browse(monkeypatch, site)

    assert ok is True
    assert len(items) == 120
    assert [call["page"][0] for call in site.calls] == ["1", "2", "3"]
    assert message == "Loaded publishing content from example.com."


def test_a_list_past_the_ceiling_says_how_many_of_how_many(monkeypatch) -> None:
    site = _Site(812)
    ceiling = publishing_browse_scope.PAGE_SIZE * publishing_browse_scope.MAX_PAGES

    ok, message, items = _browse(monkeypatch, site)

    assert ok is True
    assert len(items) == ceiling
    assert len(site.calls) == publishing_browse_scope.MAX_PAGES
    assert message.startswith("Loaded part of the publishing content from example.com.")
    assert f"Posts: showing the newest {ceiling} of 812." in message
    assert "The list is incomplete" in message


def test_exactly_one_full_page_is_complete_and_asks_for_no_page_past_the_end(
    monkeypatch,
) -> None:
    site = _Site(publishing_browse_scope.PAGE_SIZE)

    _ok, message, items = _browse(monkeypatch, site)

    assert len(items) == publishing_browse_scope.PAGE_SIZE
    assert len(site.calls) == 1
    assert message == "Loaded publishing content from example.com."


def test_a_full_page_from_a_site_that_gives_no_total_may_have_more(monkeypatch) -> None:
    site = _Site(300, send_total=False)

    _ok, message, items = _browse(monkeypatch, site)

    assert len(items) == publishing_browse_scope.PAGE_SIZE
    assert len(site.calls) == 1
    assert "Posts: showing the newest 50; the site may have more." in message


def test_a_short_page_with_no_total_is_complete(monkeypatch) -> None:
    site = _Site(7, send_total=False)
    _ok, message, items = _browse(monkeypatch, site)
    assert len(items) == 7
    assert message == "Loaded publishing content from example.com."


def test_cancel_between_pages_cancels_the_browse(monkeypatch) -> None:
    site = _Site(500)
    answers = iter([False, True])

    monkeypatch.setattr(publishing_clients, "urlopen", site.urlopen)
    with pytest.raises(publishing_clients.PublishingOperationCancelled):
        publishing.browse_publishing_content(
            _profile(),
            "secret",
            content_kinds=("post",),
            is_cancelled=lambda: next(answers),
        )
    assert len(site.calls) == 1
