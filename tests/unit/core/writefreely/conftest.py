"""A fake WriteFreely instance on 127.0.0.1, so no test reaches the internet.

It speaks the parts of the Write.as API QUILL uses, records every request, and
lets a test make any route answer with any status.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

import quill.core.publishing as publishing
from quill.core import paths
from tests.unit.core.writefreely.writefreely_fake import PASSWORD, TOKEN


@dataclass
class Seen:
    method: str
    path: str
    headers: dict[str, str]
    body: Any


@dataclass
class FakeWriteFreely:
    url: str = ""
    requests: list[Seen] = field(default_factory=list)
    #: ``"METHOD /path"`` -> (status, payload) to answer instead of the default.
    overrides: dict[str, tuple[int, Any]] = field(default_factory=dict)
    blogs: list[dict[str, Any]] = field(
        default_factory=lambda: [
            {"alias": "matt", "title": "Matt's Notes", "url": "URL/matt/"},
            {"alias": "work", "title": "Work Log", "url": "URL/work/"},
        ]
    )

    def answer(self, method: str, path: str, body: Any, headers: dict[str, str]) -> tuple[int, Any]:
        key = f"{method} {path}"
        if key in self.overrides:
            return self.overrides[key]
        authorised = headers.get("Authorization") == f"Token {TOKEN}"
        if key == "POST /api/auth/login":
            if body == {"alias": "matt", "pass": PASSWORD}:
                return 200, {"code": 200, "data": {"access_token": TOKEN, "user": {}}}
            return 401, {"code": 401, "error_msg": "Incorrect password."}
        if not authorised:
            return 401, {"code": 401, "error_msg": "Unauthorized."}
        if key == "GET /api/me/collections":
            return 200, {
                "code": 200,
                "data": [
                    {**blog, "url": blog["url"].replace("URL", self.url)} for blog in self.blogs
                ],
            }
        if key == "DELETE /api/auth/me":
            return 204, None
        if method == "POST" and path == "/api/posts":
            return 201, {
                "code": 201,
                "data": {"id": "rf3t35fkax0aw", "slug": None, "title": body.get("title", "")},
            }
        if method == "POST" and path.startswith("/api/collections/") and path.endswith("/posts"):
            alias = path.split("/")[3]
            blog = next((b for b in self.blogs if b["alias"] == alias), None)
            if blog is None:
                return 404, {"code": 404, "error_msg": "Collection doesn't exist."}
            return 201, {
                "code": 201,
                "data": {
                    "id": "abc123",
                    "slug": "my-first-post",
                    "title": body.get("title", ""),
                    "collection": {**blog, "url": blog["url"].replace("URL", self.url)},
                },
            }
        return 404, {"code": 404, "error_msg": "Not found."}


@pytest.fixture
def fake_instance() -> Iterator[FakeWriteFreely]:
    fake = FakeWriteFreely()

    class Handler(BaseHTTPRequestHandler):
        def _serve(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            body = json.loads(raw) if raw else None
            headers = dict(self.headers.items())
            fake.requests.append(Seen(self.command, self.path, headers, body))
            status, payload = fake.answer(self.command, self.path, body, headers)
            data = b"" if payload is None else json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if data:
                self.wfile.write(data)

        do_GET = do_POST = do_DELETE = _serve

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


@pytest.fixture
def secret_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """An isolated data folder, and a dict standing in for Credential Manager."""
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setattr(paths, "_DEV_BUILD", True)
    monkeypatch.setattr(paths.Path, "home", classmethod(lambda cls: fake_home))
    monkeypatch.setenv("QUILL_DATA_DIR", str(fake_home / "quill-data"))
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("QUILL_PORTABLE_ROOT", raising=False)
    vault: dict[str, str] = {}

    def _save(connection_id: str, secret: str) -> bool:
        vault[connection_id] = secret
        return True

    monkeypatch.setattr(publishing, "_save_secret_with_credential_manager", _save)
    monkeypatch.setattr(
        publishing, "_load_secret_from_credential_manager", lambda cid: vault.get(cid, "")
    )
    monkeypatch.setattr(
        publishing, "_delete_secret_from_credential_manager", lambda cid: vault.pop(cid, None)
    )
    return vault
