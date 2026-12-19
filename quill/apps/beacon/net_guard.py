"""SSRF guards for user-supplied outbound URLs in Quill Beacon.

Beacon fetches feed / chapter URLs that come straight from user input or an
imported OPML file. Without a guard, a URL like ``http://169.254.169.254/…``
(cloud metadata) or ``http://127.0.0.1:…/`` would be fetched against the
local network. :func:`validate_public_url` enforces an http(s) scheme and
refuses hosts that resolve to a private, loopback, link-local, or otherwise
non-public address. :func:`read_capped` bounds the response body so a tiny
request cannot stream gigabytes into memory.

Feeds, chapters and link-health checks are read through :func:`get_public`,
which hands the request to :func:`quill.core.net_public.fetch` (#4695 C205):
every redirect hop is checked again and the connection is pinned to the
address that was checked, so neither a redirect nor a DNS answer that changes
between check and connect can reach this computer or the home network.

wx-free and unit-testable.
"""

from __future__ import annotations

import ipaddress
import socket
import urllib.parse
from typing import Any

_ALLOWED_SCHEMES = frozenset({"http", "https"})

#: Cap on a fetched body (feeds/chapters are small; 25 MiB is generous).
MAX_RESPONSE_BYTES = 25 * 1024 * 1024


class UnsafeUrlError(ValueError):
    """Raised when a user-supplied URL targets a disallowed scheme or host."""


def _address_is_public(raw_ip: str) -> bool:
    try:
        ip = ipaddress.ip_address(raw_ip)
    except ValueError:
        return False
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def validate_public_url(url: str) -> str:
    """Return *url* unchanged if it is a public http(s) target, else raise.

    Raises :class:`UnsafeUrlError` for a non-http(s) scheme, a missing host,
    a host that will not resolve, or any resolved address that is private /
    loopback / link-local / reserved (blocking cloud-metadata and intranet
    SSRF targets).
    """
    parts = urllib.parse.urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme not in _ALLOWED_SCHEMES:
        raise UnsafeUrlError(f"Only http/https URLs are allowed, not {scheme or 'empty'!r}.")
    host = parts.hostname
    if not host:
        raise UnsafeUrlError("URL has no host.")
    port = parts.port or (443 if scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise UnsafeUrlError(f"Could not resolve host {host!r}.") from exc
    for info in infos:
        raw_ip = info[4][0]
        if not isinstance(raw_ip, str):
            raise UnsafeUrlError("Refusing to fetch a host with an unsupported address.")
        if not _address_is_public(raw_ip):
            raise UnsafeUrlError(
                f"Refusing to fetch a non-public address ({raw_ip}) for host {host!r}."
            )
    return url


def read_capped(resp: Any, *, limit: int = MAX_RESPONSE_BYTES) -> bytes:
    """Read a ``requests`` response body, aborting past *limit* bytes."""
    chunks: list[bytes] = []
    total = 0
    for chunk in resp.iter_content(chunk_size=65536):
        if not chunk:
            continue
        total += len(chunk)
        if total > limit:
            raise UnsafeUrlError(f"Response exceeded the {limit}-byte cap.")
        chunks.append(chunk)
    return b"".join(chunks)


def get_public(
    url: str, *, timeout: float = 20.0, limit: int = MAX_RESPONSE_BYTES, truncate: bool = False
) -> Any:
    """GET *url* from the public internet only, at most *limit* bytes.

    Returns :class:`quill.core.net_public.HttpReply`. Raises
    :class:`UnsafeUrlError` when the address, or any address a redirect names,
    is not a public http(s) one or the body is larger than *limit* (unless
    *truncate*, when only the first *limit* bytes are read and kept);
    ``urllib.error.HTTPError`` for a 4xx or 5xx answer.
    """
    from quill.core.net_public import RefusedAddress, fetch

    validate_public_url(url)
    try:
        reply = fetch(url, max_bytes=limit + 1, timeout=timeout, deadline_seconds=timeout * 3)
    except RefusedAddress as exc:
        raise UnsafeUrlError(f"Refused {url}: {exc}") from exc
    if len(reply.body) > limit and not truncate:
        raise UnsafeUrlError(f"Response exceeded the {limit}-byte cap.")
    return reply


def reply_text(reply: Any) -> str:
    """The body of *reply* as text, in the charset its Content-Type names."""
    import re

    content_type = ""
    for key, value in dict(reply.headers).items():
        if key.lower() == "content-type":
            content_type = str(value)
    found = re.search(r"charset=([\w.\-]+)", content_type, re.IGNORECASE)
    try:
        return bytes(reply.body).decode(found.group(1) if found else "utf-8", errors="replace")
    except LookupError:
        return bytes(reply.body).decode("utf-8", errors="replace")
