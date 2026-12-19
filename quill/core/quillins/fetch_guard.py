"""SSRF guard for Quillin ``fetch`` (extracted from ``host.py``, GATE-11)."""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
import urllib.parse
import urllib.request
from typing import Any

from quill.core.error_codes import CodedError

_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "[::1]"})


def _resolve_addresses(host: str) -> list[str]:
    """Best-effort resolve ``host`` to IP strings.

    A literal IP resolves to itself; a hostname is resolved via DNS, and a
    resolution failure returns ``[]`` (the actual fetch will then fail on its
    own — we never *block* purely because DNS was unavailable, so offline unit
    tests that pass a public hostname are unaffected).
    """

    try:
        ipaddress.ip_address(host)
        return [host]
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return []
    return [str(info[4][0]) for info in infos]


def _address_blocked(ip: ipaddress.IPv4Address | ipaddress.IPv6Address, *, loopback: bool) -> bool:
    if loopback and ip.is_loopback:
        return False
    return bool(
        ip.is_private
        or ip.is_link_local
        or ip.is_loopback
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def blocked_fetch_reason(url: str) -> str | None:
    """Return why ``url`` is an unsafe Quillin fetch target, or ``None`` if safe.

    SSRF hardening (finding: host.py fetch had no scheme/IP guards): require
    https for any non-loopback host, and block private, link-local (incl. the
    169.254.169.254 cloud-metadata address), loopback-masquerading, reserved and
    multicast destinations. Loopback over http is allowed so a Quillin can reach
    a genuine local helper service, matching the rest of QUILL's networking.
    """

    try:
        parsed = urllib.parse.urlparse(url)
    except ValueError:
        return "malformed URL"
    scheme = (parsed.scheme or "").lower()
    host = parsed.hostname or ""
    if not host:
        return "URL has no host"
    if scheme not in ("http", "https"):
        return f"unsupported URL scheme {scheme!r} (only http/https allowed)"
    is_loopback = host.lower() in _LOOPBACK_HOSTS
    if scheme != "https" and not is_loopback:
        return "a non-loopback fetch must use https"
    for addr in _resolve_addresses(host):
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if _address_blocked(ip, loopback=is_loopback):
            return f"host {host} resolves to a blocked address ({addr})"
    return None


class FetchRefused(CodedError):
    """The fetch target cannot be vetted, so nothing was sent."""

    code = "QUILL-CORE-QUILLIN-FETCH-REFUSED"


def vetted_address(url: str) -> str:
    """The one address a fetch of *url* may connect to, resolved exactly once.

    :func:`blocked_fetch_reason` judges the host, but urllib would resolve it
    again when it connects, and a DNS answer that changes between the two
    (rebinding) would reach an address nobody vetted (#2708). The fetch
    therefore connects to the address returned here, which is checked in the
    same breath it is resolved. Every address the name resolves to must be
    safe; a name that does not resolve is refused rather than handed to a
    second, unchecked lookup.
    """
    parsed = urllib.parse.urlparse(url)
    host = parsed.hostname or ""
    loopback = host.lower() in _LOOPBACK_HOSTS
    if parsed.scheme.lower() not in ("http", "https") or not host:
        raise FetchRefused("Fetch refused: only http and https addresses can be fetched.")
    if parsed.scheme.lower() != "https" and not loopback:
        raise FetchRefused("Fetch refused: a non-loopback fetch must use https.")
    addresses = _resolve_addresses(host)
    if not addresses:
        raise FetchRefused(f"Fetch refused: {host} could not be resolved.")
    for addr in addresses:
        try:
            ip = ipaddress.ip_address(addr.split("%", 1)[0])
        except ValueError as error:
            raise FetchRefused(f"Fetch refused: {host} resolved to {addr!r}.") from error
        if _address_blocked(ip, loopback=loopback):
            raise FetchRefused(f"Fetch refused: host {host} resolves to a blocked address.")
    return addresses[0]


def _pinned_socket(address: str, port: int, timeout: Any) -> socket.socket:
    return socket.create_connection((address, port), timeout)


class _PinnedHTTPConnection(http.client.HTTPConnection):
    pinned_address = ""

    def connect(self) -> None:
        self.sock = _pinned_socket(self.pinned_address, self.port, self.timeout)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    pinned_address = ""
    pinned_context: ssl.SSLContext | None = None

    def connect(self) -> None:
        sock = _pinned_socket(self.pinned_address, self.port, self.timeout)
        if self.pinned_context is not None:
            context = self.pinned_context
        else:
            from quill.core.net import verified_ssl_context

            context = verified_ssl_context()
        # The certificate is still checked against the host name, not the address.
        self.sock = context.wrap_socket(sock, server_hostname=self.host)


def pinned_handlers(url: str, context: ssl.SSLContext | None) -> list[urllib.request.BaseHandler]:
    """urllib handlers that connect only to :func:`vetted_address` for *url*.

    Raises :class:`FetchRefused` (a ``ValueError``) when the address is unsafe.
    """
    address = vetted_address(url)

    class _HTTPS(_PinnedHTTPSConnection):
        pinned_address = address
        pinned_context = context

    class _HTTP(_PinnedHTTPConnection):
        pinned_address = address

    class _HTTPSHandler(urllib.request.HTTPSHandler):
        def https_open(self, req: Any) -> Any:
            return self.do_open(_HTTPS, req)

    class _HTTPHandler(urllib.request.HTTPHandler):
        def http_open(self, req: Any) -> Any:
            return self.do_open(_HTTP, req)

    return [_HTTPSHandler(), _HTTPHandler()]
