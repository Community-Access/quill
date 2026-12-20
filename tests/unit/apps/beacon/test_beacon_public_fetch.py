"""#4695 C205: Beacon feed, chapter and health reads go through the public-only fetch."""

from __future__ import annotations

import socket
import urllib.error
from email.message import Message
from typing import Any

import pytest

from quill.apps.beacon import feeds, health, net_guard
from quill.core import net_public
from quill.core.net_public import HttpReply

_FEED = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>Show</title>
<item><title>Ep 1</title><guid>g1</guid></item></channel></rss>"""


def _public_dns(monkeypatch: pytest.MonkeyPatch, answers: dict[str, str]) -> None:
    def _lookup(host: str, port: int, *a: Any, **k: Any) -> list[Any]:
        address = answers.get(host, "93.184.216.34")
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, port))]

    monkeypatch.setattr(socket, "getaddrinfo", _lookup)


def test_a_feed_is_read_through_the_public_only_fetch(monkeypatch: pytest.MonkeyPatch) -> None:
    _public_dns(monkeypatch, {})
    asked: list[tuple[str, int]] = []

    def _fetch(url: str, *, max_bytes: int, **_k: Any) -> HttpReply:
        asked.append((url, max_bytes))
        return HttpReply(200, {"Content-Type": "application/rss+xml; charset=utf-8"}, _FEED, url)

    monkeypatch.setattr(net_public, "fetch", _fetch)
    show = feeds.fetch_feed("https://feeds.example.com/show.xml")
    assert show.title == "Show"
    assert asked == [("https://feeds.example.com/show.xml", net_guard.MAX_RESPONSE_BYTES + 1)]


def test_a_redirect_into_the_home_network_is_refused_and_said(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The real fetch: the first hop is public, its redirect names 127.0.0.1."""
    _public_dns(monkeypatch, {})

    import urllib.request

    opened: list[str] = []

    def _open(self: Any, request: Any, *a: Any, **k: Any) -> Any:
        url = request.full_url if hasattr(request, "full_url") else str(request)
        opened.append(url)
        headers = Message()
        headers["Location"] = "http://127.0.0.1:8080/admin"
        raise urllib.error.HTTPError(url, 302, "Found", headers, None)

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", _open)
    monkeypatch.setattr(urllib.request, "getproxies", dict)
    with pytest.raises(net_guard.UnsafeUrlError, match="Refused"):
        feeds.fetch_feed("https://feeds.example.com/show.xml")
    assert opened == ["https://feeds.example.com/show.xml"]  # the redirect was never opened


def test_a_feed_on_a_private_address_is_refused_before_any_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _public_dns(monkeypatch, {"intranet.example": "10.0.0.5"})
    monkeypatch.setattr(net_public, "fetch", lambda *a, **k: pytest.fail("fetched"))
    with pytest.raises(net_guard.UnsafeUrlError):
        feeds.fetch_feed("http://intranet.example/feed.xml")
    with pytest.raises(net_guard.UnsafeUrlError):
        feeds.fetch_chapters("file:///C:/secret.json")


def test_an_oversized_feed_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    _public_dns(monkeypatch, {})
    monkeypatch.setattr(net_guard, "MAX_RESPONSE_BYTES", 10)
    monkeypatch.setattr(net_public, "fetch", lambda url, **_k: HttpReply(200, {}, b"x" * 11, url))
    with pytest.raises(net_guard.UnsafeUrlError, match="cap"):
        net_guard.get_public("https://feeds.example.com/big.xml", limit=10)


def test_health_check_reads_one_byte_and_reports_status(monkeypatch: pytest.MonkeyPatch) -> None:
    _public_dns(monkeypatch, {})
    asked: list[int] = []

    def _fetch(url: str, *, max_bytes: int, **_k: Any) -> HttpReply:
        asked.append(max_bytes)
        return HttpReply(200, {"Content-Type": "audio/mpeg"}, b"ab"[:max_bytes], url)

    monkeypatch.setattr(net_public, "fetch", _fetch)
    assert health.default_fetcher("https://cdn.example.com/a.mp3", 5) == (200, "audio/mpeg")
    assert asked == [2]

    def _gone(url: str, **_k: Any) -> HttpReply:
        raise urllib.error.HTTPError(url, 404, "Not Found", Message(), None)

    monkeypatch.setattr(net_public, "fetch", _gone)
    assert health.default_fetcher("https://cdn.example.com/a.mp3", 5)[0] == 404


def test_health_check_of_a_private_address_is_broken_not_fetched(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _public_dns(monkeypatch, {"nas.example": "192.168.1.2"})
    monkeypatch.setattr(net_public, "fetch", lambda *a, **k: pytest.fail("fetched"))
    with pytest.raises(net_guard.UnsafeUrlError):
        health.default_fetcher("http://nas.example/x", 5)
