"""Redirect-safe opening of an update download (#2328).

``urlopen`` follows a 30x to any ``http``/``https`` URL, and the trusted-host
check in :mod:`quill.core.updates` used to run on the starting URL only. Every
hop is now re-checked: https only, and either a trusted update host or one of
GitHub's release CDN hosts.
"""

from __future__ import annotations

from http.client import HTTPMessage
from typing import IO, Any
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

#: Hosts GitHub redirects a release asset to, besides the trusted update hosts.
RELEASE_CDN_HOSTS = frozenset({
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
    "github-releases.githubusercontent.com",
})


class ValidatingRedirectHandler(HTTPRedirectHandler):
    """Refuses a redirect that leaves https or the trusted/GitHub-CDN hosts."""

    def redirect_request(
        self,
        req: Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> Request | None:
        from quill.core.updates import _trusted_update_hosts

        parsed = urlparse(newurl)
        host = (parsed.hostname or "").lower()
        if parsed.scheme.lower() != "https":
            raise ValueError("An update download was redirected to a non-HTTPS address.")
        if host not in RELEASE_CDN_HOSTS and host not in _trusted_update_hosts():
            raise ValueError(f"An update download was redirected to an untrusted host: {host}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def open_validating_redirects(request: Request, timeout: float) -> Any:
    from quill.core.net import verified_ssl_context

    opener = build_opener(ValidatingRedirectHandler(), HTTPSHandler(context=verified_ssl_context()))
    return opener.open(request, timeout=timeout)
