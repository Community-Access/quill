"""A credential-bearing request stays on its host and on https (family #3845)."""

from __future__ import annotations

import urllib.request

import pytest

from quill.core.ai import oauth_poster
from quill.core.safe_redirect import CREDENTIAL_HEADERS, keep_credentials_here


def test_oauth_poster_refuses_plain_http_off_host() -> None:
    request = urllib.request.Request("http://example.com/token", data=b"a=b")
    with pytest.raises(ValueError):
        oauth_poster._real_opener(request)  # noqa: SLF001


def test_keep_credentials_moves_every_credential_header() -> None:
    request = urllib.request.Request(
        "https://example.com/",
        headers={"Authorization": "Bearer x", "X-Auth-Key": "k", "Cookie": "c"},
    )
    keep_credentials_here(request)
    assert not [h for h in request.headers if h.lower() in CREDENTIAL_HEADERS]
    assert request.get_header("Authorization") == "Bearer x"


def test_webdav_refuses_a_plain_http_base() -> None:
    from types import SimpleNamespace

    from quill.io.remote_transport import RemoteTransportError
    from quill.io.webdav_transport import WebDavTransport

    def site(base: str) -> SimpleNamespace:
        return SimpleNamespace(host="example.com", port=443, extra={"webdav_base": base})

    with pytest.raises(RemoteTransportError):
        WebDavTransport._build_base_url(site("http://example.com/dav"))  # type: ignore[arg-type]  # noqa: SLF001
    assert (
        WebDavTransport._build_base_url(site("https://example.com/dav"))  # type: ignore[arg-type]  # noqa: SLF001
        == "https://example.com/dav"
    )
    assert WebDavTransport._build_base_url(site("http://localhost:8080/dav")).startswith(  # type: ignore[arg-type]  # noqa: SLF001
        "http://localhost"
    )
