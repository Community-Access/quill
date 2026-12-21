"""FM-DX webserver audio, handed to Radio's ordinary player (#5028 phase 1).

An FM-DX webserver publishes its audio at ``<address>/audio``: an MP3 byte
stream over plain HTTP on current servers, and over a WebSocket on older ones.
Radio's player plays URLs, so :class:`FmDxAudioRelay` serves that stream on a
random loopback port behind a one-time path token, and the player is given the
loopback URL.  Pause, volume, the sound scheme, recording, Pinned Listening and
Mark Live Moment then work exactly as they do for any station, because to the
player it *is* a station.

Rules the relay keeps:

* **It connects only when the player asks.**  Nothing is opened until a GET
  arrives, and the upstream connection closes the moment that GET ends, so
  Stop releases the operator's slot.
* **It never loops.**  At most :data:`MAX_OPENS` upstream opens per
  :data:`WINDOW_SECONDS`; past that the player is told 503 and the relay says
  why.  Radio's own reconnect (three bounded attempts) does the retrying, and
  this is the backstop that keeps a misbehaving client from hammering an
  operator.
* **Nothing is sent but the request.**  No credentials, no cookies, no local
  files; the receiver is untrusted, so only audio bytes are forwarded and every
  text frame is dropped.
* **It listens on 127.0.0.1 only.**  See ``test_listening_sockets``.
"""

from __future__ import annotations

import http.server
import importlib
import secrets
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from typing import Any
from urllib.parse import urlsplit

import httpx

from quill.core.error_codes import CodedError

websocket_connect: Any
try:
    # Resolved by name, like radio_receivers: the package is optional.
    websocket_connect = importlib.import_module("websockets.sync.client").connect
except (ImportError, AttributeError):  # pragma: no cover - optional transport
    websocket_connect = None

__all__ = [
    "MAX_OPENS",
    "WINDOW_SECONDS",
    "FmDxAudioError",
    "FmDxAudioRelay",
    "ReceiverAudioError",
    "ReceiverAudioRelay",
    "fm_dx_audio_chunks",
]

#: Upstream opens allowed per window.  The player legitimately opens once per
#: play and up to three more times through Radio's bounded reconnect.
MAX_OPENS = 6
WINDOW_SECONDS = 60.0
_CHUNK = 16 * 1024
_CONNECT_TIMEOUT = 15.0
_READ_TIMEOUT = 20.0

Opener = Callable[[threading.Event], Iterator[bytes]]


class ReceiverAudioError(CodedError):
    """A remote receiver's audio stream could not be opened or ended badly.

    The relay catches this base, so every protocol's audio errors (FM-DX, Kiwi)
    end a stream the same way: a 502 to the player and a plain reason in
    :attr:`FmDxAudioRelay.last_problem`.
    """

    code = "QUILL-IO-RADIO-RECEIVER-AUDIO"

    def __str__(self) -> str:
        # The message is a sentence for a listener ("All slots are busy."), so it
        # is spoken as written; the code stays on the class for support triage.
        return Exception.__str__(self)


class FmDxAudioError(ReceiverAudioError):
    """The FM-DX receiver's audio stream could not be opened or ended badly."""

    code = "QUILL-IO-RADIO-FMDX-AUDIO"


def _split(address: str) -> tuple[str, str, str]:
    """``(http base, ws base, browser Origin)`` for a receiver address."""
    parts = urlsplit(address.rstrip("/"))
    if not parts.hostname:
        raise FmDxAudioError("The receiver address is not valid.")
    ws_scheme = "wss" if parts.scheme == "https" else "ws"
    prefix = parts.path.rstrip("/")
    return (
        f"{parts.scheme}://{parts.netloc}{prefix}",
        f"{ws_scheme}://{parts.netloc}{prefix}",
        f"{parts.scheme}://{parts.netloc}",
    )


def _http_audio(url: str, stop: threading.Event) -> Iterator[bytes]:
    timeout = httpx.Timeout(_READ_TIMEOUT, connect=_CONNECT_TIMEOUT)
    with httpx.Client(
        timeout=timeout,
        follow_redirects=False,
        headers={"User-Agent": "QUILL-Radio/4.0"},
    ) as client:
        with client.stream("GET", url) as response:
            kind = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if response.status_code != 200 or not kind.startswith("audio/"):
                raise FmDxAudioError("The receiver did not offer an HTTP audio stream.")
            for chunk in response.iter_bytes(_CHUNK):
                if stop.is_set():
                    return
                if chunk:
                    yield chunk


def _ws_audio(url: str, origin: str, stop: threading.Event) -> Iterator[bytes]:
    if websocket_connect is None:
        raise FmDxAudioError("The WebSocket audio transport is unavailable.")
    with websocket_connect(
        url,
        additional_headers={"Origin": origin},
        open_timeout=_CONNECT_TIMEOUT,
        max_size=1024 * 1024,
    ) as socket:
        while not stop.is_set():
            try:
                frame = socket.recv(timeout=_READ_TIMEOUT)
            except TimeoutError:
                raise FmDxAudioError("The receiver stopped sending audio.") from None
            except Exception as error:  # noqa: BLE001 - a closed socket is the normal end
                if type(error).__name__.startswith("ConnectionClosed"):
                    return
                raise
            # Only binary frames are audio; text frames are control chatter
            # from an untrusted server and are dropped.
            if isinstance(frame, (bytes, bytearray)) and frame:
                yield bytes(frame)


