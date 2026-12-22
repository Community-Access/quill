"""One server of a live show: its encoder, its login, on air, reconnecting, its title.

Split out of ``live_stream`` (Capture 0.2, 2026-12-10) so one show can go to
several servers at once. Each connection has its own encoder, its own bounded
queue and its own reconnect loop, so a server that refuses, drops or crawls
costs only its own listeners: the mix, the saved copy and every other server
carry on. What it says is the old single-server wording; with more than one
server each sentence starts with the server's name.

The owning :class:`~quill.platform.windows.live_stream.LiveStream` supplies the
process launcher, the timings and the SHOUTcast login, so a test (or a future
transport) replaces them in one place for every server.
"""

from __future__ import annotations

import socket
import subprocess
import threading
import time
from collections.abc import Callable
from contextlib import suppress
from typing import Any

from quill.core.streaming import (
    StreamingError,
    StreamSettings,
    icecast_request,
    metadata_request,
    shoutcast_handshake,
    shoutcast_source_port,
    stream_command,
)
from quill.core.streaming_targets import title_problem
from quill.platform.windows.live_stream_air import (
    ACCEPTED_SECONDS,
    BACK_ON_AIR,
    ON_AIR,
    REFUSED,
    EncoderProgress,
    StreamRefused,
    is_auth_refusal,
)
from quill.platform.windows.live_stream_mix import BLOCK, RATE, BlockWriter

_BLOCK_SECONDS = BLOCK / RATE


def _dial(settings: StreamSettings, port: int) -> socket.socket:
    """Open the source connection to the person's own server (TLS when asked)."""
    sock = socket.create_connection((settings.host, port), timeout=10)
    if not settings.secure:
        return sock
    try:
        from quill.core.net import verified_ssl_context

        return verified_ssl_context().wrap_socket(sock, server_hostname=settings.host)
    except OSError:
        sock.close()
        raise


def _read_head(sock: socket.socket) -> bytes:
    """The server's reply up to the blank line that ends its headers."""
    head = b""
    while b"\r\n\r\n" not in head and len(head) < 8192:
        chunk = sock.recv(1024)
        if not chunk:
            break
        head += chunk
    return head


def icecast_login(settings: StreamSettings, password: str) -> socket.socket:
    """Log an Icecast source in with an HTTP ``PUT`` carrying Basic credentials.

    The password travels only in this socket's request header: FFmpeg is never
    given it, so it is on no command line (#4715 E1-8).
    """
    import base64

    from quill.stability.redaction import remember_secret

    # The header's encoded form must not reach a report either.
    remember_secret(base64.b64encode(f"{settings.user}:{password}".encode()).decode("ascii"))
    request = icecast_request(settings, password)
    try:
        sock = _dial(settings, settings.port)
    except OSError as error:
        raise StreamingError(f"The Icecast server could not be reached: {error}") from error
    try:
        sock.sendall(request)
        reply = _read_head(sock).decode("latin-1", "replace")
    except OSError as error:
        # Keep the original timeout even if closing the failed socket also errors.
        with suppress(OSError):
            sock.close()
        raise StreamingError(f"The Icecast server could not be reached: {error}") from error
    status_line = (reply.splitlines() or [""])[0].strip()
    parts = status_line.split(None, 2)
    code = parts[1] if len(parts) > 1 else ""
    if code in ("100", "200"):
        sock.settimeout(None)
        return sock
    sock.close()
    if code == "401":
        raise StreamRefused(REFUSED)
    if code == "403":
        raise StreamingError(
            "The Icecast server refused the stream. The mount may already be in use, "
            "or the server does not accept this format."
        )
    raise StreamingError(f"The Icecast server answered: {status_line or 'nothing'}")


def source_login(settings: StreamSettings, password: str) -> socket.socket:
    """Log in to the server kind the show uses."""
    if settings.kind == "shoutcast":
        return shoutcast_login(settings, password)
    return icecast_login(settings, password)


