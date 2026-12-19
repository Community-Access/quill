"""Unit tests for the WebDAV transport's PROPFIND parser (issue #156)."""

from __future__ import annotations

import base64
from io import BytesIO

import pytest

from quill.core.remote_sites import RemoteSite
from quill.io import webdav_transport
from quill.io.remote_transport import RemoteTransportError


def test_parse_propfind_extracts_files_and_dirs() -> None:
    body = b"""<?xml version='1.0' encoding='utf-8'?>
<d:multistatus xmlns:d='DAV:'>
  <d:response>
    <d:href>/dav/</d:href>
    <d:propstat>
      <d:prop>
        <d:resourcetype><d:collection/></d:resourcetype>
        <d:getcontentlength>0</d:getcontentlength>
        <d:getlastmodified>Tue, 02 Jan 2024 03:04:05 GMT</d:getlastmodified>
      </d:prop>
      <d:status>HTTP/1.1 200 OK</d:status>
    </d:propstat>
  </d:response>
  <d:response>
    <d:href>/dav/notes.md</d:href>
    <d:propstat>
      <d:prop>
        <d:resourcetype/>
        <d:getcontentlength>42</d:getcontentlength>
        <d:getlastmodified>Wed, 03 Jan 2024 11:22:33 GMT</d:getlastmodified>
      </d:prop>
      <d:status>HTTP/1.1 200 OK</d:status>
    </d:propstat>
  </d:response>
  <d:response>
    <d:href>/dav/sub/</d:href>
    <d:propstat>
      <d:prop>
        <d:resourcetype><d:collection/></d:resourcetype>
        <d:getcontentlength>0</d:getcontentlength>
      </d:prop>
      <d:status>HTTP/1.1 200 OK</d:status>
    </d:propstat>
  </d:response>
</d:multistatus>
"""
    entries = webdav_transport._parse_propfind(
        body, base_url="https://example.com/dav/", current="/dav/"
    )
    names = {(entry.name, entry.is_dir) for entry in entries}
    # The collection itself is skipped; only the notes file and the sub
    # directory are returned.
    assert ("notes.md", False) in names
    assert ("sub", True) in names
    files = [entry for entry in entries if entry.name == "notes.md"]
    assert files[0].size == 42


def test_parse_propfind_handles_empty_body() -> None:
    assert webdav_transport._parse_propfind(b"", base_url="x", current="y") == []


def test_parse_propfind_rejects_malformed_xml() -> None:
    with pytest.raises(webdav_transport.RemoteTransportError):
        webdav_transport._parse_propfind(b"<unclosed", base_url="x", current="y")


def test_parse_propfind_rejects_unsafe_xml() -> None:
    body = (
        b"<!DOCTYPE foo [<!ENTITY xxe SYSTEM 'file:///etc/passwd'>]>"
        b"<d:multistatus xmlns:d='DAV:'><d:response/></d:multistatus>"
    )
    with pytest.raises(webdav_transport.RemoteTransportError):
        webdav_transport._parse_propfind(body, base_url="x", current="y")


def test_parse_propfind_skips_responses_without_href() -> None:
    body = b"""<?xml version='1.0'?>
<d:multistatus xmlns:d='DAV:'>
  <d:response>
    <d:propstat>
      <d:prop><d:resourcetype/></d:prop>
    </d:propstat>
  </d:response>
</d:multistatus>
"""
    assert webdav_transport._parse_propfind(body, base_url="/", current="/") == []


def test_build_basic_auth_handles_missing_username() -> None:
    site = RemoteSite(
        id="x",
        name="x",
        protocol="webdav",
        host="example.com",
        username="",
        port=443,
        root_dir="",
        extra={},
    )
    assert webdav_transport.WebDavTransport._build_basic_auth(site, password="") is None


def test_build_basic_auth_emits_basic_header() -> None:
    site = RemoteSite(
        id="x",
        name="x",
        protocol="webdav",
        host="example.com",
        username="alice",
        port=443,
        root_dir="",
        extra={},
    )
    header = webdav_transport.WebDavTransport._build_basic_auth(site, password="secret")
    assert header is not None
    assert header.startswith("Basic ")
    decoded = base64.b64decode(header.split(" ", 1)[1]).decode("ascii")
    assert decoded == "alice:secret"


