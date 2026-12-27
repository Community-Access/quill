"""A local stand-in for an Audiobookshelf server, on 127.0.0.1, for the client tests.

The real client (:mod:`quill.core.audiobookshelf.client`) runs unchanged
against it over a real socket: urllib, the redirect handler, the timeouts and
the TLS context are all exercised. Bound to loopback only and torn down at the
end of each test.

The JSON is built from the official API documentation
(https://api.audiobookshelf.org and the ``audiobookshelf-api-docs`` source,
checked 2026-12-26): ``/login`` answering ``user.token`` and
``serverSettings.version``; ``/api/libraries`` answering ``{"libraries": []}``;
library items paged as ``results``/``total``/``limit``/``page``; search as
``book``/``podcast`` lists of ``{"libraryItem": ...}``; a play session with
``audioTracks`` (``startOffset``, ``duration``, ``contentUrl``) and
``chapters`` (``start``, ``end``, ``title``); session ``sync``/``close`` and
``PATCH /api/me/progress`` taking ``currentTime``/``duration``/``progress``/
``isFinished``. It has **not** been compared with a live server.

Hosts: tests that need a public-looking name (``abs.example.org``) map it to
127.0.0.1 with :func:`resolve_to_loopback`, so nothing leaves the machine.
"""

from __future__ import annotations

import datetime
import json
import socket
import ssl
import tempfile
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJ1c2VySWQiOiJ1c2VyMSJ9.c2lnbmF0dXJlLXNpZ25hdHVyZQ"
USER = "jeff"
PASSWORD = "correct horse"

LIB_BOOKS = "lib_books"
LIB_PODCASTS = "lib_pods"
BOOK_SINGLE = "li_middlemarch"
BOOK_MULTI = "li_odyssey"
PODCAST = "li_show"
EPISODE = "ep_1"


def _book(item_id: str, title: str, author: str, narrator: str, duration: float) -> dict:
    return {
        "id": item_id,
        "libraryId": LIB_BOOKS,
        "mediaType": "book",
        "media": {
            "metadata": {
                "title": title,
                "authorName": author,
                "narratorName": narrator,
                "seriesName": "",
                "description": f"About {title}.",
            },
            "duration": duration,
            "numTracks": 1,
            "numChapters": 3,
        },
    }


CHAPTERS = [
    {"id": 0, "start": 0, "end": 360.5, "title": "Prelude"},
    {"id": 1, "start": 360.5, "end": 4000, "title": "Chapter 2"},
    {"id": 2, "start": 4000, "end": 127200, "title": "Finale"},
]

BOOKS = [
    _book(BOOK_SINGLE, "Middlemarch", "George Eliot", "Juliet Stevenson", 127200.0),
    _book(BOOK_MULTI, "The Odyssey", "Homer, Emily Wilson", "Claire Danes", 900.0),
]


@dataclass
class Recorded:
    method: str
    path: str
    headers: dict[str, str]
    body: Any


