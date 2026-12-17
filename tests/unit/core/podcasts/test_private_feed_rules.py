"""Private feeds, item 12 of podcastfix.md: a password never travels in clear
text and never reaches another host, on every path a private feed takes.

There is no private feed in the Downcast library to check live, so these use
fakes, one test per path: the feed read (and chapters and transcripts, which
share its opener), the episode download, and streaming, which hands the
player an address with the sign-in in it.
"""

from __future__ import annotations

import urllib.parse
import urllib.request
from email.message import Message
from unittest.mock import Mock

import pytest

from quill.core import net_public
from quill.core.podcasts import feed_auth
from quill.core.podcasts.models import PodcastShow

_FEED = "https://feeds.example.com/private.rss"


def _show() -> PodcastShow:
    return PodcastShow(id="s1", title="Members", feed_url=_FEED, feed_username="member")


def _redirect(old: str, new: str, *, auth: bool = True) -> urllib.request.Request | None:
    request = urllib.request.Request(old)
    if auth:
        request.add_header("Authorization", "Basic c2VjcmV0")
    handler = feed_auth._AuthStrippingRedirectHandler()
    return handler.redirect_request(request, None, 302, "Found", Message(), new)


def _auth(request: urllib.request.Request | None) -> str | None:
    assert request is not None
    headers = {k.lower(): v for k, v in request.header_items()}
    return headers.get("authorization")


# -- the feed read (and chapters and transcripts, through the same opener) ------------ #


def test_a_feed_moving_to_another_host_leaves_the_password_behind() -> None:
    assert _auth(_redirect(_FEED, "https://cdn.example.net/private.rss")) is None


def test_a_feed_moving_from_https_to_http_on_its_own_host_leaves_it_behind() -> None:
    # Same host, but a different scheme is a different origin: Basic auth
    # would cross the network in clear text.
    assert _auth(_redirect(_FEED, "http://feeds.example.com/private.rss")) is None


def test_a_feed_moving_within_its_own_origin_keeps_the_sign_in() -> None:
    assert _auth(_redirect(_FEED, "https://feeds.example.com/v2/private.rss")) == ("Basic c2VjcmV0")


def test_a_different_port_is_a_different_origin() -> None:
    assert _auth(_redirect(_FEED, "https://feeds.example.com:8443/private.rss")) is None


# -- what is attached in the first place --------------------------------------------- #


@pytest.mark.parametrize(
    "url",
    [
        "https://cdn.example.net/ep1.mp3",  # the episode on a CDN
        "http://feeds.example.com/ep1.mp3",  # the feed's host, in clear text
        "https://media.feeds.example.com/ep1.mp3",  # a subdomain is another host
        "https://chapters.example.org/ep1.json",  # chapters elsewhere
    ],
)
def test_no_sign_in_is_attached_off_the_feeds_own_secure_host(
    monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    monkeypatch.setattr(feed_auth, "load_feed_password", lambda _sid: "pw")
    assert feed_auth.auth_header_for_url(_show(), url) == ""
    # Streaming hands the player a plain address: no user name, no password.
    assert feed_auth.url_with_auth(_show(), url) == url


def test_the_feeds_own_host_gets_it_for_downloads_and_streaming(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(feed_auth, "load_feed_password", lambda _sid: "pw")
    url = "https://feeds.example.com/ep1.mp3"
    assert feed_auth.auth_header_for_url(_show(), url).startswith("Basic ")
    assert feed_auth.url_with_auth(_show(), url) == "https://member:pw@feeds.example.com/ep1.mp3"


# -- the episode download --------------------------------------------------------------- #


def _hop(location: str) -> Exception:
    import urllib.error

    headers = Message()
    headers["Location"] = location
    return urllib.error.HTTPError("https://feeds.example.com/ep1.mp3", 302, "Found", headers, None)


def test_a_private_episode_moving_to_http_is_refused_before_anything_is_sent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opened: list[urllib.request.Request] = []

    def fake_open(request: urllib.request.Request, *, timeout: float) -> object:
        opened.append(request)
        raise _hop("http://feeds.example.com/ep1.mp3")

    monkeypatch.setattr(net_public, "open_public_once", fake_open)
    monkeypatch.setattr(net_public, "check_url", lambda url: urllib.parse.urlsplit(url))
    request = urllib.request.Request(
        "https://feeds.example.com/ep1.mp3", headers={"Authorization": "Basic c2VjcmV0"}
    )
    with pytest.raises(net_public.RefusedAddress, match="unencrypted"):
        feed_auth.urlopen_auth_safe(request, timeout=5, enclosure=True)
    assert len(opened) == 1  # the http address was never opened


def test_a_private_episode_moving_to_a_cdn_goes_without_the_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opened: list[urllib.request.Request] = []
    answer = Mock()

    def fake_open(request: urllib.request.Request, *, timeout: float) -> object:
        opened.append(request)
        if len(opened) == 1:
            raise _hop("https://cdn.example.net/ep1.mp3?sig=abc")
        return answer

    monkeypatch.setattr(net_public, "open_public_once", fake_open)
    monkeypatch.setattr(net_public, "check_url", lambda url: urllib.parse.urlsplit(url))
    request = urllib.request.Request(
        "https://feeds.example.com/ep1.mp3",
        headers={"Authorization": "Basic c2VjcmV0", "Range": "bytes=0-1"},
    )
    assert feed_auth.urlopen_auth_safe(request, timeout=5, enclosure=True) is answer
    second = {k.lower(): v for k, v in opened[1].header_items()}
    assert "authorization" not in second
    assert second["range"] == "bytes=0-1"
