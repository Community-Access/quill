from __future__ import annotations

import pytest

from quill.core.url_guard import host_matches, is_http_url, web_url


@pytest.mark.parametrize(
    "value",
    [
        "file://server/share/x.mp3",
        r"\\server\share\x.mp3",
        "javascript:alert(1)",
        "data:text/html,hi",
        "ftp://example.com/x",
        "http://",
        "http://user:pw@example.com/",
        "http://exa mple.com/",
        "http://[abc/",
        "http://example.com:notaport/",
        "http://example.com/\x00",
        "http://example.com/" + "a" * 5000,
        None,
        42,
        "",
    ],
)
def test_refused(value: object) -> None:
    assert web_url(value) == ""
    assert not is_http_url(value)


def test_accepted_and_https_only() -> None:
    assert web_url(" http://example.com/a.mp3 ") == "http://example.com/a.mp3"
    assert web_url("https://example.com/") == "https://example.com/"
    assert web_url("http://example.com/", https_only=True) == ""
    assert web_url("HTTPS://example.com/", https_only=True)


def test_host_matches() -> None:
    assert host_matches("https://www.iheart.com/live/x", "iheart.com")
    assert host_matches("https://iheart.com/", "iheart.com")
    assert not host_matches("https://evil-iheart.com/", "iheart.com")
    assert not host_matches("https://iheart.com.evil.net/", "iheart.com")
    assert not host_matches("http://[abc", "iheart.com")
