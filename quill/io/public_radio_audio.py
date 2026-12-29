"""A deliberately narrow transport for an explicitly chosen public playlist row.

Only plain MPEG layer III and ADTS AAC frames cross the loopback boundary. No
playlist, container, redirect, ID3 data or remote URL is handed to a media
engine. There is one local consumer per token. Plain streams use one upstream chain;
supported HLS is resolved to packed audio by the guarded network worker.
"""

from __future__ import annotations

import http.client
import http.server
import re
import secrets
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

from quill.core import http_client, net_public
from quill.core.error_codes import CodedError
from quill.core.public_collection import portable_address
from quill.core.radio.address_kind import is_subscriber_only_url
from quill.core.radio.models import is_retired_somafm_station

_TIMEOUT = 5.0
_OPEN_SECONDS = 20.0
_FRAME_SECONDS = 8.0
_SESSION_SECONDS = 6 * 60 * 60
_REDIRECTS = (301, 302, 303, 307, 308)
_MIME = {"audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/aac": "aac", "audio/aacp": "aac"}
_CONTENT_TYPE = {"mp3": "audio/mpeg", "aac": "audio/aac"}


class PublicAudioError(CodedError):
    """The public stream cannot be safely played with this transport."""

    code = "QUILL-RADIO-PUBLIC-AUDIO"
    user_hint = "Choose a different public station or copy its source address."


def check_public_audio_url(url: str, *, allow_manifest: bool = False) -> None:
    if (
        not portable_address(url)
        or is_subscriber_only_url(url)
        or is_retired_somafm_station(stream_url=url)
    ):
        raise PublicAudioError("That stream address is not an eligible public address.")
    parts = net_public.check_url(url)
    if "%" in parts.path or re.search(
        r"(?:^|/)(?:token|auth|password|secret|key|private|premium)(?:/|$)", parts.path, re.I
    ):
        raise PublicAudioError("Credential-bearing or ambiguous stream paths are not supported.")
    host = (parts.hostname or "").casefold().rstrip(".")
    if host == "iheart.com" or host.endswith((".iheart.com", ".ihrhls.com")):
        raise PublicAudioError("That provider does not offer this public playback route.")
    suffix = parts.path.casefold()
    if suffix.endswith((".pls", ".xspf", ".asx")) or (
        not allow_manifest and suffix.endswith((".m3u", ".m3u8"))
    ):
        raise PublicAudioError("A nested playlist cannot be opened as a plain audio segment.")


def _open(
    url: str, stop: threading.Event, opener: Callable[..., Any], *, allow_manifest: bool = False
) -> tuple[Any, str]:
    deadline = time.monotonic() + _OPEN_SECONDS
    current = url
    for hop in range(net_public.MAX_REDIRECTS + 1):
        if stop.is_set() or time.monotonic() >= deadline:
            raise PublicAudioError("The stream connection was cancelled or took too long.")
        check_public_audio_url(current, allow_manifest=allow_manifest)
        request = urllib.request.Request(
            current,
            headers={
                "User-Agent": http_client.user_agent(),
                "Accept-Encoding": "identity",
                "Icy-MetaData": "0",
            },
        )
        try:
            response = opener(
                request,
                timeout=min(_TIMEOUT, max(0.001, deadline - time.monotonic())),
                require_pinned=True,
            )
            if stop.is_set() or time.monotonic() >= deadline:
                response.close()
                raise PublicAudioError("The stream connection was cancelled or took too long.")
            return response, current
        except urllib.error.HTTPError as error:
            location = error.headers.get("Location", "") if error.headers else ""
            code = error.code
            error.close()
            if code not in _REDIRECTS or not location or hop == net_public.MAX_REDIRECTS:
                raise PublicAudioError("The public stream could not be opened.") from None
            current = urllib.parse.urljoin(current, location.strip())
    raise PublicAudioError("The public stream redirected too many times.")


def _mp3_length(header: bytes) -> int:
    # MPEG-1/2/2.5 layer III only, not a free-format header or reserved flags.
    if len(header) != 4 or header[0] != 255 or header[1] & 0xE0 != 0xE0:
        return 0
    version = (header[1] >> 3) & 3
    layer = (header[1] >> 1) & 3
    rate_index = (header[2] >> 2) & 3
    bitrate_index = header[2] >> 4
    if version == 1 or layer != 1 or rate_index == 3 or bitrate_index in (0, 15):
        return 0
    rates = (44100, 48000, 32000)
    rate = rates[rate_index] // (1 if version == 3 else 2 if version == 2 else 4)
    table = (
        (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
        if version == 3
        else (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)
    )
    return (144000 if version == 3 else 72000) * table[bitrate_index] // rate + (
        (header[2] >> 1) & 1
    )


def _aac_length(header: bytes) -> int:
    # ADTS synchronization word, layer zero, a defined sample frequency, valid size.
    if (
        len(header) != 7
        or header[0] != 255
        or header[1] & 0xF6 != 0xF0
        or ((header[2] >> 2) & 15) >= 13
    ):
        return 0
    length = ((header[3] & 3) << 11) | (header[4] << 3) | (header[5] >> 5)
    return length if length >= (7 if header[1] & 1 else 9) else 0


def _read_exact(response: Any, count: int, stop: threading.Event, deadline: float) -> bytes:
    chunks = bytearray()
    while len(chunks) < count:
        if stop.is_set() or time.monotonic() >= deadline:
            raise PublicAudioError("The audio stream stopped responding.")
        chunk = response.read1(count - len(chunks))
        if not chunk:
            break
        chunks.extend(chunk)
    return bytes(chunks)


