"""Studio's own Icecast source client (#4715 E1-8): the password never leaves the socket.

A tiny fake Icecast on 127.0.0.1 answers the login; the encoder is a fake. No real
server, no real credential, nothing leaves the machine.
"""

from __future__ import annotations

import base64
import socket
import threading
import time

import pytest

np = pytest.importorskip("numpy")  # the mixer's extra, imported by the live stream
from quill.core.streaming import StreamingError, StreamSettings  # noqa: E402
from quill.platform.windows import live_stream  # noqa: E402
from quill.platform.windows import live_stream_connection as lsc  # noqa: E402
from quill.platform.windows.live_stream import LiveStream  # noqa: E402
from quill.platform.windows.live_stream_air import REFUSED, StreamRefused  # noqa: E402
from quill.stability import redaction  # noqa: E402
from tests.live_stream_fakes import PipeOut  # noqa: E402

pytestmark = pytest.mark.timeout(60)

PASSWORD = "mount-pass-7781-zz"


class FakeIcecast(threading.Thread):
    """Accepts one source: reads its request head, answers, then keeps what follows."""

    def __init__(self, status: str = "200 OK") -> None:
        super().__init__(daemon=True)
        self.status = status
        self.head = b""
        self.body = b""
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(1)
        self.listener.settimeout(20)
        self.port = self.listener.getsockname()[1]

    def run(self) -> None:
        try:
            conn, _ = self.listener.accept()
        except OSError:
            return
        conn.settimeout(5)
        try:
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                data += chunk
            self.head, _sep, self.body = data.partition(b"\r\n\r\n")
            conn.sendall(f"HTTP/1.1 {self.status}\r\n\r\n".encode())
            while True:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                self.body += chunk
        except OSError:
            pass
        finally:
            conn.close()
            self.listener.close()


@pytest.fixture(autouse=True)
def _own_secret_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redaction, "_KNOWN_SECRETS", set())


def _settings(server: FakeIcecast, **kw: object) -> StreamSettings:
    return StreamSettings(
        host="127.0.0.1",
        port=server.port,
        mount="/live",
        title="Test show",
        website="https://example.org",
        **kw,  # type: ignore[arg-type]
    )


def test_the_login_is_an_authenticated_put_and_the_connection_stays_open() -> None:
    server = FakeIcecast()
    server.start()
    sock = lsc.icecast_login(_settings(server), PASSWORD)
    sock.sendall(b"audio-bytes")
    sock.close()
    server.join(10)
    head = server.head.decode("latin-1")
    token = base64.b64encode(f"source:{PASSWORD}".encode()).decode()
    assert head.startswith("PUT /live HTTP/1.1")
    assert f"Authorization: Basic {token}" in head
    assert "Ice-Name: Test show" in head and "Ice-URL: https://example.org" in head
    assert server.body == b"audio-bytes"


def test_the_encoded_credentials_are_registered_for_redaction() -> None:
    server = FakeIcecast()
    server.start()
    lsc.icecast_login(_settings(server), PASSWORD).close()
    token = base64.b64encode(f"source:{PASSWORD}".encode()).decode()
    assert token not in redaction.redact_known_secrets(f"Authorization: Basic {token}")


def test_a_401_is_the_refused_password_and_a_403_is_said_plainly() -> None:
    server = FakeIcecast("401 Unauthorized")
    server.start()
    with pytest.raises(StreamRefused, match=REFUSED):
        lsc.icecast_login(_settings(server), PASSWORD)
    server = FakeIcecast("403 Forbidden")
    server.start()
    with pytest.raises(StreamingError, match="mount may already be in use") as caught:
        lsc.icecast_login(_settings(server), PASSWORD)
    assert not isinstance(caught.value, StreamRefused)
    server = FakeIcecast("500 Internal Server Error")
    server.start()
    with pytest.raises(StreamingError, match="500"):
        lsc.icecast_login(_settings(server), PASSWORD)


def test_a_server_that_is_not_there_says_so_without_the_password() -> None:
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    settings = StreamSettings(host="127.0.0.1", port=port)
    with pytest.raises(StreamingError, match="could not be reached") as caught:
        lsc.icecast_login(settings, PASSWORD)
    assert PASSWORD not in str(caught.value)


def test_test_connection_logs_in_and_hangs_up_without_an_encoder() -> None:
    server = FakeIcecast()
    server.start()
    assert live_stream.test_connection(_settings(server), PASSWORD, "no-such-ffmpeg") == ""
    server.join(10)
    assert b"Authorization: Basic" in server.head
    refused = FakeIcecast("401 Unauthorized")
    refused.start()
    assert live_stream.test_connection(_settings(refused), PASSWORD, "no-such-ffmpeg") == REFUSED


class _Encoder:
    """A fake encoder process: records the command, and its output is a fake stream."""

    def __init__(self, command: list[str]) -> None:
        self.command = command
        self.stdout = PipeOut(first=20_000)
        self.stdin = self
        self.stderr = self
        self.code: int | None = None
        self._lines: list[bytes] = [
            b"total_size=20000\n",
            b"out_time_us=3000000\n",
            b"progress=continue\n",
        ]

    # stdin
    def write(self, _block: bytes) -> None:
        return None

    def flush(self) -> None:
        return None

    def close(self) -> None:
        return None

    # stderr
    def readline(self) -> bytes:
        if self._lines:
            return self._lines.pop(0)
        while self.code is None:
            time.sleep(0.01)
        return b""

    def poll(self) -> int | None:
        return self.code

    def kill(self) -> None:
        self.code = -9
        self.stdout.end()

    def wait(self, _timeout: float | None = None) -> int | None:
        self.kill()
        return self.code


def test_going_live_logs_in_on_our_socket_and_the_encoder_never_sees_the_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    server = FakeIcecast()
    server.start()
    events: list[tuple[str, bool]] = []
    stream = LiveStream(
        _settings(server),
        PASSWORD,
        ffmpeg="ffmpeg",
        sources=[],
        on_event=lambda text, failure: events.append((text, failure)),
    )
    encoders: list[_Encoder] = []

    def popen(command: list[str], *, stdout: bool, stderr: bool = True) -> _Encoder:
        proc = _Encoder(command)
        encoders.append(proc)
        return proc

    monkeypatch.setattr(stream, "_popen", popen)
    stream.start()
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not any("On air" in text for text, _f in events):
            time.sleep(0.02)
        assert any("On air" in text for text, _f in events), events
    finally:
        stream.stop()
    server.join(10)
    command = encoders[0].command
    assert command[-1] == "pipe:1"
    assert not any(PASSWORD in part for part in command)
    assert "-password" not in command and not any("icecast://" in part for part in command)
    assert len(server.body) >= 20_000  # the encoder's output reached the server
    token = base64.b64encode(f"source:{PASSWORD}".encode()).decode()
    assert f"Authorization: Basic {token}" in server.head.decode("latin-1")
