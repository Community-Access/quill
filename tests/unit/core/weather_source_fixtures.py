"""Shared helpers for the keyless-source tests: recorded real responses (no live
network in any test) and a fake ``get`` that counts its calls."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from quill.core.weather._http import HttpResponse

FIXTURES = Path(__file__).parent / "fixtures" / "weather_sources"


def load_json(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def load_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


class FakeGet:
    """Answers each URL from a table of responses (or raises it), and counts."""

    def __init__(self, table: dict[str, Any]) -> None:
        self.table = table
        self.calls: list[str] = []

    def __call__(self, url: str, **_kwargs: Any) -> Any:
        self.calls.append(url)
        for prefix, answer in self.table.items():
            if url.startswith(prefix):
                if isinstance(answer, BaseException):
                    raise answer
                return answer
        raise AssertionError(f"unexpected request: {url}")


def response(body: bytes, **headers: str) -> HttpResponse:
    return HttpResponse(200, body, {k.lower().replace("_", "-"): v for k, v in headers.items()})
