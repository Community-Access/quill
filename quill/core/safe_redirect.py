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

from typing import Any
from urllib.request import Request
from urllib.request import urlopen as _urlopen

__all__ = ["CREDENTIAL_HEADERS", "Request", "keep_credentials_here", "urlopen"]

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
