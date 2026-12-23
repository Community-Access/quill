"""A whole live show against a fake Icecast on 127.0.0.1, the way the real one behaves.

Locks in what the live run against the owner's test server showed on
2026-12-22 (secure Icecast 8443 and SHOUTcast 8001, QUILL's own source client):
the PUT login and its headers, the encoded sound reaching the server, the
now-playing title, a refused password, a server that drops or stalls mid-show,
and a clean hang-up. The fake answers exactly as Icecast 2.4.4 did there,
including its SHOUTcast port closing without a word on a wrong password.

Everything stays on loopback: the encoder is a fake that passes the mix
through unchanged, and no real server, password or network is used.
"""

from __future__ import annotations

import base64
import socket
import threading
import time
from urllib.parse import parse_qs, urlsplit

import pytest

np = pytest.importorskip("numpy")  # the mixer's extra, imported by the live stream
from quill.core.streaming import StreamingError, StreamSettings  # noqa: E402
from quill.platform.windows import live_stream  # noqa: E402
from quill.platform.windows import live_stream_connection as lsc  # noqa: E402
from quill.platform.windows.live_stream import LiveStream  # noqa: E402
from quill.platform.windows.live_stream_air import ON_AIR, REFUSED, StreamRefused  # noqa: E402
from quill.stability import redaction  # noqa: E402

pytestmark = pytest.mark.timeout(60)

PASSWORD = "fake-only-pass-5521"
TITLE = "QUILL check: 440 Hz tone"


def _until(condition, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.02)
    return bool(condition())


class Source:
    """One source connection the fake server took: its request and what followed."""

    def __init__(self, head: str) -> None:
        self.head = head
        self.body = bytearray()
        self.ended = threading.Event()  # the client hung up (or the server dropped it)


class FakeIcecast(threading.Thread):
    """Icecast 2.4 in miniature: PUT sources and ``/admin/metadata`` on one port.

    *source_status* answers every PUT. *drop_after* closes the first source
    connection once that many bytes have arrived; *stall_after* stops reading
    from a source once that many have (the connection stays open and the
    client's buffers fill); *mute* reads the request and never answers it.
    """

    def __init__(
        self,
        *,
        source_status: str = "200 OK",
        title_status: str = "200 OK",
        drop_after: int = 0,
        stall_after: int = 0,
        mute: bool = False,
    ) -> None:
        super().__init__(daemon=True)
        self.source_status = source_status
        self.title_status = title_status
        self.drop_after = drop_after
        self.stall_after = stall_after
        self.mute = mute
        self.sources: list[Source] = []
        self.titles: list[tuple[str, dict[str, list[str]], str]] = []
        self._dropped = False
        self._closing = threading.Event()
        self._conns: list[socket.socket] = []
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(8)
        self.listener.settimeout(0.2)
        self.port = self.listener.getsockname()[1]

    def run(self) -> None:
        while not self._closing.is_set():
            try:
                conn, _ = self.listener.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            self._conns.append(conn)
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn: socket.socket) -> None:
        conn.settimeout(5)
        source: Source | None = None
        try:
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                data += chunk
            raw_head, _sep, rest = data.partition(b"\r\n\r\n")
            head = raw_head.decode("latin-1")
            request_line = head.split("\r\n", 1)[0]
            if request_line.startswith("GET /admin/metadata"):
                target = request_line.split()[1]
                self.titles.append((target, parse_qs(urlsplit(target).query), head))
                conn.sendall(f"HTTP/1.0 {self.title_status}\r\nContent-Length: 0\r\n\r\n".encode())
                return
            source = Source(head)
            self.sources.append(source)
            source.body += rest
            if self.mute:
                self._closing.wait(30)
                return
            conn.sendall(f"HTTP/1.0 {self.source_status}\r\n\r\n".encode())
            if not self.source_status.startswith("200"):
                return
            conn.settimeout(None)
            while not self._closing.is_set():
                if self.stall_after and len(source.body) >= self.stall_after:
                    self._closing.wait(0.05)
                    continue
                chunk = conn.recv(65536)
                if not chunk:
                    break
                source.body += chunk
                if self.drop_after and not self._dropped and len(source.body) >= self.drop_after:
                    self._dropped = True
                    break  # the server drops the source, as a restart or a kick does
        except OSError:
            pass
        finally:
            if source is not None:
                source.ended.set()
            conn.close()

    def close(self) -> None:
        self._closing.set()
        for conn in self._conns:
            try:
                conn.close()
            except OSError:
                pass
        self.listener.close()


