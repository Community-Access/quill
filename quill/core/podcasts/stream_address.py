"""An episode's final address, for a player that gives up on long redirect chains.

Podcast episode links are often a chain of measurement prefixes (podtrac,
pdst.fm, swap.fm, ...) in front of the host that holds the audio. FFmpeg's
HTTP reader -- which libmpv streams through, and which the Sound Enhancements
relay runs -- follows at most 8 redirects, so a 10-hop chain that Cast's own
downloads follow (``feed_auth.EPISODE_MAX_REDIRECTS``, 15) will not stream.
The December 2026 field check found one: "loading failed" in libmpv and
"I/O error" in FFmpeg on the original address, and both played the final one.

:func:`final_address` follows the chain once through the connection Cast's
downloads use -- the reviewed egress site, with its private-network and
scheme checks and its listener-set redirect limit -- reading one kilobyte,
and returns where it ended. The caller only asks for a public episode: no
sign-in is ever attached here, and a private feed is never resolved.
"""

from __future__ import annotations

import urllib.parse
import urllib.request

from quill.core import http_client

__all__ = ["final_address"]

_TIMEOUT = 15


def final_address(url: str, *, timeout: float = _TIMEOUT) -> str:
    """Where *url*'s redirect chain ends, or "" when it could not be followed.

    Only an ``http(s)`` address with no user name or password in it is
    followed; anything else returns "" without touching the network.
    """
    parts = urllib.parse.urlsplit(str(url or ""))
    if parts.scheme not in ("http", "https") or parts.username or parts.password:
        return ""
    from quill.core.podcasts import feed_auth

    request = urllib.request.Request(
        url, headers={"User-Agent": http_client.podcast_user_agent(), "Range": "bytes=0-1023"}
    )
    try:
        with feed_auth.urlopen_auth_safe(request, timeout=timeout, enclosure=True) as response:
            response.read(1024)
            return str(response.geturl() or "")
    except Exception:  # noqa: BLE001 - "could not follow it" is the whole answer
        return ""
