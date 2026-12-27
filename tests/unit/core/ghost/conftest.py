"""A fake Ghost site on 127.0.0.1, so no test reaches the internet.

It answers the Admin API routes QUILL uses, checks each request's token the way
Ghost does (HS256 with the hex-decoded secret, ``aud`` ``/admin/``, at most five
minutes), records every request, and lets a test make any route answer with any
status.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import threading
import time
import urllib.parse
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

from tests.unit.core.writefreely.conftest import secret_store  # noqa: F401 - a shared fixture

KEY_ID = "6489a3d5c1e2f40001a1b2c3"
KEY_SECRET = "0123456789abcdef" * 4
KEY = f"{KEY_ID}:{KEY_SECRET}"


def _unb64(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def token_is_valid(token: str) -> bool:
    """Ghost's own check, written separately from QUILL's signer."""
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
        header = json.loads(_unb64(header_b64))
        payload = json.loads(_unb64(payload_b64))
    except ValueError:
        return False
    expected = hmac.new(
        bytes.fromhex(KEY_SECRET), f"{header_b64}.{payload_b64}".encode(), hashlib.sha256
    ).digest()
    now = int(time.time())
    return (
        header == {"alg": "HS256", "kid": KEY_ID, "typ": "JWT"}
        and hmac.compare_digest(expected, _unb64(signature_b64))
        and payload.get("aud") == "/admin/"
        and payload["iat"] - 60 <= now <= payload["exp"]
        and payload["exp"] - payload["iat"] <= 300
    )


@dataclass
class Seen:
    method: str
    path: str
    query: dict[str, str]
    headers: dict[str, str]
    body: Any


@dataclass
class FakeGhost:
    url: str = ""
    requests: list[Seen] = field(default_factory=list)
    overrides: dict[str, tuple[int, Any]] = field(default_factory=dict)

    def answer(self, seen: Seen) -> tuple[int, Any]:
        key = f"{seen.method} {seen.path}"
        if key in self.overrides:
            return self.overrides[key]
        if key == "GET /ghost/api/admin/site/":
            return 200, {"site": {"title": "Matt's Ghost", "url": self.url + "/", "version": "6.0"}}
        auth = seen.headers.get("Authorization", "")
        if not auth.startswith("Ghost ") or not token_is_valid(auth.removeprefix("Ghost ")):
            return 401, {"errors": [{"message": "Invalid token", "type": "UnauthorizedError"}]}
        if key == "GET /ghost/api/admin/posts/":
            return 200, {"posts": [{"id": "1"}], "meta": {}}
        if key == "POST /ghost/api/admin/posts/":
            post = seen.body["posts"][0]
            return 201, {
                "posts": [
                    {
                        "id": "65a1b2c3d4e5f60001234567",
                        "title": post["title"],
                        "status": post["status"],
                        "url": self.url + "/my-post/"
                        if post["status"] == "published"
                        else self.url + "/p/0e1f-uuid/",
                    }
                ]
            }
        return 404, {"errors": [{"message": "Resource not found", "type": "NotFoundError"}]}


@pytest.fixture
def fake_ghost() -> Iterator[FakeGhost]:
    fake = FakeGhost()

    class Handler(BaseHTTPRequestHandler):
        def _serve(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            parts = urllib.parse.urlparse(self.path)
            seen = Seen(
                self.command,
                parts.path,
                dict(urllib.parse.parse_qsl(parts.query)),
                dict(self.headers.items()),
                json.loads(raw) if raw else None,
            )
            fake.requests.append(seen)
            status, payload = fake.answer(seen)
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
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
