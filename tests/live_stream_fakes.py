"""Fakes for a live show's source connection (#4715 E1-8).

Studio's own client logs in to the server and relays the encoder's standard
output, for Icecast and SHOUTcast alike, so a test of the connection logic needs
a socket and an encoder stdout that are both fakes. Nothing here opens a real
socket or starts a process.
"""

from __future__ import annotations

import threading


class FakeSocket:
    """A source connection that takes everything and says nothing."""

    def __init__(self) -> None:
        self.sent = bytearray()
        self.closed = False

    def sendall(self, data: bytes) -> None:
        self.sent += data

    def close(self) -> None:
        self.closed = True


class PipeOut:
    """An encoder's standard output: plenty of audio once, then it waits for ``end()``."""

    def __init__(self, first: int = 1_000_000) -> None:
        self._first = first
        self._ended = threading.Event()

    def read(self, _size: int) -> bytes:
        if self._first:
            chunk, self._first = b"\0" * self._first, 0
            return chunk
        self._ended.wait()
        return b""

    def end(self) -> None:
        self._ended.set()


def use_fake_login(monkeypatch, stream) -> list[FakeSocket]:
    """Make every login of *stream*'s main server return a FakeSocket (returned list)."""
    sockets: list[FakeSocket] = []

    def login() -> FakeSocket:
        sockets.append(FakeSocket())
        return sockets[-1]

    monkeypatch.setattr(stream, "_shoutcast_login", login)
    from quill.platform.windows import live_stream_connection

    monkeypatch.setattr(live_stream_connection, "source_login", lambda *_a, **_k: login())
    return sockets