def test_build_base_url_with_explicit_override() -> None:
    site = RemoteSite(
        id="x",
        name="x",
        protocol="webdav",
        host="example.com",
        username="",
        port=443,
        root_dir="",
        extra={"webdav_base": "https://files.example.com/remote.php/dav/files/alice"},
    )
    assert (
        webdav_transport.WebDavTransport._build_base_url(site)
        == "https://files.example.com/remote.php/dav/files/alice"
    )


def test_build_base_url_requires_host_when_no_override() -> None:
    site = RemoteSite(
        id="x",
        name="x",
        protocol="webdav",
        host="",
        username="",
        port=443,
        root_dir="",
        extra={},
    )
    with pytest.raises(RemoteTransportError):
        webdav_transport.WebDavTransport._build_base_url(site)


def test_parse_http_date_returns_zero_on_invalid_input() -> None:
    assert webdav_transport._parse_http_date("") == 0.0
    assert webdav_transport._parse_http_date("not a date") == 0.0


def test_file_size_seeks_back_to_original_position() -> None:
    handle = BytesIO(b"abcdefghij")
    handle.seek(3)
    size = webdav_transport._file_size(handle)
    assert size == 10
    assert handle.tell() == 3


# --- review #2894: exact names and nested listings under a base path --------


def _nextcloud_site() -> RemoteSite:
    return RemoteSite(
        id="x",
        name="x",
        protocol="webdav",
        host="",
        username="alice",
        port=443,
        root_dir="",
        extra={"webdav_base": "https://cloud.example.com/remote.php/dav/files/alice"},
    )


class _FakeResponse:
    def __init__(self, status: int, body: bytes) -> None:
        self.status = status
        self.headers = {"Content-Type": "application/xml"}
        self._body = BytesIO(body)

    def read(self, size: int = -1) -> bytes:
        return self._body.read(size)

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *exc: object) -> None:
        return None


def test_url_for_percent_encodes_each_segment() -> None:
    transport = webdav_transport.WebDavTransport(_nextcloud_site(), password="pw")
    base = "https://cloud.example.com/remote.php/dav/files/alice"
    assert transport._url_for("/My Notes/a#b?.md") == f"{base}/My%20Notes/a%23b%3F.md"
    # A literal percent sign is a name character, never decoded a second time.
    assert transport._url_for("100%.md") == f"{base}/100%25.md"
    assert transport._url_for("docs/") == f"{base}/docs/"


def test_nested_listing_skips_the_folder_itself_and_round_trips_names(monkeypatch) -> None:
    body = b"""<?xml version='1.0'?>
<d:multistatus xmlns:d='DAV:'>
  <d:response>
    <d:href>/remote.php/dav/files/alice/docs/</d:href>
    <d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop></d:propstat>
  </d:response>
  <d:response>
    <d:href>/remote.php/dav/files/alice/docs/My%20Notes.md</d:href>
    <d:propstat><d:prop><d:resourcetype/></d:prop></d:propstat>
  </d:response>
</d:multistatus>
"""
    seen: list[str] = []

    def fake_urlopen(request, timeout=None, context=None):  # noqa: ARG001
        seen.append(request.full_url)
        return _FakeResponse(207, body)

    monkeypatch.setattr(webdav_transport.urllib.request, "urlopen", fake_urlopen)
    transport = webdav_transport.WebDavTransport(_nextcloud_site(), password="pw")
    entries = transport.list_dir("/docs")
    assert [entry.name for entry in entries] == ["My Notes.md"]
    # The decoded name goes back out encoded, so opening it addresses that file.
    transport._request("GET", "/docs/" + entries[0].name)
    assert seen[-1] == "https://cloud.example.com/remote.php/dav/files/alice/docs/My%20Notes.md"


def test_http_client_errors_become_transport_errors(monkeypatch) -> None:
    import http.client

    def fake_urlopen(request, timeout=None, context=None):  # noqa: ARG001
        raise http.client.InvalidURL("URL can't contain control characters")

    monkeypatch.setattr(webdav_transport.urllib.request, "urlopen", fake_urlopen)
    transport = webdav_transport.WebDavTransport(_nextcloud_site(), password="pw")
    with pytest.raises(RemoteTransportError):
        transport.list_dir("/docs")
    with pytest.raises(RemoteTransportError):
        transport.download("/docs/x.md", "unused-local-path")