def fm_dx_audio_chunks(address: str, stop: threading.Event) -> Iterator[bytes]:
    """Audio bytes from a receiver: HTTP ``/audio`` first, then its WebSocket.

    One call is one *open*: the fallback is the same attempt, not a retry.
    """
    http_base, ws_base, origin = _split(address)
    started = False
    try:
        for chunk in _http_audio(f"{http_base}/audio", stop):
            started = True
            yield chunk
        return
    except (FmDxAudioError, httpx.HTTPError) as error:
        if started:
            # A stream that was playing and broke is a drop, not "no HTTP
            # audio": falling back would splice a second stream onto the first.
            raise FmDxAudioError("The receiver audio connection dropped.") from error
    if stop.is_set():
        return
    try:
        yield from _ws_audio(f"{ws_base}/audio", origin, stop)
    except OSError as error:
        raise FmDxAudioError("The receiver audio connection failed.") from error


class _RelayHTTPServer(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class FmDxAudioRelay:
    """Serve one receiver's audio on a loopback URL for Radio's player."""

    def __init__(
        self,
        opener: Opener | None = None,
        *,
        clock: Callable[[], float] | None = None,
        content_type: str = "audio/mpeg",
        extension: str = "mp3",
    ):
        self._opener = opener
        #: What the player is told it is receiving; FM-DX is MP3, a Kiwi is WAV.
        self._content_type = content_type
        self._extension = extension
        self._clock = clock or time.monotonic
        self._token = secrets.token_urlsafe(16)
        self._server: _RelayHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._opens: deque[float] = deque()
        self._lock = threading.Lock()
        self._address = ""
        #: Set when the last open was refused or failed, for the host to speak.
        self.last_problem = ""

    @property
    def active(self) -> bool:
        return self._server is not None

    def start(self, address: str) -> str:
        """Begin serving *address*; returns the loopback URL the player plays."""
        self.stop()
        self._address = address
        self._stop = threading.Event()
        if self._opener is None:
            self._opener = lambda stop: fm_dx_audio_chunks(self._address, stop)
        relay = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                pass

            def _allowed(self) -> bool:
                if self.path != f"/{relay._token}/receiver.{relay._extension}":
                    self.send_error(404)
                    return False
                return True

            def do_HEAD(self) -> None:
                if self._allowed():
                    self.send_response(200)
                    self.send_header("Content-Type", relay._content_type)
                    self.end_headers()

            def do_GET(self) -> None:
                if not self._allowed():
                    return
                if not relay._admit():
                    self.send_error(503, relay.last_problem)
                    return
                stop = relay._stop
                chunks: Iterator[bytes] = iter(())
                try:
                    chunks = relay._opener(stop) if relay._opener else iter(())
                    first = next(chunks, b"")
                    if not first:
                        relay.last_problem = "The receiver sent no audio."
                        self.send_error(502, relay.last_problem)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", relay._content_type)
                    self.send_header("Cache-Control", "no-cache")
                    self.end_headers()
                    self.wfile.write(first)
                    for chunk in chunks:
                        if stop.is_set():
                            break
                        self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                except (ReceiverAudioError, httpx.HTTPError) as error:
                    relay.last_problem = str(error) or "The receiver audio ended."
                    try:
                        self.send_error(502, "Receiver audio unavailable")
                    except OSError:
                        pass
                except Exception as error:  # noqa: BLE001 - untrusted stream; never crash the server
                    relay.last_problem = type(error).__name__
                finally:
                    close = getattr(chunks, "close", None)
                    if callable(close):
                        close()

        self._server = _RelayHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(
            target=self._server.serve_forever, name="fmdx-audio-relay", daemon=True
        )
        self._thread.start()
        port = self._server.server_address[1]
        return f"http://127.0.0.1:{port}/{self._token}/receiver.{self._extension}"

    def _admit(self) -> bool:
        """Count an upstream open; False when the backstop says no."""
        with self._lock:
            now = self._clock()
            while self._opens and now - self._opens[0] > WINDOW_SECONDS:
                self._opens.popleft()
            if len(self._opens) >= MAX_OPENS:
                self.last_problem = (
                    "This receiver has been reconnected too often, so Radio stopped "
                    "asking. Try again in a minute or choose another receiver."
                )
                return False
            self._opens.append(now)
            return True

    def stop(self) -> None:
        """Close the loopback server and release any upstream connection."""
        self._stop.set()
        server, self._server = self._server, None
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
            except OSError:
                pass
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.join(timeout=2.0)
        self._opens.clear()


#: The relay is protocol-neutral (it serves whatever bytes its opener yields);
#: FM-DX was only the first caller, so the alias is the name new code uses.
ReceiverAudioRelay = FmDxAudioRelay
