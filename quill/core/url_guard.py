"""Check a web address that came from data nobody here wrote (family #3845).

A directory entry, a sitemap, a playlist or a feed can hold any string where an
address belongs: ``file://server/share`` (Windows sends the user's NTLM hash to
that server), ``javascript:``, ``data:``, a custom protocol handler. Anything a
player, ffmpeg or the browser is handed from such data goes through here first.

wx-free, strict-typed.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

__all__ = ["host_matches", "is_http_url", "web_url"]

_UNSAFE = re.compile(r"[\x00-\x20\x7f-\x9f\\]")
_MAX_CHARS = 4096


def web_url(value: object, *, https_only: bool = False) -> str:
    """*value* when it is a plain http(s) address, else ``""``.

    Refused: any other scheme, an address with a user name or password, control
    characters, spaces or backslashes, no host, and anything over 4096
    characters.
    """
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > _MAX_CHARS or _UNSAFE.search(text):
        return ""
    try:
        parts = urlsplit(text)
        host = parts.hostname
        parts.port  # noqa: B018 - raises ValueError for a junk port
    except ValueError:
        return ""
    scheme = parts.scheme.lower()
    if scheme not in (("https",) if https_only else ("http", "https")):
        return ""
    if not host or "@" in parts.netloc:
        return ""
    return text


def is_http_url(value: object) -> bool:
    """True when :func:`web_url` accepts *value*."""
    return bool(web_url(value))


def host_matches(url: str, *domains: str) -> bool:
    """True when *url*'s host is one of *domains* or a subdomain of one."""
    try:
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    return any(host == d or host.endswith("." + d) for d in domains)
