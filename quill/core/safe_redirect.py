"""Keep a credential on the host it was meant for (review #2233).

``urllib``'s redirect handler copies every request header to the redirect
target, so a site, CDN or captive portal that answers 301/302/307/308 with
another host (or ``http://``) receives the ``Authorization`` header -- an
application password, an API key -- in clear. The handler does *not* copy
*unredirected* headers, so moving the credential headers there is a complete fix
that needs no custom opener: the request still carries them to the host it was
built for, and a redirect fails with an authentication error instead of
leaking the secret.
"""

from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request
from typing import Any
from urllib.request import Request
from urllib.request import urlopen as _urlopen

from quill.core.net_read import read_capped

__all__ = [
    "CREDENTIAL_HEADERS",
    "Request",
    "keep_credentials_here",
    "no_downgrade_urlopen",
    "read_capped",
    "urlopen",
]

#: Header names (lower case) that carry a credential.
CREDENTIAL_HEADERS = frozenset({
    "authorization",
    "x-api-key",
    "x-goog-api-key",
    "x-auth-token",
    "cookie",
    "proxy-authorization",
})


def keep_credentials_here(request: Request) -> Request:
    """Move *request*'s credential headers so a redirect cannot forward them."""
    for name in list(request.headers):
        if name.lower() in CREDENTIAL_HEADERS:
            value = request.headers.pop(name)
            request.add_unredirected_header(name, value)
    return request


def urlopen(request: Request, *args: Any, **kwargs: Any) -> Any:
    """the standard ``urlopen`` after :func:`keep_credentials_here` -- a drop-in replacement."""
    return _urlopen(keep_credentials_here(request), *args, **kwargs)


class _StayOnHttps(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to http(s), and never from https down to http."""

    def redirect_request(  # type: ignore[no-untyped-def,override]
        self, req, fp, code, msg, headers, newurl
    ):
        old = urllib.parse.urlsplit(req.full_url).scheme.lower()
        new = urllib.parse.urlsplit(newurl).scheme.lower()
        if new not in ("http", "https") or (old == "https" and new != "https"):
            raise urllib.error.HTTPError(
                req.full_url, code, "Refused a redirect to an insecure address", headers, fp
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def no_downgrade_urlopen(request: Request, *args: Any, **kwargs: Any) -> Any:
    """Like :func:`urlopen`, and a redirect may not leave https or leave http(s).

    For a client whose address starts as https: a published playlist or a
    browse tree must not be downgraded to plain text by a redirect.
    """
    from quill.core.net import verified_ssl_context

    context = kwargs.pop("context", None) or verified_ssl_context()
    handlers: list[Any] = [_StayOnHttps(), urllib.request.HTTPSHandler(context=context)]
    opener = urllib.request.build_opener(*handlers)
    return opener.open(keep_credentials_here(request), *args, **kwargs)