class PassThroughEncoder:
    """A fake FFmpeg: what the mixer writes to its stdin comes out of its stdout.

    It reports its progress the way FFmpeg's ``-progress pipe:2`` does, so the
    connection decides "on air" from real bytes really sent to the server.
    """

    def __init__(self, command: list[str]) -> None:
        self.command = command
        self.code: int | None = None
        self.written = 0
        self._out = bytearray()
        self._lines: list[bytes] = []
        self._cond = threading.Condition()
        self.stdin = self
        self.stdout = _Reader(self, "out")
        self.stderr = _Reader(self, "err")

    # stdin
    def write(self, block: bytes) -> None:
        with self._cond:
            if self.code is not None:
                raise OSError("the encoder has ended")
            self._out += block
            self.written += len(block)
            seconds_us = int(self.written / (48000 * 4) * 1_000_000)
            self._lines += [
                f"total_size={self.written}\n".encode(),
                f"out_time_us={seconds_us}\n".encode(),
                b"progress=continue\n",
            ]
            self._cond.notify_all()

    def flush(self) -> None:
        return None

    def close(self) -> None:
        self._end(0)

    # process
    def poll(self) -> int | None:
        return self.code

    def kill(self) -> None:
        self._end(-9)

    def wait(self, _timeout: float | None = None) -> int | None:
        self._end(0)
        return self.code

    def _end(self, code: int) -> None:
        with self._cond:
            if self.code is None:
                self.code = code
            self._cond.notify_all()

    def _read(self, which: str, size: int) -> bytes:
        with self._cond:
            while True:
                if which == "out" and self._out:
                    chunk = bytes(self._out[:size])
                    del self._out[:size]
                    return chunk
                if which == "err" and self._lines:
                    return self._lines.pop(0)
                if self.code is not None:
                    return b""
                self._cond.wait(0.1)


class _Reader:
    def __init__(self, encoder: PassThroughEncoder, which: str) -> None:
        self._encoder, self._which = encoder, which

    def read(self, size: int) -> bytes:
        return self._encoder._read(self._which, size)

    def readline(self) -> bytes:
        return self._encoder._read(self._which, 0)


@pytest.fixture(autouse=True)
def _own_secret_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redaction, "_KNOWN_SECRETS", set())


@pytest.fixture
def server():
    made: list[FakeIcecast] = []

    def make(**kw: object) -> FakeIcecast:
        fake = FakeIcecast(**kw)  # type: ignore[arg-type]
        fake.start()
        made.append(fake)
        return fake

    yield make
    for fake in made:
        fake.close()


def _settings(fake: FakeIcecast, **kw: object) -> StreamSettings:
    values: dict[str, object] = {
        "name": "QUILL check",
        "host": "127.0.0.1",
        "port": fake.port,
        "mount": "/quill-ci-check",
        "description": "Automated check",
        "genre": "Test",
        "website": "https://example.org",
        "quality": "custom",
        "format": "mp3",
    }
    values.update(kw)
    return StreamSettings(**values)  # type: ignore[arg-type]


