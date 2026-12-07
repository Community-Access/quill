"""What's playing: ICY (SHOUTcast/Icecast) stream-title metadata.

Most internet-radio streams interleave a tiny metadata block ("StreamTitle")
into the audio when the client asks for it with an ``Icy-MetaData: 1``
header. The WMP playback backend never surfaces it, so this module reads it
out-of-band: one short side connection, the first metadata block, close --
no continuous second stream. Backs the announce-on-track-change option and
the What's Playing command on every radio surface.

GATE-9 / network-egress: the one outbound call here contacts only the
stream URL the user is already playing (no third party), runs off-thread on
a playback-driven cadence or an explicit command, is blocked in Safe Mode
by its callers (the radio cannot play there at all), and never follows the
audio beyond the first metadata block. A redirect is followed only to another
http(s) address, at most five times, and never from a public host into this
computer or the home network (#3425). A SHOUTcast v1 server answers with an
``ICY 200 OK`` status line that http.client refuses, so that answer is re-read
over one plain socket instead. wx-free, strict-typed.
"""

from __future__ import annotations

import http.client
import re
import socket
import ssl
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import Any

from quill.core import http_client
from quill.core.net import verified_ssl_context
from quill.core.net_public import NotPublicAddress, host_is_private

_TIMEOUT_SECONDS = 8.0
_MAX_AUDIO_SKIP = 512 * 1024  # refuse absurd metaint values (DoS guard)
_MAX_HEADER_BYTES = 16 * 1024
_MAX_REDIRECTS = 5
_TITLE_PATTERN = re.compile(r"StreamTitle='(.*?)';")


def parse_stream_title(metadata: bytes) -> str:
    """The ``StreamTitle`` value out of a raw ICY metadata block ("" if none)."""
    text = metadata.decode("utf-8", errors="replace")
    match = _TITLE_PATTERN.search(text)
    return match.group(1).strip() if match else ""


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to http(s), and never from public into private."""

    max_redirections = _MAX_REDIRECTS

    def redirect_request(  # type: ignore[no-untyped-def,override]
        self, req, fp, code, msg, headers, newurl
    ):
        if urllib.parse.urlsplit(newurl).scheme.lower() not in ("http", "https"):
            raise NotPublicAddress("The stream redirected to an address QUILL does not read.")
        old_host = urllib.parse.urlsplit(req.full_url).hostname or ""
        new_host = urllib.parse.urlsplit(newurl).hostname or ""
        if not host_is_private(old_host) and host_is_private(new_host):
            raise NotPublicAddress("The stream redirected into your own network.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _title_from(read: Callable[[int], bytes], metaint_raw: str) -> str:
    """Skip one audio chunk of ``icy-metaint`` bytes and read the metadata block."""
    try:
        metaint = int(metaint_raw)
    except ValueError:
        return ""
    if not 0 < metaint <= _MAX_AUDIO_SKIP:
        return ""
    remaining = metaint
    while remaining > 0:
        chunk = read(min(remaining, 1 << 14))
        if not chunk:
            return ""
        remaining -= len(chunk)
    length_byte = read(1)
    if not length_byte:
        return ""
    metadata_length = length_byte[0] * 16
    if metadata_length == 0:
        return ""
    return parse_stream_title(read(metadata_length))


class _SocketReader:
    """Exact-size reads from a socket, starting with bytes already received."""

    def __init__(self, sock: Any, buffered: bytes) -> None:
        self._sock = sock
        self._buffer = buffered

    def read(self, size: int) -> bytes:
        while len(self._buffer) < size:
            chunk = self._sock.recv(max(4096, size - len(self._buffer)))
            if not chunk:
                break
            self._buffer += chunk
        out, self._buffer = self._buffer[:size], self._buffer[size:]
        return out


def _read_icy_v1(stream_url: str, timeout: float) -> str:
    """The title from a server whose status line is ``ICY 200 OK``."""
    parts = urllib.parse.urlsplit(stream_url)
    host = parts.hostname or ""
    secure = parts.scheme.lower() == "https"
    port = parts.port or (443 if secure else 80)
    path = parts.path or "/"
    if parts.query:
        path = f"{path}?{parts.query}"
    request = (
        f"GET {path} HTTP/1.0\r\nHost: {parts.netloc}\r\nIcy-MetaData: 1\r\n"
        f"User-Agent: {http_client.user_agent()}\r\nConnection: close\r\n\r\n"
    )
    raw = socket.create_connection((host, port), timeout)
    sock: Any = raw
    try:
        if secure:
            context: ssl.SSLContext = verified_ssl_context()
            sock = context.wrap_socket(raw, server_hostname=host)
        sock.sendall(request.encode("latin-1", errors="replace"))
        received = b""
        while b"\r\n\r\n" not in received:
            if len(received) > _MAX_HEADER_BYTES:
                return ""
            chunk = sock.recv(4096)
            if not chunk:
                return ""
            received += chunk
        head, _sep, rest = received.partition(b"\r\n\r\n")
        metaint = ""
        for line in head.decode("latin-1").split("\r\n")[1:]:
            name, _colon, value = line.partition(":")
            if name.strip().lower() == "icy-metaint":
                metaint = value.strip()
        return _title_from(_SocketReader(sock, rest).read, metaint)
    finally:
        sock.close()


def read_stream_title(stream_url: str, *, timeout: float = _TIMEOUT_SECONDS) -> str:
    """The stream's current track title, or "" when it offers none.

    Opens one short connection with ``Icy-MetaData: 1``, skips the first
    audio chunk (``icy-metaint`` bytes), reads the single metadata block,
    and closes. Any network or protocol hiccup reads as "no title" rather
    than an error -- a missing title must never disturb playback.
    """
    if not stream_url.lower().startswith(("http://", "https://")):
        return ""
    request = urllib.request.Request(
        stream_url, headers={"Icy-MetaData": "1", "User-Agent": http_client.user_agent()}
    )
    opener = urllib.request.build_opener(
        _PublicRedirects(), urllib.request.HTTPSHandler(context=verified_ssl_context())
    )
    try:
        with opener.open(request, timeout=timeout) as response:  # http(s) checked above
            return _title_from(response.read, response.headers.get("icy-metaint", ""))
    except http.client.BadStatusLine as error:
        if "ICY" not in str(error):
            return ""
        try:
            return _read_icy_v1(stream_url, timeout)
        except Exception:  # noqa: BLE001 - a missing title must never surface
            return ""
    except Exception:  # noqa: BLE001 - a missing title must never surface
        return ""
