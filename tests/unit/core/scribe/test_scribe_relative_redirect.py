"""A relative download redirect resolves against the API address (#3687)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.scribe.client import ScribeClient
from quill.core.scribe.errors import ScribeError
from tests.unit.core.scribe.fake_scribe import FakeResponse

BASE = "https://scribe.example"


class _Tokens:
    def access_token(self) -> str:
        return "t"

    def force_refresh(self) -> str:
        return "t"


def _client(replies: dict[str, FakeResponse], asked: list[str]) -> ScribeClient:
    def transport(request: Any, _timeout: float) -> FakeResponse:
        asked.append(request.full_url)
        return replies[request.full_url]

    return ScribeClient(_Tokens(), base_url=BASE, transport=transport)


def test_relative_location_is_joined_to_the_redirecting_url(tmp_path: Path) -> None:
    api = f"{BASE}/api/documents/d1/outputs/pdf/download"
    asked: list[str] = []
    client = _client(
        {
            api: FakeResponse(302, b"", {"Location": "../files/d1.pdf"}),
            f"{BASE}/api/documents/d1/outputs/files/d1.pdf": FakeResponse(200, b"%PDF-1.4 x"),
        },
        asked,
    )
    saved = client.download("d1", "pdf", tmp_path, stem="doc")
    assert asked[-1] == f"{BASE}/api/documents/d1/outputs/files/d1.pdf"
    assert saved.read_bytes() == b"%PDF-1.4 x"


def test_redirect_without_location_is_refused(tmp_path: Path) -> None:
    api = f"{BASE}/api/documents/d1/outputs/pdf/download"
    client = _client({api: FakeResponse(302, b"", {})}, [])
    with pytest.raises(ScribeError):
        client.download("d1", "pdf", tmp_path, stem="doc")


def test_a_second_hop_is_not_saved_as_the_file(tmp_path: Path) -> None:
    api = f"{BASE}/api/documents/d1/outputs/pdf/download"
    store = "https://storage.example/d1.pdf"
    client = _client(
        {
            api: FakeResponse(302, b"", {"Location": store}),
            store: FakeResponse(301, b"<html>moved</html>", {"Location": "https://x.example/"}),
        },
        [],
    )
    with pytest.raises(ScribeError):
        client.download("d1", "pdf", tmp_path, stem="doc")
    assert not list(tmp_path.glob("doc*"))
