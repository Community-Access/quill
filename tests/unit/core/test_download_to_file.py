"""download_to_file / read_bounded against a loopback server (family #3846)."""

from __future__ import annotations

import hashlib
import http.client
import io
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from quill.core import download
from quill.core.download import (
    DownloadDigestMismatch,
    DownloadError,
    DownloadIncomplete,
    DownloadTooLarge,
    download_to_file,
    read_bounded,
)

BODY = bytes(range(256)) * 400  # 102400 bytes


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    behaviour: dict = {}
    seen: list = []

    def log_message(self, *args):
        pass

    def do_GET(self):  # noqa: N802
        b = self.behaviour
        self.seen.append(dict(self.headers))
        mode = b.get("mode", "ok")
        if mode == "redirect":
            self.send_response(302)
            self.send_header("Location", b["location"])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if mode == "retry":
            if b.get("calls", 0) < 1 or b.get("always"):
                b["calls"] = 1
                self.send_response(429)
                self.send_header("Retry-After", b.get("retry_after", "0"))
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            mode = "ok"
        if mode == "416":
            self.send_response(416)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if mode == "stall":
            threading.Event().wait(2)
            return
        etag = b.get("etag", '"v1"')
        rng = self.headers.get("Range")
        if rng and b.get("honour_range") and self.headers.get("If-Range") == etag:
            start = int(rng.split("=")[1].rstrip("-"))
            chunk = BODY[start:]
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{len(BODY) - 1}/{len(BODY)}")
        else:
            chunk = BODY
            self.send_response(200)
        self.send_header("ETag", etag)
        self.send_header("Content-Length", str(len(chunk)))
        self.end_headers()
        if mode == "short":
            self.wfile.write(chunk[: len(chunk) // 2])
            self.close_connection = True
            return
        self.wfile.write(chunk)


@pytest.fixture()
def server():
    _Handler.behaviour = {}
    _Handler.seen = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/f", _Handler.behaviour
    srv.shutdown()
    srv.server_close()


def test_downloads_and_verifies(server, tmp_path):
    url, _ = server
    dest = tmp_path / "out.bin"
    got = download_to_file(
        url, dest, sha256=hashlib.sha256(BODY).hexdigest(), max_bytes=10**6, timeout=5
    )
    assert got == dest and dest.read_bytes() == BODY
    assert not (tmp_path / "out.bin.part").exists()


def test_short_read_is_an_error_and_keeps_old_file(server, tmp_path):
    url, b = server
    b["mode"] = "short"
    dest = tmp_path / "out.bin"
    dest.write_bytes(b"old")
    with pytest.raises(DownloadError):
        download_to_file(url, dest, max_bytes=10**6, timeout=5)
    assert dest.read_bytes() == b"old"


def test_over_cap(server, tmp_path):
    url, _ = server
    dest = tmp_path / "out.bin"
    with pytest.raises(DownloadTooLarge):
        download_to_file(url, dest, max_bytes=1000, timeout=5)
    assert not dest.exists()


def test_timeout(server, tmp_path):
    url, b = server
    b["mode"] = "stall"
    with pytest.raises(DownloadError):
        download_to_file(url, tmp_path / "o", max_bytes=10**6, timeout=0.3)


def test_bad_digest_leaves_nothing(server, tmp_path):
    url, _ = server
    dest = tmp_path / "out.bin"
    with pytest.raises(DownloadDigestMismatch):
        download_to_file(url, dest, sha256="0" * 64, max_bytes=10**6, timeout=5)
    assert not dest.exists() and not (tmp_path / "out.bin.part").exists()


def test_resume_continues_with_if_range(server, tmp_path):
    url, b = server
    b["honour_range"] = True
    dest = tmp_path / "out.bin"
    (tmp_path / "out.bin.part").write_bytes(BODY[:5000])
    (tmp_path / "out.bin.part.meta").write_text('"v1"', encoding="utf-8")
    download_to_file(url, dest, max_bytes=10**6, timeout=5, resume=True)
    assert dest.read_bytes() == BODY
    assert _Handler.seen[0]["If-Range"] == '"v1"'


def test_resume_with_changed_etag_restarts_not_splices(server, tmp_path):
    url, b = server
    b["honour_range"] = True
    b["etag"] = '"v2"'
    (tmp_path / "out.bin.part").write_bytes(b"STALE" * 1000)
    (tmp_path / "out.bin.part.meta").write_text('"v1"', encoding="utf-8")
    dest = tmp_path / "out.bin"
    download_to_file(url, dest, max_bytes=10**6, timeout=5, resume=True)
    assert dest.read_bytes() == BODY


def test_resume_without_validator_restarts(server, tmp_path):
    url, b = server
    b["honour_range"] = True
    (tmp_path / "out.bin.part").write_bytes(b"junk")
    download_to_file(url, tmp_path / "out.bin", max_bytes=10**6, timeout=5, resume=True)
    assert (tmp_path / "out.bin").read_bytes() == BODY
    assert "Range" not in _Handler.seen[0]


def test_416_with_complete_partial_and_digest_finishes(server, tmp_path):
    url, b = server
    b["mode"] = "416"
    (tmp_path / "out.bin.part").write_bytes(BODY)
    (tmp_path / "out.bin.part.meta").write_text('"v1"', encoding="utf-8")
    download_to_file(
        url,
        tmp_path / "out.bin",
        sha256=hashlib.sha256(BODY).hexdigest(),
        max_bytes=10**6,
        timeout=5,
        resume=True,
    )
    assert (tmp_path / "out.bin").read_bytes() == BODY


def test_416_with_stale_partial_discards_and_fails_cleanly(server, tmp_path):
    url, b = server
    b["mode"] = "416"
    (tmp_path / "out.bin.part").write_bytes(b"x" * 10)
    (tmp_path / "out.bin.part.meta").write_text('"v1"', encoding="utf-8")
    with pytest.raises(DownloadError):
        download_to_file(url, tmp_path / "out.bin", max_bytes=10**6, timeout=5, resume=True)
    assert not (tmp_path / "out.bin.part").exists()


def test_redirect_to_http_refused(server, tmp_path):
    url, b = server
    b["mode"] = "redirect"
    b["location"] = url  # http://, not https
    with pytest.raises(DownloadError):
        download_to_file(url, tmp_path / "o", max_bytes=10**6, timeout=5)
    assert not (tmp_path / "o").exists()


def test_retry_after_honoured(server, tmp_path, monkeypatch):
    url, b = server
    waits: list[float] = []
    monkeypatch.setattr(download, "_sleep", waits.append)
    b["mode"] = "retry"
    b["retry_after"] = "2"
    download_to_file(url, tmp_path / "o", max_bytes=10**6, timeout=5)
    assert waits == [2.0]


def test_retry_after_too_long_is_a_failure(server, tmp_path, monkeypatch):
    url, b = server
    monkeypatch.setattr(download, "_sleep", lambda s: pytest.fail("must not wait"))
    b["mode"] = "retry"
    b["retry_after"] = "99999"
    with pytest.raises(DownloadError):
        download_to_file(url, tmp_path / "p", max_bytes=10**6, timeout=5)


def test_plain_http_non_loopback_refused(tmp_path):
    with pytest.raises(DownloadError, match="not HTTPS"):
        download_to_file("http://example.com/x", tmp_path / "o", max_bytes=10, timeout=1)


class _Resp(io.BytesIO):
    def __init__(self, data, headers=None, exc=None):
        super().__init__(data)
        self.headers = headers or {}
        self._exc = exc

    def read(self, n=-1):
        if self._exc:
            raise self._exc
        return super().read(n)


def test_read_bounded_cap_and_errors():
    assert read_bounded(_Resp(b"abc"), 10) == b"abc"
    with pytest.raises(DownloadTooLarge):
        read_bounded(_Resp(b"x" * 11), 10)
    with pytest.raises(DownloadTooLarge):
        read_bounded(_Resp(b"x", {"Content-Length": "999"}), 10)
    with pytest.raises(DownloadIncomplete):
        read_bounded(_Resp(b"ab", {"Content-Length": "5"}), 10)
    with pytest.raises(DownloadIncomplete):
        read_bounded(_Resp(b"", exc=http.client.IncompleteRead(b"a")), 10)
    with pytest.raises(DownloadError):
        read_bounded(_Resp(b"", exc=http.client.BadStatusLine("x")), 10)


def test_a_weak_etag_is_never_a_resume_validator() -> None:
    from quill.core.download import strong_validator

    date = "Tue, 01 Dec 2026 10:00:00 GMT"
    assert strong_validator({"ETag": '"v1"', "Last-Modified": date}) == '"v1"'
    assert strong_validator({"ETag": 'W/"v1"', "Last-Modified": date}) == date
    assert strong_validator({"ETag": 'W/"v1"'}) == ""
