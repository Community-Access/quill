"""The loopback OAuth redirect receiver, driven with a real local socket."""

from __future__ import annotations

import socket
import threading

import pytest

from quill.core.spotify.auth_callback import CallbackServer, SpotifyCallbackError


def _send_redirect(port: int, query: str) -> None:
    request = f"GET /callback?{query} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        sock.sendall(request.encode())
        try:
            sock.recv(1024)  # let the server finish writing its reply
        except OSError:
            pass


def _run_wait(server: CallbackServer, out: dict[str, object], timeout: float = 5.0) -> None:
    try:
        out["code"] = server.wait(timeout=timeout)
    except Exception as error:  # noqa: BLE001 - captured for the assertion
        out["error"] = error


def test_returns_code_on_matching_state() -> None:
    server = CallbackServer("STATE123", port=0)
    out: dict[str, object] = {}
    thread = threading.Thread(target=_run_wait, args=(server, out))
    thread.start()
    _send_redirect(server.port, "code=auth-code-xyz&state=STATE123")
    thread.join(5)
    assert out.get("code") == "auth-code-xyz"


def test_state_mismatch_is_never_accepted() -> None:
    server = CallbackServer("EXPECTED", port=0)
    out: dict[str, object] = {}
    thread = threading.Thread(target=_run_wait, args=(server, out, 1.0))
    thread.start()
    _send_redirect(server.port, "code=abc&state=WRONG")
    thread.join(5)
    assert "code" not in out
    assert isinstance(out.get("error"), SpotifyCallbackError)


def test_a_bad_state_callback_does_not_end_the_wait() -> None:
    """#4694 row 44: a stray redirect is ignored; the real one still signs in."""
    server = CallbackServer("EXPECTED", port=0)
    out: dict[str, object] = {}
    thread = threading.Thread(target=_run_wait, args=(server, out))
    thread.start()
    _send_redirect(server.port, "code=forged&state=WRONG")
    _send_redirect(server.port, "code=real-code&state=EXPECTED")
    thread.join(5)
    assert out.get("code") == "real-code"


def test_missing_code_is_rejected() -> None:
    server = CallbackServer("STATE", port=0)
    out: dict[str, object] = {}
    thread = threading.Thread(target=_run_wait, args=(server, out))
    thread.start()
    _send_redirect(server.port, "state=STATE")
    thread.join(5)
    assert isinstance(out.get("error"), SpotifyCallbackError)


def test_error_param_is_reported() -> None:
    server = CallbackServer("STATE", port=0)
    out: dict[str, object] = {}
    thread = threading.Thread(target=_run_wait, args=(server, out))
    thread.start()
    _send_redirect(server.port, "state=STATE&error=access_denied")
    thread.join(5)
    assert isinstance(out.get("error"), SpotifyCallbackError)
    assert "access_denied" in str(out["error"])


def test_timeout_raises() -> None:
    server = CallbackServer("STATE", port=0)
    with pytest.raises(SpotifyCallbackError):
        server.wait(timeout=0.3)  # nothing ever arrives


def test_a_cancelled_wait_stops_listening_promptly() -> None:
    """#4703 Row 19: closing the sign-in window ends the wait and frees the port."""
    server = CallbackServer("STATE", port=0)
    port = server.port
    stop = threading.Event()
    out: dict[str, object] = {}

    def run() -> None:
        try:
            out["code"] = server.wait(timeout=30, cancelled=stop.is_set)
        except Exception as error:  # noqa: BLE001 - captured for the assertion
            out["error"] = error

    thread = threading.Thread(target=run)
    thread.start()
    stop.set()
    thread.join(5)  # far less than the 30 s it would otherwise wait
    assert not thread.is_alive()
    assert isinstance(out.get("error"), SpotifyCallbackError)
    assert "cancelled" in str(out["error"])
    with socket.socket() as probe:  # the listener is gone: nothing accepts
        probe.settimeout(1)
        assert probe.connect_ex(("127.0.0.1", port)) != 0
