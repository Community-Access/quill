"""SafeRedirectHandler: credentials stay on their origin (fix family: redirects, #3845)."""

from __future__ import annotations

import http.server
import threading
import urllib.error
import urllib.request

import pytest

from quill.core.net_redirects import SafeRedirectHandler, same_origin


def _request(url: str, *, data: bytes | None = None) -> urllib.request.Request:
    req = urllib.request.Request(url, data=data)
    req.add_header("Authorization", "Bearer secret")
    req.add_unredirected_header("X-Api-Key", "k")
    req.add_header("Accept", "application/json")
    return req


def _follow(req, target, code=302):
    return SafeRedirectHandler().redirect_request(req, None, code, "Found", {}, target)


def test_same_origin_redirect_keeps_the_credential() -> None:
    follow = _follow(_request("https://api.example.com/a"), "/b")
    assert follow is not None
    assert follow.get_header("Authorization") == "Bearer secret"


def test_cross_host_redirect_drops_every_credential_header() -> None:
    follow = _follow(_request("https://api.example.com/a"), "https://cdn.example.net/file")
    assert follow is not None
    assert follow.get_header("Authorization") is None
    assert follow.get_header("X-api-key") is None
    assert follow.get_header("Accept") == "application/json"


def test_port_change_counts_as_another_origin() -> None:
    assert not same_origin("https://a.example/x", "https://a.example:8443/x")
    follow = _follow(_request("https://a.example/x"), "https://a.example:8443/x")
    assert follow is not None and follow.get_header("Authorization") is None


def test_https_to_http_is_refused() -> None:
    with pytest.raises(urllib.error.HTTPError, match="https to http"):
        _follow(_request("https://api.example.com/a"), "http://api.example.com/a")


@pytest.mark.parametrize(
    "target", ["file:///C:/secret.txt", "ftp://example.com/x", "data:text/plain,x"]
)
def test_non_http_schemes_are_refused(target: str) -> None:
    with pytest.raises(urllib.error.HTTPError):
        _follow(_request("https://api.example.com/a"), target)


def test_a_body_is_not_replayed_to_another_host() -> None:
    req = _request("https://api.example.com/a", data=b'{"key": "secret"}')
    with pytest.raises(urllib.error.HTTPError, match="request body"):
        _follow(req, "https://evil.example/collect", code=307)


def test_real_redirect_loop_ends(tmp_path) -> None:
    class _Loop(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            self.send_response(302)
            self.send_header("Location", "/again")
            self.end_headers()

        def log_message(self, *args) -> None:
            return None

    server = http.server.HTTPServer(("127.0.0.1", 0), _Loop)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        opener = urllib.request.build_opener(SafeRedirectHandler())
        with pytest.raises(urllib.error.HTTPError):
            opener.open(f"http://127.0.0.1:{server.server_address[1]}/", timeout=5)
    finally:
        server.shutdown()
        server.server_close()
