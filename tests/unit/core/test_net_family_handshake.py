"""Every QUILL handshake behaves like a browser's (podcastfix.md items 1-4).

The shared context (:func:`quill.core.net.verified_ssl_context`) sends the
server name in lower case, says ALPN ``http/1.1``, and tries the name's next
address when one resets the handshake -- but only when the socket is
connected to one of that name's own addresses, never through a proxy.
No network: the handshake underneath is faked.
"""

from __future__ import annotations

import socket
import ssl
from typing import Any

import pytest
import truststore

from quill.core import net


class _Sock:
    def __init__(self, peer: tuple[str, int] = ("2600::1", 443)) -> None:
        self.peer = peer
        self.closed = False

    def getpeername(self) -> tuple[str, int]:
        return self.peer

    def gettimeout(self) -> float:
        return 20.0

    def settimeout(self, _t: object) -> None:
        pass

    def connect(self, address: tuple[str, int]) -> None:
        self.peer = address

    def close(self) -> None:
        self.closed = True


def _addresses(*hosts: str) -> Any:
    def lookup(_name: str, port: int, **_kw: object) -> list[tuple[Any, ...]]:
        return [
            (socket.AF_INET6 if ":" in h else socket.AF_INET, socket.SOCK_STREAM, 6, "", (h, port))
            for h in hosts
        ]

    return lookup


@pytest.fixture
def handshakes(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    """(peer address, server name) of every handshake; ones to 2600::1 reset."""
    seen: list[tuple[str, str]] = []

    def fake_wrap(self: Any, sock: Any, server_hostname: str | None = None, **_kw: Any) -> Any:
        seen.append((sock.peer[0], server_hostname or ""))
        if sock.peer[0] == "2600::1":
            raise ConnectionResetError(10054, "reset")
        if sock.peer[0] == "6.6.6.6":
            raise ssl.SSLCertVerificationError("certificate verify failed")
        return sock

    monkeypatch.setattr(truststore.SSLContext, "wrap_socket", fake_wrap)
    monkeypatch.setattr(net.socket, "socket", lambda *_a, **_k: _Sock(("0.0.0.0", 0)))
    return seen


def test_the_name_goes_out_in_lower_case(handshakes: list[tuple[str, str]]) -> None:
    """https://www.EyesOnSuccess.net/feed failed in Cast while curl read it."""
    net.verified_ssl_context().wrap_socket(
        _Sock(("1.2.3.4", 443)), server_hostname="www.EyesOnSuccess.net"
    )
    assert handshakes == [("1.2.3.4", "www.eyesonsuccess.net")]


def test_a_reset_moves_on_to_the_names_next_address(
    handshakes: list[tuple[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(net.socket, "getaddrinfo", _addresses("2600::1", "1.2.3.4"))
    result = net.verified_ssl_context().wrap_socket(
        _Sock(("2600::1", 443)), server_hostname="rss.buzzsprout.com"
    )
    assert result.peer == ("1.2.3.4", 443)
    assert [peer for peer, _name in handshakes] == ["2600::1", "1.2.3.4"]


def test_through_a_proxy_it_never_goes_anywhere_else(
    handshakes: list[tuple[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The socket is connected to the proxy, not to one of the name's addresses."""
    monkeypatch.setattr(net.socket, "getaddrinfo", _addresses("9.9.9.9", "1.2.3.4"))
    with pytest.raises(ConnectionResetError):
        net.verified_ssl_context().wrap_socket(
            _Sock(("2600::1", 443)), server_hostname="rss.buzzsprout.com"
        )
    assert len(handshakes) == 1


def test_a_pinned_context_never_goes_anywhere_else(
    handshakes: list[tuple[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(net.socket, "getaddrinfo", _addresses("2600::1", "1.2.3.4"))
    context = net.verified_ssl_context()
    context.address_fallback = False  # type: ignore[attr-defined]
    with pytest.raises(ConnectionResetError):
        context.wrap_socket(_Sock(("2600::1", 443)), server_hostname="x.example")
    assert len(handshakes) == 1


def test_a_certificate_failure_is_not_retried(
    handshakes: list[tuple[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(net.socket, "getaddrinfo", _addresses("6.6.6.6", "1.2.3.4"))
    with pytest.raises(ssl.SSLCertVerificationError):
        net.verified_ssl_context().wrap_socket(_Sock(("6.6.6.6", 443)), server_hostname="x.example")
    assert len(handshakes) == 1


def test_every_address_failing_raises_the_first_error(
    handshakes: list[tuple[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(net.socket, "getaddrinfo", _addresses("2600::1"))
    with pytest.raises(ConnectionResetError):
        net.verified_ssl_context().wrap_socket(_Sock(("2600::1", 443)), server_hostname="x.example")


def test_the_context_still_verifies() -> None:
    context = net.verified_ssl_context()
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True
    assert isinstance(context, truststore.SSLContext)
