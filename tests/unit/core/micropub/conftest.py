"""A fake Micropub site on 127.0.0.1, so no test reaches the internet.

It serves a home page that names its endpoints (in ``Link`` headers, in the
HTML, or through an IndieAuth metadata document), a Micropub endpoint with
``q=config`` and ``q=source``, and a token endpoint; it records every request
and lets a test make any route answer with any status.
"""

from __future__ import annotations

import json
import threading
import urllib.parse
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

from tests.unit.core.writefreely.conftest import secret_store  # noqa: F401 - a shared fixture

TOKEN = "mp-token-0123456789abcdef"


@dataclass
class Seen:
    method: str
    path: str
    query: dict[str, str]
    headers: dict[str, str]
    body: Any


@dataclass
class FakeMicropub:
    url: str = ""
    requests: list[Seen] = field(default_factory=list)
    #: ``"METHOD /path"`` -> (status, payload) to answer instead of the default.
    overrides: dict[str, tuple[int, Any]] = field(default_factory=dict)
    #: Where the home page names its endpoints: "headers", "html" or "metadata".
    discovery: str = "html"
    destinations: list[dict[str, str]] = field(
        default_factory=lambda: [
            {"uid": "https://matt.micro.blog/", "name": "matt.micro.blog"},
            {"uid": "https://work.example/", "name": "Work Log"},
        ]
    )
    post_statuses: list[str] | None = field(default_factory=lambda: ["published", "draft"])
    #: What q=source says a just-made draft's status is.
    source_status: str = "draft"
    location: str = "/posts/1"

    def home(self) -> tuple[int, dict[str, str], bytes]:
        if self.discovery == "headers":
            links = (
                '</micropub>; rel="micropub", '
                '</auth>; rel="authorization_endpoint", <'
                + self.url
                + '/token>; rel="token_endpoint"'
            )
            return 200, {"Link": links, "Content-Type": "text/html"}, b"<p>No links here.</p>"
        if self.discovery == "metadata":
            page = (
                '<html><head><link rel="micropub" href="/micropub">'
                '<link rel="indieauth-metadata" href="/meta"></head></html>'
            )
            return 200, {"Content-Type": "text/html"}, page.encode()
        if self.discovery == "none":
            return 200, {"Content-Type": "text/html"}, b"<html><body>Hi</body></html>"
        page = (
            "<!doctype html><html><head><title>Me</title>"
            '<link rel="micropub" href="/micropub">'
            '<link rel="authorization_endpoint" href="/auth">'
            '<link rel="token_endpoint" href="/token"></head><body></body></html>'
        )
        return 200, {"Content-Type": "text/html; charset=utf-8"}, page.encode()

    def answer(self, seen: Seen) -> tuple[int, dict[str, str], Any]:
        key = f"{seen.method} {seen.path}"
        if key in self.overrides:
            status, payload = self.overrides[key]
            return status, {}, payload
        if key == "GET /":
            status, headers, page = self.home()
            return status, headers, page
        if key == "GET /meta":
            return (
                200,
                {},
                {
                    "issuer": self.url + "/",
                    "authorization_endpoint": self.url + "/auth",
                    "token_endpoint": self.url + "/token",
                },
            )
        if key == "POST /token":
            if seen.body.get("code") == "the-code" and seen.body.get("code_verifier"):
                return 200, {}, {"access_token": TOKEN, "me": self.url + "/", "scope": "create"}
            return 400, {}, {"error": "invalid_grant"}
        if seen.headers.get("Authorization") != f"Bearer {TOKEN}":
            return 401, {}, {"error": "unauthorized"}
        if key == "GET /micropub" and seen.query.get("q") == "config":
            config: dict[str, Any] = {
                "media-endpoint": self.url + "/media",
                "destination": self.destinations,
            }
            if self.post_statuses is not None:
                config["post-status"] = self.post_statuses
            return 200, {}, config
        if key == "GET /micropub" and seen.query.get("q") == "source":
            return 200, {}, {"properties": {"post-status": [self.source_status]}}
        if key == "POST /micropub":
            return 201, {"Location": self.location}, None
        return 404, {}, {"error": "not_found"}


@pytest.fixture
def fake_site() -> Iterator[FakeMicropub]:
    fake = FakeMicropub()

    class Handler(BaseHTTPRequestHandler):
        def _serve(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            kind = self.headers.get("Content-Type") or ""
            if "x-www-form-urlencoded" in kind:
                body: Any = dict(urllib.parse.parse_qsl(raw.decode()))
            else:
                body = json.loads(raw) if raw else None
            parts = urllib.parse.urlparse(self.path)
            seen = Seen(
                self.command,
                parts.path,
                dict(urllib.parse.parse_qsl(parts.query)),
                dict(self.headers.items()),
                body,
            )
            fake.requests.append(seen)
            status, headers, payload = fake.answer(seen)
            if isinstance(payload, bytes):
                data = payload
            else:
                data = b"" if payload is None else json.dumps(payload).encode()
            self.send_response(status)
            headers.setdefault("Content-Type", "application/json")
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if data:
                self.wfile.write(data)

        do_GET = do_POST = _serve

        def log_message(self, *_args: Any) -> None:  # keep the test output quiet
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    fake.url = f"http://127.0.0.1:{server.server_address[1]}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield fake
    finally:
        server.shutdown()
        server.server_close()
