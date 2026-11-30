"""SSRF guard for Quillin ``fetch`` (extracted from ``host.py``, GATE-11)."""

from __future__ import annotations

import ipaddress
import socket
import urllib.parse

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
        if is_loopback and ip.is_loopback:
            continue
        if (
            ip.is_private
            or ip.is_link_local
            or ip.is_loopback
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            return f"host {host} resolves to a blocked address ({addr})"
    return None
