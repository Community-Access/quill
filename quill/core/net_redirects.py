"""Redirects that cannot carry a credential somewhere it was not meant to go.

``urllib`` follows redirects by itself and copies every request header, so an
``Authorization`` header (or a cookie, or an API key header) written for one host
is replayed to whatever host the first one points at, including a plain-HTTP
address. A CDN or a hostile server is enough to leak a token that way.

:class:`SafeRedirectHandler` is the one fix, for every client that talks to a
host it trusts with a secret:

* only ``http`` and ``https`` are followed (never ``file:``, ``ftp:``, ``data:``);
* ``https`` never redirects to ``http``;
* when the scheme, host or port changes, the credential headers are removed, and a
  request that carries a body (a POST or PUT with a key in it) is not re-sent;
* at most :data:`MAX_REDIRECTS` hops.

Use it where a client builds an opener::

    opener = urllib.request.build_opener(SafeRedirectHandler(), HTTPSHandler(context=ctx))

Clients that fetch a URL taken from *untrusted* data (a feed, a directory, a
sitemap) should use :mod:`quill.core.net_public` instead, which also refuses
private addresses.
"""

from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request
from typing import Any

__all__ = ["CREDENTIAL_HEADERS", "MAX_REDIRECTS", "SafeRedirectHandler", "same_origin"]

MAX_REDIRECTS = 5

#: Header names (lower case) that carry a secret and must not follow a redirect off-origin.
CREDENTIAL_HEADERS = frozenset({
    "authorization",
    "proxy-authorization",
    "cookie",
    "x-api-key",
    "api-key",
    "x-goog-api-key",
    "xi-api-key",
    "x-auth-token",
})


def _origin(url: str) -> tuple[str, str, int | None]:
    parts = urllib.parse.urlsplit(url)
    port = parts.port
    if port is None:
        port = {"http": 80, "https": 443}.get(parts.scheme.lower())
    return parts.scheme.lower(), (parts.hostname or "").lower(), port


def same_origin(first: str, second: str) -> bool:
    """Whether two URLs share scheme, host and port."""
    return _origin(first) == _origin(second)


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follow redirects without ever replaying a credential to another origin."""

    max_redirections = MAX_REDIRECTS
    max_repeats = MAX_REDIRECTS

    def redirect_request(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        target = urllib.parse.urljoin(req.full_url, newurl)
        old_scheme, _old_host, _old_port = _origin(req.full_url)
        new_scheme = urllib.parse.urlsplit(target).scheme.lower()
        if new_scheme not in ("http", "https"):
            raise urllib.error.HTTPError(
                req.full_url,
                code,
                f"refused a redirect to a {new_scheme or 'schemeless'} address",
                headers,
                None,
            )
        if old_scheme == "https" and new_scheme != "https":
            raise urllib.error.HTTPError(
                req.full_url,
                code,
                "refused a redirect from https to http",
                headers,
                None,
            )
        crossing = not same_origin(req.full_url, target)
        if crossing and req.data is not None:
            # 307/308 would re-send the body (which may hold a key) to the new origin.
            raise urllib.error.HTTPError(
                req.full_url,
                code,
                "refused to re-send a request body to another host",
                headers,
                None,
            )
        follow = super().redirect_request(req, fp, code, msg, headers, target)  # type: ignore[arg-type]
        if follow is None or not crossing:
            return follow
        for store in (follow.headers, follow.unredirected_hdrs):
            for name in [n for n in store if n.lower() in CREDENTIAL_HEADERS]:
                del store[name]
        return follow
