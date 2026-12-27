"""A blog's address as a person types it, made into one a publishing client can use.

Shared by the blog providers in the publishing registry -- WriteFreely, Micropub
and Ghost -- so the rule about plain ``http`` is written once: an address with
no scheme gets ``https``, and ``http`` is accepted only for this computer or a
private-network address (the rule WordPress publishing keeps), because anything
else would send a password, token or key unprotected.

:func:`parse_site_address` raises :class:`SiteAddressError` with a *kind*
rather than a sentence, so each provider says it in its own words.

No ``wx``.
"""

from __future__ import annotations

import ipaddress
import urllib.parse

from quill.core.error_codes import CodedError

__all__ = [
    "SiteAddressError",
    "display_host",
    "is_local_host",
    "parse_site_address",
]


class SiteAddressError(CodedError):
    """The address cannot be used. ``kind`` is ``empty``, ``invalid`` or ``http``."""

    code = "QUILL-PUBLISH-SITE-ADDRESS"

    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


def parse_site_address(raw: str, *, keep_path: bool) -> str:
    """``scheme://host[:port]``, plus the path when *keep_path*, or raise.

    With *keep_path* a trailing slash is dropped except at the root, and a query
    or fragment never survives: ``example.com/blog/?x#y`` gives
    ``https://example.com/blog``.
    """
    value = (raw or "").strip()
    if not value:
        raise SiteAddressError("empty")
    if "://" not in value:
        value = "https://" + value
    parsed = urllib.parse.urlparse(value)
    scheme = parsed.scheme.lower()
    try:
        host = (parsed.hostname or "").lower()
        port = parsed.port
    except ValueError:
        host, port = "", None
    if scheme not in ("http", "https") or not host or " " in host:
        raise SiteAddressError("invalid")
    if scheme == "http" and not is_local_host(host):
        raise SiteAddressError("http")
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc += f":{port}"
    path = parsed.path.rstrip("/") if keep_path else ""
    return f"{scheme}://{netloc}{path}"


def display_host(url: str) -> str:
    """``example.com`` for ``https://example.com/blog``: how a place is named aloud."""
    return urllib.parse.urlparse(url).netloc or url


def is_local_host(host: str) -> bool:
    """``localhost`` or a literal loopback/private address -- never a prefix match."""
    bare = host.strip("[]").lower()
    if bare == "localhost" or bare.endswith(".localhost"):
        return True
    try:
        address = ipaddress.ip_address(bare)
    except ValueError:
        return False
    return address.is_loopback or address.is_private