def _frames(response: Any, kind: str, stop: threading.Event) -> Iterator[bytes]:
    session_end = time.monotonic() + _SESSION_SECONDS
    size = 4 if kind == "mp3" else 7
    length_of = _mp3_length if kind == "mp3" else _aac_length
    while not stop.is_set() and time.monotonic() < session_end:
        deadline = min(session_end, time.monotonic() + _FRAME_SECONDS)
        header = _read_exact(response, size, stop, deadline)
        if not header:
            return
        length = length_of(header)
        if length < size:
            raise PublicAudioError("The server stopped sending plain audio frames.")
        payload = _read_exact(response, length - size, stop, deadline)
        if len(payload) != length - size:
            raise PublicAudioError("The server ended within an audio frame.")
        yield header + payload


@contextmanager
def open_audio(
    url: str, stop: threading.Event, *, opener: Callable[..., Any] | None = None
) -> Iterator[tuple[str, Iterator[bytes]]]:
    """Open and inspect media on a worker; close the response on every exit."""
    from quill.io import public_radio_hls

    request = opener or net_public.open_public_once
    response, resolved = _open(url, stop, request, allow_manifest=True)
    try:
        status = int(response.status)
        headers = response.headers
        mime = str(headers.get("Content-Type", "")).partition(";")[0].strip().casefold()
        kind = _MIME.get(mime, "")
        if (
            status != 200
            or str(headers.get("Content-Encoding", "identity")).casefold() not in ("", "identity")
            or headers.get("icy-metaint")
        ):
            raise PublicAudioError("The server did not offer supported public audio.")
        if mime in public_radio_hls.MANIFEST_MIME:
            with public_radio_hls.open_hls(response, resolved, stop, request) as result:
                yield result
            return
        if not kind:
            raise PublicAudioError("The server did not offer plain MP3, ADTS AAC or supported HLS.")
        iterator = _frames(response, kind, stop)
        first = next(iterator, b"")
        second = next(iterator, b"")
        if not first or not second:
            raise PublicAudioError("The server did not supply enough plain audio.")

        def chunks() -> Iterator[bytes]:
            if not stop.is_set():
                yield first
            if not stop.is_set():
                yield second
            yield from iterator

        yield kind, chunks()
    finally:
        response.close()


class GuardedPublicAudioRelay:
    """One rotating capability URL. No LAN bind, redirect or upstream forwarding."""

    def __init__(self, address: str, *, opener: Callable[..., Any] | None = None):
        check_public_audio_url(address, allow_manifest=True)
        self._address = address
        self._opener = opener
        self._stop = threading.Event()
        self._server: http.server.HTTPServer | None = None
        self._connection: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._url = ""
        self._claimed = False
        self.last_problem = ""

    def start(self) -> str:
        if self._server is not None or self._stop.is_set():
            raise PublicAudioError("This guarded stream session is no longer available.")
        token = secrets.token_urlsafe(32)
        endpoint = f"/{token}/stream"
        relay = self
        expected_host = ""

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                pass

            def setup(self) -> None:
                relay._connection = self.request
                self.request.settimeout(_TIMEOUT)
                super().setup()

            def finish(self) -> None:
                try:
                    super().finish()
                finally:
                    relay._connection = None

            def do_GET(self) -> None:
                if (
                    self.command != "GET"
                    or self.path != endpoint
                    or self.headers.get("Host") != expected_host
                    or self.client_address[0] != "127.0.0.1"
                    or self.headers.get("Range") not in (None, "bytes=0-")
                    or relay._claimed
                    or relay._stop.is_set()
                ):
                    self.send_error(404)
                    return
                relay._claimed = True
                started = False
                try:
                    with open_audio(relay._address, relay._stop, opener=relay._opener) as (
                        kind,
                        chunks,
                    ):
                        if relay._stop.is_set():
                            return
                        self.send_response(200)
                        self.send_header("Content-Type", _CONTENT_TYPE[kind])
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("X-Content-Type-Options", "nosniff")
                        self.end_headers()
                        started = True
                        for chunk in chunks:
                            if relay._stop.is_set():
                                break
                            self.wfile.write(chunk)
                except (PublicAudioError, OSError, ValueError, http.client.HTTPException) as error:
                    relay.last_problem = (
                        str(error)
                        if isinstance(error, PublicAudioError)
                        else "The guarded public audio stream could not continue."
                    )
                    if not started and not relay._stop.is_set():
                        try:
                            self.send_error(502)
                        except OSError:
                            pass
                finally:
                    relay._stop.set()

        class Server(http.server.HTTPServer):
            def handle_error(self, request: Any, client_address: Any) -> None:
                # Never disclose the local capability or upstream exception text.
                relay.last_problem = "The guarded local audio connection failed."

        server = Server(("127.0.0.1", 0), Handler)
        server.timeout = 0.2
        self._server = server
        expected_host = f"127.0.0.1:{server.server_address[1]}"
        self._url = f"http://{expected_host}{endpoint}"

        def serve() -> None:
            try:
                while not relay._stop.is_set():
                    server.handle_request()
            finally:
                server.server_close()

        self._thread = threading.Thread(
            target=serve, name="public-radio-audio", daemon=True
        )  # GATE-40-OK: one owned loopback request, never touches wx.
        try:
            self._thread.start()
        except RuntimeError:
            self._stop.set()
            server.server_close()
            raise PublicAudioError("The guarded local audio session could not start.") from None
        return self._url

    def stop(self) -> None:
        """Cancel, wake the local consumer; bounded upstream reads finish on the worker."""
        self._stop.set()
        connection = self._connection
        if connection is not None:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
