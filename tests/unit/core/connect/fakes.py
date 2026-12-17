"""Fakes for the Perspective Connect tests: no request leaves the process."""

from __future__ import annotations

import json
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from quill.core.auth.flows import AuthRedirect
from quill.core.connect import ConnectApp


class MemorySecrets:
    """A SecretsManager backend kept in a dict."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def load(self, cred_name: str) -> str:
        return self.values.get(cred_name, "")

    def save(self, cred_name: str, value: str) -> None:
        self.values[cred_name] = value

    def delete(self, cred_name: str) -> bool:
        return self.values.pop(cred_name, None) is not None


class FakeResponse:
    def __init__(
        self, status: int, body: bytes = b"", headers: Mapping[str, str] | None = None
    ) -> None:
        self.status = status
        self._body = body
        self._at = 0
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.closed = False

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            size = len(self._body) - self._at
        chunk = self._body[self._at : self._at + size]
        self._at += len(chunk)
        return chunk

    def close(self) -> None:
        self.closed = True


def json_response(status: int, payload: Any) -> FakeResponse:
    return FakeResponse(status, json.dumps(payload).encode(), {"Content-Type": "application/json"})


@dataclass
class Sent:
    method: str
    url: str
    headers: dict[str, str]
    body: bytes | None

    @property
    def json(self) -> Any:
        return json.loads(self.body or b"{}")

    def header(self, name: str) -> str | None:
        return next((v for k, v in self.headers.items() if k.lower() == name.lower()), None)


@dataclass
class FakeTransport:
    """Answers each request with ``route(sent) -> FakeResponse``; records them all."""

    route: Callable[[Sent], FakeResponse]
    sent: list[Sent] = field(default_factory=list)

    def __call__(self, request: urllib.request.Request, timeout: float) -> FakeResponse:
        data = request.data if isinstance(request.data, bytes) else None
        headers = dict(request.header_items())
        sent = Sent(request.get_method(), request.full_url, headers, data)
        self.sent.append(sent)
        return self.route(sent)


class FakeTokens:
    """A TokenSource: ``tok-1``, then ``tok-2`` after a forced refresh."""

    def __init__(self) -> None:
        self.refreshes = 0

    def access_token(self) -> str:
        return f"tok-{self.refreshes + 1}"

    def force_refresh(self) -> str:
        self.refreshes += 1
        return self.access_token()


class FakePoster:
    """The token endpoint: records every form and answers from *answers*."""

    def __init__(self, *answers: dict[str, Any]) -> None:
        self.answers = list(answers)
        self.calls: list[tuple[str, dict[str, str]]] = []

    def __call__(self, url: str, fields: dict[str, str]) -> dict[str, Any]:
        self.calls.append((url, dict(fields)))
        return self.answers.pop(0) if self.answers else {}


class FakeWaiter:
    """A redirect receiver that 'receives' whatever the test chose."""

    def __init__(self, app: ConnectApp, state: str, *, code: str = "the-code", state_back=None):
        self.app = app
        self.state = state
        self.redirect_uri = app.redirect_uri
        self.code = code
        self.state_back = state if state_back is None else state_back
        self.closed = False

    def wait(self, timeout: float, cancelled: Callable[[], bool]) -> AuthRedirect | None:
        if cancelled():
            return None
        return AuthRedirect(code=self.code, state=self.state_back)

    def close(self) -> None:
        self.closed = True
