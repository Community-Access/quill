"""A stateful local stand-in for Auphonic's HTTP API, shared by every Auphonic test.

It replaces ``urllib.request.urlopen`` inside :mod:`quill.core.publish.auphonic`,
so the real client (``_request`` and its HTTPS-only rule, auth header, streaming
upload, error mapping) runs unchanged and no socket is ever opened. Nothing
here needs an account or a token.

State: a balance (``credits`` in hours; ``None`` leaves the field out of
``user.json``, which is how a missing balance is told from zero), presets, the
productions created so far, every request made (``requests``), and error
injection (:meth:`fail`). A production is refused when it is started with
less than three minutes of credit, like the real minimum -- the refusal's
status (402) and wording are UNVERIFIED guesses (Auphonic's public pages do
not document them); the tests assert behaviour, not the exact status.

Field names follow the client's own parsing (``data``, ``uuid``, ``status``,
``status_string``, ``output_files``, ``credits``, ``preset_name``); extend
this module, never a private copy, when a PR needs another endpoint.
"""

from __future__ import annotations

import io
import json
import re
import urllib.error
from dataclasses import dataclass, field
from typing import Any

import pytest

from quill.core.publish import auphonic

DONE = 3
MINIMUM_HOURS = 180 / 3600


@dataclass(slots=True)
class Request:
    method: str
    url: str
    body: bytes | None
    auth: str

    @property
    def path(self) -> str:
        return self.url.removeprefix(auphonic.API_BASE)

    def json(self) -> Any:
        return json.loads(self.body or b"null")


class _Reply:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload
        self.headers = {"Content-Length": str(len(payload))}

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            size = len(self._payload)
        chunk, self._payload = self._payload[:size], self._payload[size:]
        return chunk

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


@dataclass(slots=True)
class Production:
    uuid: str
    body: dict[str, Any]
    uploads: list[str] = field(default_factory=list)
    started: bool = False
    polls: int = 0


@dataclass(slots=True)
class FakeAuphonic:
    credits: float | None = 10.0
    username: str = "fake-user"
    presets: list[tuple[str, str]] = field(default_factory=list)
    productions: dict[str, Production] = field(default_factory=dict)
    requests: list[Request] = field(default_factory=list)
    #: Polls a started production stays "Audio Processing" before Done.
    processing_polls: int = 0
    #: ``(method, path regex)`` -> list of (status, message | raw body) used once each.
    failures: list[tuple[str, str, int, str]] = field(default_factory=list)
    #: Paths answered with text that is not JSON.
    malformed: set[str] = field(default_factory=set)
    _count: int = 0

    # -- test controls -------------------------------------------------------------

    def fail(self, method: str, pattern: str, status: int, message: str) -> None:
        """Answer the next matching request with an HTTP error carrying *message*."""
        self.failures.append((method, pattern, status, message))

    def posts(self, suffix: str = "") -> list[Request]:
        return [r for r in self.requests if r.method == "POST" and r.path.endswith(suffix)]

    def install(self, monkeypatch: pytest.MonkeyPatch) -> FakeAuphonic:
        monkeypatch.setattr(auphonic.urllib.request, "urlopen", self._urlopen)
        return self

    # -- the wire ------------------------------------------------------------------

    def _urlopen(self, request: Any, **_kwargs: Any) -> _Reply:
        data = request.data
        if data is not None and not isinstance(data, bytes):
            data = b"".join(iter(lambda: data.read(4096), b""))
        seen = Request(
            request.get_method(), request.full_url, data, request.get_header("Authorization", "")
        )
        self.requests.append(seen)
        path = seen.path
        for index, (method, pattern, status, message) in enumerate(self.failures):
            if method == seen.method and re.search(pattern, path):
                del self.failures[index]
                raise urllib.error.HTTPError(
                    seen.url,
                    status,
                    "error",
                    {},  # type: ignore[arg-type]
                    io.BytesIO(json.dumps({"error_message": message}).encode()),
                )
        if seen.method == "GET" and seen.url.startswith("https://auphonic.com/download/"):
            return _Reply(b"fake-audio-bytes")
        if any(re.search(pattern, path) for pattern in self.malformed):
            return _Reply(b"<html>not json</html>")
        return _Reply(json.dumps(self._route(seen)).encode())

    def _route(self, req: Request) -> dict[str, Any]:
        path = req.path
        if path == "/user.json":
            user: dict[str, Any] = {"username": self.username}
            if self.credits is not None:
                user["credits"] = self.credits
            return {"data": user}
        if path == "/presets.json":
            return {"data": [{"uuid": u, "preset_name": n} for u, n in self.presets]}
        if path == "/productions.json" and req.method == "POST":
            self._count += 1
            uuid = f"Fake{self._count}"
            self.productions[uuid] = Production(uuid, req.json())
            return {"data": {"uuid": uuid}}
        match = re.fullmatch(r"/production/(\w+)/(upload|start)\.json", path)
        if match:
            production = self.productions[match.group(1)]
            if match.group(2) == "upload":
                names = re.findall(rb'name="([^"]+)"; filename=', req.body or b"")
                production.uploads += [n.decode() for n in names]
            else:
                if self.credits is not None and self.credits < MINIMUM_HOURS:
                    raise urllib.error.HTTPError(
                        req.url,
                        402,
                        "Payment Required",
                        {},  # type: ignore[arg-type]
                        io.BytesIO(b'{"error_message": "Not enough credits."}'),
                    )
                production.started = True
            return {"data": {}}
        match = re.fullmatch(r"/production/(\w+)\.json", path)
        if match:
            production = self.productions[match.group(1)]
            production.polls += 1
            done = production.polls > self.processing_polls
            return {
                "data": {
                    "status": DONE if done else 4,
                    "status_string": "Done" if done else "Audio Processing",
                    "output_files": [
                        {
                            "format": "mp3",
                            "ending": "mp3",
                            "filename": f"{production.uuid}.mp3",
                            "download_url": f"https://auphonic.com/download/{production.uuid}.mp3",
                        }
                    ]
                    if done
                    else [],
                }
            }
        return {}


@pytest.fixture()
def auphonic_fake(monkeypatch: pytest.MonkeyPatch) -> FakeAuphonic:
    """A fresh fake wired in place of the network; see the module docstring."""
    return FakeAuphonic().install(monkeypatch)