def shoutcast_login(settings: StreamSettings, password: str) -> socket.socket:
    """Log a SHOUTcast v1 source in on the listener port plus one."""
    login, headers = shoutcast_handshake(settings, password)
    try:
        sock = _dial(settings, shoutcast_source_port(settings))
    except OSError as error:
        raise StreamingError(f"The SHOUTcast server could not be reached: {error}") from error
    try:
        sock.sendall(login)
        reply = sock.recv(256).decode("utf-8", "replace")
        if reply.startswith("OK"):
            sock.sendall(headers)
            sock.settimeout(None)
            return sock
    except OSError as error:
        with suppress(OSError):
            sock.close()
        raise StreamingError(f"The SHOUTcast server could not be reached: {error}") from error
    with suppress(OSError):
        sock.close()
    # SHOUTcast DNAS says "invalid password"; Icecast's SHOUTcast port says
    # nothing and hangs up the moment the password line is wrong (seen against
    # the test server 2026-12-22). Either way it is a refusal, said plainly and
    # not retried ten times as if the line had dropped.
    if not reply.strip() or "invalid" in reply.lower():
        raise StreamRefused("The SHOUTcast server refused the password.")
    raise StreamingError(f"The SHOUTcast server answered: {reply.strip() or 'nothing'}")


class StreamConnection:
    """One server: connect, prove it is on air, keep it there, or say why not."""

    def __init__(
        self,
        owner: Any,
        settings: StreamSettings,
        password: str,
        *,
        name: str = "",
        login: Callable[[], socket.socket] | None = None,
    ) -> None:
        self.owner = owner
        self.settings = settings
        self._password = password
        #: Said before each sentence when the show has several servers.
        self.name = name
        self._login = login or (lambda: source_login(self.settings, self._password))
        self.reconnects = 0
        self.connected = False
        self.on_air = False
        self.ended = ""
        self._ever_on_air = False
        self._connected_at = 0.0
        self._silence_said = False
        self._air_from = 0.0
        self._last_accepted = 0.0
        self._moved_at = 0.0
        self._air_lock = threading.Lock()
        self._progress = EncoderProgress()
        self._reader: threading.Thread | None = None
        self._encoder: subprocess.Popen[bytes] | None = None
        self._socket: socket.socket | None = None
        self.out: BlockWriter | None = None
        self._stop = threading.Event()

    # -- saying it -------------------------------------------------------------------

    def _say(self, sentence: str, failure: bool) -> None:
        self.owner.on_event(f"{self.name}: {sentence}" if self.name else sentence, failure)

    def _copy_note(self, sentence: str) -> str:
        return self.owner.copy_note(sentence, self)

    # -- life ------------------------------------------------------------------------

    def open(self) -> None:
        """Connect and start this server's own queue (raises if the first try fails)."""
        if not self._connect():
            return
        owner = self.owner
        self.out = BlockWriter(
            f"stream-encoder-writer{'-' + self.name if self.name else ''}",
            self._to_encoder,
            capacity=int(owner._stream_queue_seconds / _BLOCK_SECONDS),
            on_overflow=self._overflow,
            lag_after=owner._lag_after_seconds,
            on_lag=self._lag,
        )
        threading.Thread(target=self._watch, daemon=True, name="stream-watch").start()

    def _connect(self) -> bool:
        """Keep slow login and launch outside the lock. Stop owns only published resources."""
        if self._stop.is_set():
            return False
        command = stream_command(self.owner.ffmpeg, self.settings)
        # Progress as key=value lines on stderr: how much audio has gone out.
        command[1:1] = ["-nostats", "-progress", "pipe:2"]
        # Our own client logs in; the encoder's output goes to it, and no password
        # is ever in the encoder's command (#4715 E1-8).
        sock = self._login()
        encoder = None
        try:
            if self._stop.is_set():
                return False
            encoder = self.owner._popen(command, stdout=True)
            with self._air_lock:
                if self._stop.is_set():
                    return False
                self._encoder, self._socket = encoder, sock
                encoder, sock = None, None  # close() now owns both
                self._start_readers()
                return True
        finally:
            if encoder is not None or sock is not None:
                self._dispose(encoder, sock)

    def _start_readers(self) -> None:
        """Publish the new connection under the same lock as Stop."""
        encoder = self._encoder
        progress = self._progress = EncoderProgress()
        self.on_air = False
        self._air_from = 0.0
        self._reader = threading.Thread(
            target=self._read_progress,
            args=(encoder, progress),
            daemon=True,
            name="stream-progress",
        )
        self._reader.start()
        # Connected before the pump starts, so a pump that ends at once is seen.
        self.connected = True
        self._connected_at = time.monotonic()
        self._silence_said = False
        if self._socket is not None:
            threading.Thread(
                target=self._pump,
                args=(encoder, self._socket, progress),
                daemon=True,
                name="shoutcast-pump",
            ).start()

    def _read_progress(self, encoder: Any, progress: EncoderProgress) -> None:
        stream = encoder.stderr
        if stream is None:
            return
        try:
            for raw in iter(stream.readline, b""):
                progress.feed(raw.decode("utf-8", "replace"))
                if raw.startswith(b"progress="):
                    self._check_on_air(progress)
        except (OSError, ValueError):
            pass

    def _check_on_air(self, progress: EncoderProgress) -> None:
        with self._air_lock:
            if progress is not self._progress or self.on_air or self._stop.is_set():
                return
            accepted = progress.accepted_seconds(counted_bytes=True)
            if accepted - self._air_from < ACCEPTED_SECONDS:
                return
            self.on_air = True
            # Proved on air again: the retry allowance starts over, so a long show
            # that drops now and then is not ended by its lifetime's drops added up.
            self.reconnects = 0
            self._moved_at, self._last_accepted = time.monotonic(), accepted
            sentence = BACK_ON_AIR if self._ever_on_air else ON_AIR
            self._ever_on_air = True
            self._silence_said = True  # this connection has carried sound
        self._say(sentence, False)

    def _pump(self, encoder: Any, sock: socket.socket | None, progress: EncoderProgress) -> None:
        if encoder is None or encoder.stdout is None or sock is None:
            return
        try:
            while not self._stop.is_set():
                chunk = encoder.stdout.read(4096)
                if not chunk:
                    break
                sock.sendall(chunk)
                progress.sent_bytes += len(chunk)
                self._check_on_air(progress)
        except OSError:
            pass
        if encoder is self._encoder:
            self.connected = False

    def _to_encoder(self, block: bytes) -> None:
        encoder = self._encoder
        if encoder is not None and encoder.stdin is not None and encoder.poll() is None:
            encoder.stdin.write(block)
            encoder.stdin.flush()

    def _overflow(self) -> None:
        self._say(
            self._copy_note(
                "The connection is too slow for this quality, so listeners are losing sound."
            ),
            True,
        )

    def _lag(self, backlog: float) -> None:
        self._say(f"The connection is slow: listeners are now {int(backlog)} seconds behind.", True)

    # -- staying connected -------------------------------------------------------------

    def _watch(self) -> None:
        owner = self.owner
        wait = owner._first_wait
        while not self._stop.wait(owner._tick):
            encoder = self._encoder
            alive = encoder is not None and encoder.poll() is None and self.connected
            if alive:
                if self.on_air:
                    wait = owner._first_wait
                    self._check_still_moving()
                elif (
                    not self._silence_said
                    and time.monotonic() - self._connected_at >= owner._silent_seconds()
                ):
                    self._silence_said = True
                    self._say("Connected, but the server has taken no sound yet.", True)
                continue
            refused = self._refused(encoder)
            if self._stop.is_set():
                return
            with self._air_lock:
                self.on_air = False
            self.connected = False
            if refused:
                self._give_up(REFUSED)
                return
            if self.reconnects >= self.settings.reconnect_tries:
                self._give_up("The stream could not reconnect.")
                return
            self._say(f"The stream dropped; trying again in {int(wait)} seconds.", True)
            self.close()
            if self._stop.wait(wait):
                return
            wait = min(30.0, wait * 2)
            self.reconnects += 1
            try:
                if not self._connect():
                    return
            except StreamingError as error:
                if self._stop.is_set():
                    return
                if isinstance(error, StreamRefused):
                    self._give_up(str(error))
                    return
                self._say(error.args[0] if error.args else str(error), True)
            except OSError:
                if self._stop.is_set():
                    return
                # A failed encoder launch is retryable; do not let it kill the watcher.
                self._say("The stream could not restart its encoder.", True)

    def _check_still_moving(self) -> None:
        """On air means audio is moving: a server that stops taking it is off air.

        The buffers between the app and the server hold several seconds, so a
        server that answers and then reads nothing looks on air until they fill;
        after that the encoder's output stops advancing, and that is said once.
        Two more seconds taken puts the show back on air.
        """
        now = time.monotonic()
        with self._air_lock:
            accepted = self._progress.accepted_seconds(counted_bytes=True)
            if accepted > self._last_accepted:
                self._moved_at, self._last_accepted = now, accepted
                return
            if now - self._moved_at < self.owner._stalled_seconds():
                return
            self.on_air = False
            self._air_from = accepted
        self._say("The server has stopped taking sound.", True)

    def _refused(self, encoder: Any) -> bool:
        """Whether the encoder that just ended said the server refused the login."""
        if encoder is None:
            return False
        reader = self._reader
        if reader is not None:
            reader.join(1.0)  # its last words arrive just after it exits
        return is_auth_refusal(self._progress.tail)

    def _give_up(self, reason: str) -> None:
        self.ended = reason
        self.close()
        self._say(self._copy_note(f"{reason} The stream has stopped."), True)

    def close(self, *, graceful: bool = False) -> None:
        with self._air_lock:
            encoder, self._encoder = self._encoder, None
            sock, self._socket = self._socket, None
        self._dispose(encoder, sock, graceful=graceful)
        if self.out is not None:
            self.out.clear()  # a new connection starts live, not late

    @staticmethod
    def _dispose(
        encoder: subprocess.Popen[bytes] | None,
        sock: socket.socket | None,
        *,
        graceful: bool = False,
    ) -> None:
        if encoder is not None:
            if graceful and encoder.poll() is None:
                try:
                    if encoder.stdin is not None:
                        encoder.stdin.close()
                    encoder.wait(5)
                except (OSError, ValueError, subprocess.TimeoutExpired):
                    encoder.kill()
            else:
                # The connection is gone: a writer may be blocked on this pipe,
                # and ending the process is what frees it.
                try:
                    encoder.kill()
                    encoder.wait(5)
                except (OSError, subprocess.TimeoutExpired):
                    pass
                try:
                    if encoder.stdin is not None:
                        encoder.stdin.close()
                except (OSError, ValueError):
                    pass
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass

    def stop(self) -> None:
        with self._air_lock:
            self._stop.set()
        stuck = False
        if self.out is not None:
            stuck = not self.out.close(drain=False, timeout=2)
        self.close(graceful=not stuck)
        self.connected = False
        with self._air_lock:
            self.on_air = False

    # -- the title ---------------------------------------------------------------------

    def update_title(self, title: str) -> str:
        """Set this server's now-playing title; ``""`` on success, else why not."""
        problem = title_problem(self.settings)
        if problem:
            return problem
        from urllib.error import URLError
        from urllib.request import Request, urlopen

        url, headers = metadata_request(self.settings, self._password, title)
        try:
            from quill.core.net import context_for

            with urlopen(Request(url, headers=headers), timeout=10, context=context_for(url)):
                return ""
        except (URLError, OSError) as error:
            return f"The title could not be updated: {error}"

    # -- status ------------------------------------------------------------------------

    def state(self) -> str:
        if self.ended:
            return "Stream stopped"
        if self.on_air:
            return "On air"
        if self.connected and self._air_from:
            return "Off air, the server is not taking sound"
        return "Reconnecting" if self._ever_on_air else "Connecting"

    def dropped_seconds(self) -> float:
        return (self.out.dropped * _BLOCK_SECONDS) if self.out is not None else 0.0
