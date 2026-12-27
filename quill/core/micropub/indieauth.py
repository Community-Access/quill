"""The browser sign-in for Micropub: IndieAuth, with PKCE and a loopback redirect.

https://indieauth.spec.indieweb.org/ -- QUILL is a public client, so there is
no client secret to keep: the authorization request is bound to this run by a
PKCE S256 challenge (:mod:`quill.core.auth.pkce`) and a random ``state``.

The redirect comes back to a one-time listener on ``127.0.0.1``
(:class:`quill.core.wordpress.signin_loopback.LoopbackListener`, the one
WordPress sign-in uses and the listening-sockets gate already classifies as
``loopback``): a random free port, one request on one path, then it stops.
The client id is that listener's own root, ``http://127.0.0.1:<port>/``, so the
redirect is on the client id's host, as the spec requires; IndieAuth names the
loopback address as one a client id may use.

This module only builds the request and reads the redirect. The two network
steps -- discovery and the code exchange -- are :mod:`quill.core.micropub.api`.

No ``wx``.
"""

from __future__ import annotations

import secrets
import urllib.parse
from dataclasses import dataclass

from quill.core.auth.pkce import generate_pkce_pair
from quill.core.micropub.api import MicropubEndpoints, MicropubError, display_host

__all__ = ["REDIRECT_PATH", "SCOPE", "IndieAuthRequest", "begin", "code_from_redirect"]

#: Where the browser comes back to on the loopback listener.
REDIRECT_PATH = "/micropub-done"
#: Creating posts (drafts included) is all QUILL asks for.
SCOPE = "create"


@dataclass(frozen=True, slots=True)
class IndieAuthRequest:
    """One sign-in in progress: the page to open, and what checks its answer."""

    url: str
    state: str
    code_verifier: str
    client_id: str
    redirect_uri: str
    token_endpoint: str
    me: str


def begin(endpoints: MicropubEndpoints, me: str, redirect_uri: str) -> IndieAuthRequest:
    """The authorization URL for *me*, to open in the browser. Raises when the
    site names no IndieAuth endpoints, with the sentence that says to use a token."""
    if not endpoints.authorization or not endpoints.token:
        raise MicropubError(
            f"{display_host(me)} does not offer browser sign-in. "
            "Paste an app token from your site instead."
        )
    parts = urllib.parse.urlparse(redirect_uri)
    client_id = f"{parts.scheme}://{parts.netloc}/"
    pkce = generate_pkce_pair()
    state = secrets.token_urlsafe(24)
    query = urllib.parse.urlencode({
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "state": state,
        "code_challenge": pkce.challenge,
        "code_challenge_method": pkce.method,
        "scope": SCOPE,
        "me": me,
    })
    joiner = "&" if urllib.parse.urlparse(endpoints.authorization).query else "?"
    return IndieAuthRequest(
        url=endpoints.authorization + joiner + query,
        state=state,
        code_verifier=pkce.verifier,
        client_id=client_id,
        redirect_uri=redirect_uri,
        token_endpoint=endpoints.token,
        me=me,
    )


def code_from_redirect(request: IndieAuthRequest, received_url: str) -> str:
    """The one-time code from the redirect, after checking it answers *request*."""
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(received_url).query))
    host = display_host(request.me)
    if query.get("state") != request.state:
        raise MicropubError(
            "The browser came back with an answer to a different sign-in. Try again."
        )
    if query.get("error"):
        if query["error"] == "access_denied":
            raise MicropubError(f"You did not let QUILL post to {host}. Nothing was saved.")
        raise MicropubError(f"{host} did not finish the sign-in. Try again, or paste an app token.")
    code = query.get("code", "").strip()
    if not code:
        raise MicropubError(f"{host} did not finish the sign-in. Try again, or paste an app token.")
    return code