@dataclass
class FakeAbs:
    """State and behaviour; tests change the fields to inject failures."""

    version: str = "2.17.2"
    token: str = TOKEN
    #: Answer every request with this status (a proxy's 502, say), when set.
    fail_status: int | None = None
    #: Answer /login with access + refresh tokens (2.26+) instead of user.token.
    modern_tokens: bool = False
    #: Answer /ping with an HTML page, like a web server that is not ABS.
    not_abs: bool = False
    #: Path prefix a reverse proxy adds (e.g. "/audiobookshelf").
    prefix: str = ""
    #: Sessions the server has forgotten (restart): sync answers 404.
    forget_sessions: bool = False
    #: Seconds to wait before answering (slow links).
    delay: float = 0.0
    #: The server's saved places: (item, episode) -> progress dict.
    progress: dict[tuple[str, str], dict] = field(default_factory=dict)
    requests: list[Recorded] = field(default_factory=list)
    patched: list[tuple[str, dict]] = field(default_factory=list)
    synced: list[tuple[str, dict]] = field(default_factory=list)
    closed: list[tuple[str, dict]] = field(default_factory=list)
    #: Custom routes: (method, path) -> callable(handler) returning (status, body).
    routes: dict[tuple[str, str], Callable[[Any], tuple[int, Any]]] = field(default_factory=dict)
    #: Answer /ping with a 301 to this address (a proxy's http-to-https upgrade).
    redirect_ping_to: str = ""
    port: int = 0

    # -- the API --------------------------------------------------------

    def answer(self, method: str, path: str, query: dict[str, str], body: Any, auth: str):
        if self.fail_status is not None:
            return self.fail_status, {"error": "failing"}
        if (method, path) in self.routes:
            return self.routes[(method, path)](body)
        if path == "/ping" and self.redirect_ping_to:
            return 301, {"__location__": self.redirect_ping_to}
        if path == "/ping":
            return (200, "<html>hello</html>") if self.not_abs else (200, {"success": True})
        if path == "/login" and method == "POST":
            if body.get("username") != USER or body.get("password") != PASSWORD:
                return 401, "Unauthorized"
            user: dict[str, Any] = {"id": "user1", "username": USER, "mediaProgress": []}
            if self.modern_tokens:
                user["accessToken"] = self.token
                user["refreshToken"] = "refresh-token-value-123456"
            else:
                user["token"] = self.token
            return 200, {
                "user": user,
                "userDefaultLibraryId": LIB_BOOKS,
                "serverSettings": {"version": self.version},
                "Source": "docker",
            }
        if path == "/auth/refresh" and method == "POST":
            return 200, {
                "user": {
                    "id": "user1",
                    "username": USER,
                    "accessToken": self.token,
                    "refreshToken": "refresh-token-value-789012",
                }
            }
        if auth != f"Bearer {self.token}" and query.get("token") != self.token:
            return 401, "Unauthorized"
        if path == "/api/authorize" and method == "POST":
            return 200, {
                "user": {"id": "user1", "username": USER},
                "serverSettings": {"version": self.version},
            }
        if path == "/api/libraries":
            return 200, {
                "libraries": [
                    {"id": LIB_BOOKS, "name": "Audiobooks", "mediaType": "book"},
                    {"id": LIB_PODCASTS, "name": "Podcasts", "mediaType": "podcast"},
                ]
            }
        if path == "/api/me":
            return 200, {
                "id": "user1",
                "username": USER,
                "mediaProgress": [
                    {"libraryItemId": k[0], "episodeId": k[1] or None, **v}
                    for k, v in self.progress.items()
                ],
            }
        if path == "/api/me/items-in-progress":
            ids = {k[0] for k in self.progress}
            return 200, {"libraryItems": [b for b in BOOKS if b["id"] in ids]}
        if path == f"/api/libraries/{LIB_BOOKS}/items":
            rows = list(BOOKS)
            key = "authorName" if "author" in query.get("sort", "") else "title"
            rows.sort(key=lambda b: b["media"]["metadata"][key], reverse=query.get("desc") == "1")
            limit, page = int(query.get("limit", "0")), int(query.get("page", "0"))
            chunk = rows[page * limit : (page + 1) * limit] if limit else rows
            return 200, {"results": chunk, "total": len(rows), "limit": limit, "page": page}
        if path == f"/api/libraries/{LIB_BOOKS}/search":
            q = query.get("q", "").lower()
            hits = [b for b in BOOKS if q in b["media"]["metadata"]["title"].lower()]
            return 200, {
                "book": [
                    {"libraryItem": b, "matchKey": "title", "matchText": b["id"]} for b in hits
                ],
                "authors": [],
                "series": [],
                "tags": [],
            }
        if path == f"/api/items/{BOOK_SINGLE}":
            item = json.loads(json.dumps(BOOKS[0]))
            item["media"]["chapters"] = CHAPTERS
            saved = self.progress.get((BOOK_SINGLE, ""))
            if saved:
                item["userMediaProgress"] = saved
            return 200, item
        if path == f"/api/items/{PODCAST}":
            return 200, {
                "id": PODCAST,
                "libraryId": LIB_PODCASTS,
                "mediaType": "podcast",
                "media": {
                    "metadata": {"title": "Blind Tech Talk", "author": "Host"},
                    "episodes": [
                        {
                            "id": EPISODE,
                            "title": "Episode One",
                            "publishedAt": 1772496000000,  # 3 March 2026
                            "audioFile": {"duration": 2520.0},
                        }
                    ],
                },
            }
        if path.startswith("/api/items/") and path.endswith("/play") and method == "POST":
            item_id = path.split("/")[3]
            saved = self.progress.get((item_id, ""), {})
            if item_id == BOOK_MULTI:
                tracks = [
                    {
                        "index": 1,
                        "startOffset": 0,
                        "duration": 400,
                        "title": "Part 1.mp3",
                        "contentUrl": f"{self.prefix}/api/items/{item_id}/file/1",
                        "mimeType": "audio/mpeg",
                    },
                    {
                        "index": 2,
                        "startOffset": 400,
                        "duration": 500,
                        "title": "Part 2.mp3",
                        "contentUrl": f"{self.prefix}/api/items/{item_id}/file/2",
                        "mimeType": "audio/mpeg",
                    },
                ]
                duration = 900.0
                chapters: list[dict] = []
            else:
                tracks = [
                    {
                        "index": 1,
                        "startOffset": 0,
                        "duration": 127200,
                        "title": "Middlemarch.m4b",
                        "contentUrl": f"/api/items/{item_id}/file/9",
                        "mimeType": "audio/mp4",
                    }
                ]
                duration = 127200.0
                chapters = CHAPTERS
            return 200, {
                "id": f"play_{item_id}",
                "libraryItemId": item_id,
                "episodeId": None,
                "displayTitle": "Title",
                "displayAuthor": "Author",
                "duration": duration,
                "currentTime": saved.get("currentTime", 0),
                "playMethod": 0,
                "audioTracks": tracks,
                "chapters": chapters,
            }
        if path.startswith("/api/session/") and method == "POST":
            _, _, _, session_id, verb = path.split("/")
            if self.forget_sessions:
                return 404, "Not Found"
            (self.synced if verb == "sync" else self.closed).append((session_id, body))
            return 200, {}
        if path.startswith("/api/me/progress/"):
            parts = path.split("/")[4:]
            key = (parts[0], parts[1] if len(parts) > 1 else "")
            if method == "PATCH":
                self.patched.append(("/".join(parts), body))
                self.progress[key] = {**body, "lastUpdate": 10**13}
                return 200, {}
            if key in self.progress:
                return 200, self.progress[key]
            return 404, "Not Found"
        return 404, "Not Found"


