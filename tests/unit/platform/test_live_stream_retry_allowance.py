"""A live-stream connection that is back on air gets its retry allowance back (#2720).

Fake sockets, fake encoders and fake owners only: nothing is spawned, nothing
connects and nothing is broadcast.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")  # the mixer's extra, imported by the connection module
from quill.platform.windows import live_stream_connection as lsc  # noqa: E402
from quill.platform.windows.live_stream_air import ACCEPTED_SECONDS  # noqa: E402


def _settings(**fields: object) -> SimpleNamespace:
    base = {"host": "radio.example", "secure": False, "kind": "shoutcast"}
    return SimpleNamespace(**{**base, **fields})


def _owner(popen) -> SimpleNamespace:
    return SimpleNamespace(
        ffmpeg="ffmpeg",
        _popen=popen,
        on_event=lambda *_a: None,
        copy_note=lambda sentence, _conn: sentence,
    )


def test_the_retry_allowance_starts_over_once_the_stream_is_on_air_again() -> None:
    connection = lsc.StreamConnection(
        _owner(lambda *_a, **_k: None),
        _settings(kind="icecast"),
        "secret",  # type: ignore[arg-type]
    )
    progress = SimpleNamespace(accepted_seconds=lambda counted_bytes: ACCEPTED_SECONDS + 5.0)
    connection._progress = progress  # type: ignore[assignment]
    connection.reconnects = 3
    connection._check_on_air(progress)  # type: ignore[arg-type]
    assert connection.on_air
    assert connection.reconnects == 0, "a show that dropped three times and recovered starts fresh"


@pytest.mark.parametrize("kind", ["icecast", "shoutcast"])
def test_login_closes_once_on_receive_timeout(monkeypatch, kind) -> None:
    timeout = TimeoutError("fake receive timeout")
    closed = []

    def recv(_size):
        raise timeout

    def close():
        closed.append(True)
        raise OSError("fake close error")

    sock = SimpleNamespace(sendall=lambda _data: None, recv=recv, close=close)
    monkeypatch.setattr(lsc, "_dial", lambda _settings, _port: sock)
    with pytest.raises(lsc.StreamingError, match="fake receive timeout") as caught:
        lsc.source_login(lsc.StreamSettings(kind=kind, host="radio.example"), "test-only")
    assert caught.value.__cause__ is timeout
    assert closed == [True]


def test_encoder_launch_error_keeps_the_watcher_retrying() -> None:
    events = []
    sockets = []

    def login():
        sock = SimpleNamespace(closed=False)
        sock.close = lambda: setattr(sock, "closed", True)
        sockets.append(sock)
        return sock

    def popen(*_args, **_kwargs):
        raise OSError("fake encoder launch error")

    owner = _owner(popen)
    owner._first_wait = owner._tick = 0
    owner.on_event = lambda message, failure: events.append((message, failure))
    settings = lsc.StreamSettings(host="radio.example", reconnect_tries=2)
    connection = lsc.StreamConnection(owner, settings, "test-only", login=login)

    # Run the real watcher synchronously with zero wait; no scheduler or clock race.
    connection._watch()

    assert connection.reconnects == 2
    assert len(sockets) == 2 and all(sock.closed for sock in sockets)
    assert events.count(("The stream could not restart its encoder.", True)) == 2
    assert connection.ended == "The stream could not reconnect."