class _Show:
    """A LiveStream with no sound sources, a 440 Hz tone as its mix, fake encoders."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, settings: StreamSettings) -> None:
        monkeypatch.setattr(LiveStream, "_first_wait", 0.05)
        monkeypatch.setattr(LiveStream, "_tick", 0.02)
        self.events: list[tuple[str, bool]] = []
        self.encoders: list[PassThroughEncoder] = []
        self.stream = LiveStream(
            settings,
            PASSWORD,
            ffmpeg="ffmpeg",
            sources=[],
            on_event=lambda text, failure: self.events.append((text, failure)),
        )
        phase = [0]

        def tone() -> bytes:
            t = (np.arange(960) + phase[0]) / 48000.0
            phase[0] += 960
            mono = (8000 * np.sin(2 * np.pi * 440 * t)).astype(np.int16)
            return np.repeat(mono, 2).tobytes()

        self.tone_block = tone
        monkeypatch.setattr(self.stream.mixer, "mix_private", tone)

        def popen(command: list[str], *, stdout: bool, stderr: bool = True) -> PassThroughEncoder:
            encoder = PassThroughEncoder(command)
            self.encoders.append(encoder)
            return encoder

        monkeypatch.setattr(self.stream, "_popen", popen)

    def said(self, text: str) -> int:
        return sum(1 for event, _failure in self.events if text in event)


def _token() -> str:
    return base64.b64encode(f"source:{PASSWORD}".encode()).decode()


# -- the handshake ------------------------------------------------------------------


def test_the_handshake_is_an_authenticated_put_with_the_content_type_and_ice_headers(
    server,
) -> None:
    fake = server()
    lsc.icecast_login(_settings(fake), PASSWORD).close()
    assert _until(lambda: fake.sources and fake.sources[0].ended.is_set())
    lines = fake.sources[0].head.split("\r\n")
    assert lines[0] == "PUT /quill-ci-check HTTP/1.1"
    headers = dict(line.split(": ", 1) for line in lines[1:])
    assert headers["Host"] == f"127.0.0.1:{fake.port}"
    assert headers["Authorization"] == f"Basic {_token()}"
    assert headers["Content-Type"] == "audio/mpeg"
    assert headers["Ice-Public"] == "0"
    assert headers["Ice-Name"] == "QUILL check"
    assert headers["Ice-Description"] == "Automated check"
    assert headers["Ice-Genre"] == "Test"
    assert headers["Ice-URL"] == "https://example.org"


def test_an_ogg_stream_says_so_in_its_content_type(server) -> None:
    fake = server()
    lsc.icecast_login(_settings(fake, format="opus"), PASSWORD).close()
    assert _until(lambda: bool(fake.sources))
    assert "Content-Type: audio/ogg" in fake.sources[0].head


# -- streaming and the title ------------------------------------------------------------


def test_the_tone_reaches_the_server_unchanged_and_the_show_goes_on_air(
    monkeypatch: pytest.MonkeyPatch, server
) -> None:
    fake = server()
    show = _Show(monkeypatch, _settings(fake))
    show.stream.start()
    try:
        assert _until(lambda: show.said(ON_AIR) == 1), show.events
        assert _until(lambda: len(fake.sources[0].body) >= 48000 * 4)  # a second of sound
    finally:
        show.stream.stop()
    body = bytes(fake.sources[0].body)
    assert len(fake.sources) == 1
    # The encoder was fed the mix and relayed it untouched: the server holds the tone.
    first = np.frombuffer(body[: 960 * 4], dtype=np.int16)
    assert first.max() > 7000 and first.min() < -7000
    assert not any(PASSWORD in part for part in show.encoders[0].command)


def test_the_title_goes_to_admin_metadata_with_the_source_login(
    monkeypatch: pytest.MonkeyPatch, server
) -> None:
    fake = server()
    show = _Show(monkeypatch, _settings(fake))
    show.stream.start()
    try:
        assert show.stream.update_title(TITLE) == ""
    finally:
        show.stream.stop()
    target, query, head = fake.titles[0]
    assert target.startswith("/admin/metadata?")
    assert query == {"mount": ["/quill-ci-check"], "mode": ["updinfo"], "song": [TITLE]}
    assert f"Authorization: Basic {_token()}" in head
    assert "now playing " + TITLE in show.stream.status_line()


def test_a_refused_title_is_said_plainly_and_the_show_stays_on(
    monkeypatch: pytest.MonkeyPatch, server
) -> None:
    fake = server(title_status="401 Authentication Required")
    show = _Show(monkeypatch, _settings(fake))
    show.stream.start()
    try:
        assert _until(lambda: show.said(ON_AIR) == 1), show.events
        problem = show.stream.update_title(TITLE)
        assert problem.startswith("The title could not be updated:") and "401" in problem
        assert PASSWORD not in problem
        assert show.stream.on_air and not show.stream.ended
    finally:
        show.stream.stop()


# -- refusals ---------------------------------------------------------------------------


def test_a_wrong_password_is_quills_refusal_at_once_not_a_hang(
    monkeypatch: pytest.MonkeyPatch, server
) -> None:
    fake = server(source_status="401 Authentication Required")
    assert live_stream.test_connection(_settings(fake), PASSWORD, "ffmpeg") == REFUSED
    show = _Show(monkeypatch, _settings(fake))
    began = time.monotonic()
    with pytest.raises(StreamRefused, match=REFUSED):
        show.stream.start()
    assert time.monotonic() - began < 5
    assert show.encoders == []  # nothing is encoded for a login that was refused


def test_icecasts_shoutcast_port_hanging_up_on_the_password_is_a_refusal() -> None:
    """Icecast's SHOUTcast port closes without a word on a wrong password.

    Seen live 2026-12-22 on the test server's port 8001. QUILL used to say "The
    SHOUTcast server answered: nothing" and, mid-show, retry it ten times as if
    the line had dropped; it is the refused password, and it stops at once.
    """
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    listener.settimeout(10)
    lines: list[bytes] = []

    def hang_up() -> None:
        conn, _ = listener.accept()
        conn.settimeout(5)
        lines.append(conn.recv(256))
        conn.close()

    thread = threading.Thread(target=hang_up, daemon=True)
    thread.start()
    # QUILL dials the listener port plus one for a SHOUTcast v1 source.
    port = listener.getsockname()[1] - 1
    settings = StreamSettings(kind="shoutcast", host="127.0.0.1", port=port)
    try:
        with pytest.raises(StreamRefused, match="The SHOUTcast server refused the password."):
            lsc.shoutcast_login(settings, PASSWORD)
    finally:
        thread.join(5)
        listener.close()
    assert lines == [f"{PASSWORD}\r\n".encode()]


def test_a_server_that_never_answers_the_login_times_out_rather_than_hanging(
    monkeypatch: pytest.MonkeyPatch, server
) -> None:
    fake = server(mute=True)
    real = socket.create_connection
    monkeypatch.setattr(
        lsc.socket, "create_connection", lambda address, timeout=None: real(address, timeout=0.5)
    )
    began = time.monotonic()
    with pytest.raises(StreamingError, match="could not be reached") as caught:
        lsc.icecast_login(_settings(fake), PASSWORD)
    assert time.monotonic() - began < 5
    assert not isinstance(caught.value, StreamRefused)
    assert PASSWORD not in str(caught.value)


# -- drops, stalls and the hang-up --------------------------------------------------------


def test_a_server_that_drops_mid_show_is_said_once_and_the_show_logs_in_again(
    monkeypatch: pytest.MonkeyPatch, server
) -> None:
    fake = server(drop_after=48000 * 4 * 3)  # on air, then the server hangs up
    show = _Show(monkeypatch, _settings(fake))
    show.stream.start()
    try:
        assert _until(lambda: show.said("The stream dropped") >= 1), show.events
        assert _until(lambda: len(fake.sources) == 2), show.events
        assert _until(lambda: show.said("back on air") == 1), show.events
        assert _until(lambda: len(fake.sources[1].body) > 0)
    finally:
        began = time.monotonic()
        show.stream.stop()
        assert time.monotonic() - began < 5
    assert f"Authorization: Basic {_token()}" in fake.sources[1].head
    assert not show.stream.ended  # a drop is not the end of the show


def test_a_server_that_stops_reading_is_said_and_stop_still_returns_promptly(
    monkeypatch: pytest.MonkeyPatch, server
) -> None:
    fake = server(stall_after=48000 * 4 * 3)  # on air, then it stops reading
    show = _Show(monkeypatch, _settings(fake))
    monkeypatch.setattr(show.stream, "_stalled_seconds", lambda: 0.5)
    # Small socket buffers, so a stalled server is felt within a second or two.
    real = lsc._dial

    def small_buffers(settings: StreamSettings, port: int) -> socket.socket:
        sock = real(settings, port)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 8192)
        return sock

    monkeypatch.setattr(lsc, "_dial", small_buffers)
    show.stream.start()
    try:
        assert _until(lambda: show.said("The server has stopped taking sound.") == 1, 30), (
            show.events
        )
    finally:
        began = time.monotonic()
        show.stream.stop()
        assert time.monotonic() - began < 5  # a send blocked on a full socket is freed


def test_stop_hangs_up_cleanly_and_the_server_sees_the_source_leave(
    monkeypatch: pytest.MonkeyPatch, server
) -> None:
    fake = server()
    show = _Show(monkeypatch, _settings(fake))
    show.stream.start()
    assert _until(lambda: show.said(ON_AIR) == 1), show.events
    began = time.monotonic()
    show.stream.stop()
    assert time.monotonic() - began < 5
    assert fake.sources[0].ended.wait(5)  # the source connection was closed, not left open
    assert not show.stream.connected and not show.stream.on_air
    assert all(encoder.code is not None for encoder in show.encoders)
    assert show.said("dropped") == 0  # a chosen stop is not reported as a drop
    received = len(fake.sources[0].body)
    time.sleep(0.2)
    assert len(fake.sources[0].body) == received  # nothing more is sent after Stop