def _handler(fake: FakeAbs) -> type[BaseHTTPRequestHandler]:
    import time
    import urllib.parse

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args: object) -> None:
            return

        def _go(self, method: str) -> None:
            if fake.delay:
                time.sleep(fake.delay)
            parts = urllib.parse.urlsplit(self.path)
            path = urllib.parse.unquote(parts.path)
            if fake.prefix:
                if not path.startswith(fake.prefix + "/") and path != fake.prefix:
                    self._reply(404, "Not Found")
                    return
                path = path[len(fake.prefix) :] or "/"
            query = dict(urllib.parse.parse_qsl(parts.query))
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            body: Any = json.loads(raw) if raw else {}
            headers = {k.lower(): v for k, v in self.headers.items()}
            fake.requests.append(Recorded(method, self.path, headers, body))
            status, payload = fake.answer(
                method, path, query, body, headers.get("authorization", "")
            )
            self._reply(status, payload)

        def _reply(self, status: int, payload: Any) -> None:
            if isinstance(payload, (dict, list)):
                data, kind = json.dumps(payload).encode(), "application/json"
            else:
                data, kind = str(payload).encode(), "text/html"
            self.send_response(status)
            if isinstance(payload, dict) and "__location__" in payload:
                self.send_header("Location", payload["__location__"])
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self._go("GET")

        def do_POST(self) -> None:
            self._go("POST")

        def do_PATCH(self) -> None:
            self._go("PATCH")

    return Handler


def _serve(fake: FakeAbs, context: ssl.SSLContext | None = None) -> Iterator[FakeAbs]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _handler(fake))
    if context is not None:
        server.socket = context.wrap_socket(server.socket, server_side=True)
    fake.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield fake
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def abs_server() -> Iterator[FakeAbs]:
    """A plain-http fake on 127.0.0.1 (a LAN server, as far as the rules go)."""
    yield from _serve(FakeAbs())


def make_certificate(*names: str) -> tuple[str, str]:
    """A self-signed certificate and key (PEM) naming *names* and 127.0.0.1."""
    import ipaddress

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names[0])])
    now = datetime.datetime.now(datetime.UTC)
    alt: list[x509.GeneralName] = [x509.DNSName(n) for n in names]
    alt.append(x509.IPAddress(ipaddress.ip_address("127.0.0.1")))
    cert = (
        x509
        .CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=30))
        .add_extension(x509.SubjectAlternativeName(alt), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode()
    key_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    return cert_pem, key_pem


def server_context(cert_pem: str, key_pem: str) -> ssl.SSLContext:
    # The fake's side of the handshake. Lives in tests/, which the one-TLS-check
    # gate does not scan; it never verifies anyone.
    from quill.core.net import _STDLIB_CONTEXT_CLASS

    context = _STDLIB_CONTEXT_CLASS(ssl.PROTOCOL_TLS_SERVER)
    with tempfile.TemporaryDirectory() as folder:
        cert = Path(folder) / "c.pem"
        key = Path(folder) / "k.pem"
        cert.write_text(cert_pem)
        key.write_text(key_pem)
        context.load_cert_chain(str(cert), str(key))
    return context


@pytest.fixture
def abs_tls_server() -> Iterator[tuple[FakeAbs, str]]:
    """An HTTPS fake with a self-signed certificate for abs.example.org: (fake, cert PEM)."""
    cert_pem, key_pem = make_certificate("abs.example.org", "localhost")
    for fake in _serve(FakeAbs(), server_context(cert_pem, key_pem)):
        yield fake, cert_pem


def resolve_to_loopback(monkeypatch: pytest.MonkeyPatch, *names: str) -> None:
    """Make *names* resolve to 127.0.0.1 for this test, so a public-looking
    host name reaches the fake and nothing leaves the machine."""
    real = socket.getaddrinfo

    def fake_getaddrinfo(host: Any, port: Any, *args: Any, **kwargs: Any) -> Any:
        if isinstance(host, str) and host.lower() in {n.lower() for n in names}:
            return real("127.0.0.1", port, *args, **kwargs)
        return real(host, port, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
