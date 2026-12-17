"""Signing in to Perspective Connect: OAuth 2.1 authorization code + PKCE.

* **Public client.** No secret; the app's client ID comes from its
  :class:`~quill.core.connect.ConnectApp`. An empty one raises
  :class:`ConnectNotSetUpError` before anything opens.
* **PKCE** (S256 only) from :mod:`quill.core.auth.pkce`, and a fresh random
  ``state``. A redirect that does not bring the same ``state`` back is refused
  before its code is exchanged (compared with :func:`hmac.compare_digest`, in
  the listener and again here).
* **``resource``** (RFC 8707) names the API, ``<base>/api``, on the authorize
  URL, the code exchange and every refresh: Perspective Connect requires it.
* **The redirect** lands on a one-shot listener on ``127.0.0.1`` at the app's
  registered port and path, bound *before* the browser opens, so a fast
  redirect cannot arrive to nothing.
* **Tokens** are a :class:`~quill.core.auth.token_bundle.TokenBundle` in the
  :class:`~quill.core.secrets.SecretsManager` under namespace ``connect``, so
  one sign-in covers every family app that shares a client ID. Refresh is five
  minutes before expiry and once more on a 401; the answer replaces both
  tokens. ``invalid_grant`` wipes the namespace and asks for a new sign-in --
  unless another app rotated the refresh token meanwhile, in which case its
  fresh tokens are used. The exchange, refresh and revoke go through the
  reviewed :func:`quill.core.ai.oauth_poster.post_form` (an injected poster).

Nothing here logs a token, a code, a state or a verifier. wx-free.
"""

from __future__ import annotations

import hmac
import html
import http.server
import logging
import secrets
import socket
import threading
import time
from collections.abc import Callable
from typing import Any, Protocol
from urllib.parse import parse_qs, urlencode, urlsplit

from quill.core.auth.flows import AuthRedirect
from quill.core.auth.pkce import generate_pkce_pair
from quill.core.auth.token_bundle import TokenBundle
from quill.core.connect import (
    AUTHORIZE_PATH,
    QUILL_SCAN,
    REVOKE_PATH,
    SCOPE,
    TOKEN_PATH,
    ConnectApp,
    base_url,
    resource_for,
)
from quill.core.connect.errors import (
    NOT_SET_UP_MESSAGE,
    OFFLINE_MESSAGE,
    SIGNED_OUT_MESSAGE,
    ConnectNotSetUpError,
    ConnectOfflineError,
    ConnectSignInError,
    ConnectSignInLocalError,
)
from quill.core.secrets import SecretRef, SecretsManager, default_secrets_manager

logger = logging.getLogger(__name__)

NAMESPACE = "connect"
_TOKENS = SecretRef(NAMESPACE, "tokens")
REFRESH_SKEW_S = 300.0
SIGN_IN_TIMEOUT_S = 300.0

SIGNED_IN_PAGE = "Signed in to Perspective Connect. You can close this tab and return to {app}."
REFUSED_PAGE = "Sign-in did not finish. Return to {app} and try again."
NOT_SIGNED_IN_MESSAGE = "You are not signed in to Perspective Connect."
DID_NOT_SIGN_IN_MESSAGE = "Perspective Connect did not sign you in. Try again."
BROWSER_MESSAGE = "Your web browser could not be opened to sign in to Perspective Connect."

Poster = Callable[[str, "dict[str, str]"], "dict[str, Any]"]
#: Opens the sign-in address in the person's browser; ``False`` means it could not.
BrowserOpener = Callable[[str], object]


class CallbackWaiter(Protocol):
    """Receives the redirect: bound when made, so :attr:`redirect_uri` is real."""

    redirect_uri: str

    def wait(self, timeout: float, cancelled: Callable[[], bool]) -> AuthRedirect | None: ...
    def close(self) -> None: ...


#: ``factory(app, state) -> CallbackWaiter``; the default is :class:`LoopbackListener`.
WaiterFactory = Callable[[ConnectApp, str], CallbackWaiter]


def _default_poster(url: str, fields: dict[str, str]) -> dict[str, Any]:
    from quill.core.ai.oauth_poster import post_form

    return post_form(url, fields)


def new_state() -> str:
    """A fresh, unguessable ``state`` for one sign-in."""
    return secrets.token_urlsafe(32)


def authorization_url(
    base: str, client_id: str, redirect_uri: str, challenge: str, state: str
) -> str:
    """The authorize address with every field the guide requires."""
    query = urlencode({
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "resource": resource_for(base),
        "scope": SCOPE,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    })
    return f"{base.rstrip('/')}{AUTHORIZE_PATH}?{query}"


def _same(a: str, b: str) -> bool:
    return bool(a) and bool(b) and hmac.compare_digest(a.encode(), b.encode())


class LoopbackListener:
    """A one-shot HTTP listener on ``127.0.0.1:<app port><callback path>``.

    Bound in the constructor. A redirect whose ``state`` differs is captured as
    the error ``state_mismatch`` with no code. *port* may be ``0`` in tests.
    """

    def __init__(self, app: ConnectApp, state: str, *, port: int | None = None) -> None:
        self._state = state
        self.captured: AuthRedirect | None = None
        self._done = threading.Event()
        listener = self
        callback = app.callback_path
        app_name = html.escape(app.display_name)

        class _Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802 - http.server API
                request = urlsplit(self.path)
                if request.path != callback:
                    self.send_error(404)
                    return
                query = parse_qs(request.query)
                code = (query.get("code") or [""])[0]
                came_back = (query.get("state") or [""])[0]
                error = (query.get("error") or [""])[0] or ("" if code else "no_code")
                if code and not _same(came_back, listener._state):
                    code, error = "", "state_mismatch"
                listener.captured = AuthRedirect(code=code, state=came_back, error=error)
                text = (SIGNED_IN_PAGE if code else REFUSED_PAGE).format(app=app_name)
                body = (
                    "<!doctype html><html lang=en><meta charset=utf-8>"
                    f"<title>Perspective Connect</title><h1>{text}</h1></html>"
                ).encode()
                self.send_response(200 if code else 400)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                listener._done.set()

            def log_message(self, *_args: object) -> None:  # the query holds the code
                pass

        # The registered ports in order (a test may pass its own, 0 for any).
        ports = app.redirect_ports if port is None else (port,)
        bound: http.server.HTTPServer | None = None
        last: OSError | None = None
        for candidate in ports:
            server = http.server.HTTPServer(
                ("127.0.0.1", candidate), _Handler, bind_and_activate=False
            )
            # A registered port: never share it. SO_REUSEADDR on Windows would
            # let a second listener bind the same port and steal the redirect.
            server.allow_reuse_address = False
            exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
            try:
                if exclusive is not None:
                    server.socket.setsockopt(socket.SOL_SOCKET, exclusive, 1)
                server.server_bind()
                server.server_activate()
            except OSError as error:
                server.server_close()
                last = error
                continue
            bound = server
            break
        if bound is None:
            raise ConnectSignInLocalError(
                f"Another program on this computer is using what {app.display_name} needs "
                f"to finish signing in. Close any other window that is signing in to "
                f"Perspective Connect and try again."
            ) from last
        self._server = bound
        actual = self._server.server_address[1]
        self.redirect_uri = f"http://127.0.0.1:{actual}{callback}"

    def wait(self, timeout: float, cancelled: Callable[[], bool]) -> AuthRedirect | None:
        """Serve until the redirect arrives, *timeout* passes or *cancelled*."""
        deadline = time.monotonic() + timeout
        self._server.timeout = 0.5
        try:
            while not self._done.is_set():
                if cancelled() or time.monotonic() >= deadline:
                    return None
                self._server.handle_request()
            return self.captured
        finally:
            self.close()

    def close(self) -> None:
        try:
            self._server.server_close()
        except OSError:
            pass


class ConnectSession:
    """The signed-in session: sign-in, tokens on demand, sign-out.

    Implements :class:`quill.core.connect.client.TokenSource`.
    """

    def __init__(
        self,
        app: ConnectApp = QUILL_SCAN,
        *,
        secrets: SecretsManager | None = None,
        poster: Poster | None = None,
        base: str | None = None,
        now: Callable[[], float] = time.time,
    ) -> None:
        self.app = app
        self._secrets = secrets or default_secrets_manager()
        self._poster = poster or _default_poster
        self.base_url = (base or base_url()).rstrip("/")
        self.resource = resource_for(self.base_url)
        self._now = now
        self._lock = threading.Lock()

    @property
    def client_id(self) -> str:
        return self.app.effective_client_id()

    def _require_client_id(self) -> str:
        client_id = self.client_id
        if not client_id:
            raise ConnectNotSetUpError(NOT_SET_UP_MESSAGE)
        return client_id

    # -------------------------------------------------------------- storage

    def bundle(self) -> TokenBundle:
        raw = self._secrets.get(_TOKENS)
        return TokenBundle.from_json(raw) if raw else TokenBundle()

    def is_signed_in(self) -> bool:
        return not self.bundle().is_empty

    def _store(self, bundle: TokenBundle) -> None:
        _remember(bundle)
        self._secrets.set(_TOKENS, bundle.to_json())

    def wipe(self) -> None:
        """Forget every stored token. Raises
        :class:`~quill.core.secrets.SecretsWipeIncomplete` when the vault cannot
        be confirmed clear, so sign-out never reports success falsely (#3088)."""
        self._secrets.wipe_namespace(NAMESPACE)

    def _forget_rejected(self) -> None:
        """Wipe a session the server has just rejected, without raising: the
        caller raises its own sign-in error next, and a leftover entry is a token
        the server already refuses, retried on the next refresh."""
        outcome = self._secrets.try_wipe_namespace(NAMESPACE)
        if not outcome.complete:
            logger.warning(
                "Perspective Connect session rejected; %d stored entries could not be removed yet",
                len(outcome.remaining),
            )

    # ------------------------------------------------------------- sign in

    def sign_in(
        self,
        opener: BrowserOpener,
        waiter: WaiterFactory | None = None,
        *,
        timeout: float = SIGN_IN_TIMEOUT_S,
        cancelled: Callable[[], bool] = lambda: False,
    ) -> TokenBundle | None:
        """Sign in through the browser; the bundle, or ``None`` on timeout or cancel.

        Blocks: run it off the UI thread. *opener* opens the address (the
        system browser); *waiter* makes the redirect receiver (default: the
        loopback listener on the app's registered port).
        """
        client_id = self._require_client_id()
        state = new_state()
        receiver = (waiter or _loopback)(self.app, state)
        try:
            pkce = generate_pkce_pair()
            url = authorization_url(
                self.base_url, client_id, receiver.redirect_uri, pkce.challenge, state
            )
            if opener(url) is False:
                raise ConnectSignInLocalError(BROWSER_MESSAGE)
            redirect = receiver.wait(timeout, cancelled)
        finally:
            receiver.close()
        if redirect is None:
            return None
        if redirect.error or not redirect.code:
            raise ConnectSignInError(DID_NOT_SIGN_IN_MESSAGE, detail=redirect.error)
        if not _same(redirect.state, state):
            raise ConnectSignInError(DID_NOT_SIGN_IN_MESSAGE, detail="state_mismatch")
        return self.exchange(redirect.code, receiver.redirect_uri, pkce.verifier)

    def exchange(self, code: str, redirect_uri: str, verifier: str) -> TokenBundle:
        """Trade the authorization code for tokens and keep them."""
        response = self._post(
            TOKEN_PATH,
            {
                "grant_type": "authorization_code",
                "code": code,
                "client_id": self._require_client_id(),
                "redirect_uri": redirect_uri,
                "code_verifier": verifier,
                "resource": self.resource,
            },
        )
        bundle = TokenBundle.from_mapping(response, now=self._now())
        if response.get("error") or not bundle.access_token:
            raise ConnectSignInError(DID_NOT_SIGN_IN_MESSAGE, detail=str(response.get("error")))
        self._store(bundle)
        logger.info("Perspective Connect signed in")
        return bundle

    # --------------------------------------------------------------- tokens

    def access_token(self) -> str:
        """A valid access token, refreshed five minutes before it expires."""
        bundle = self.bundle()
        if bundle.is_empty:
            raise ConnectSignInError(NOT_SIGNED_IN_MESSAGE)
        if bundle.needs_refresh(self._now(), skew=REFRESH_SKEW_S) or not bundle.access_token:
            return self._refresh(bundle.access_token)
        _remember(bundle)
        return bundle.access_token

    def force_refresh(self) -> str:
        """Refresh now (after a 401). Raises :class:`ConnectSignInError` if it cannot."""
        return self._refresh(None)

    def _refresh(self, stale: str | None) -> str:
        with self._lock:
            current = self.bundle()
            if stale is not None and current.access_token and current.access_token != stale:
                return current.access_token  # another thread refreshed meanwhile
            if not current.refresh_token:
                self._forget_rejected()
                raise ConnectSignInError(SIGNED_OUT_MESSAGE)
            response = self._post(
                TOKEN_PATH,
                {
                    "grant_type": "refresh_token",
                    "refresh_token": current.refresh_token,
                    "client_id": self._require_client_id(),
                    "resource": self.resource,
                },
            )
            error = str(response.get("error") or "")
            if error:
                if error == "invalid_grant":
                    # Another family app may have rotated the refresh token first.
                    latest = self.bundle()
                    if latest.refresh_token and latest.refresh_token != current.refresh_token:
                        _remember(latest)
                        return latest.access_token
                    self._forget_rejected()
                raise ConnectSignInError(SIGNED_OUT_MESSAGE, detail=error)
            fresh = TokenBundle.from_mapping(response, now=self._now())
            if not fresh.access_token:
                raise ConnectSignInError(SIGNED_OUT_MESSAGE, detail="no_access_token")
            merged = TokenBundle(
                access_token=fresh.access_token,
                refresh_token=fresh.refresh_token or current.refresh_token,
                expires_at=fresh.expires_at,
                scope=fresh.scope or current.scope,
                token_type=fresh.token_type,
            )
            try:
                self._store(merged)
            except OSError as exc:
                # The fresh token works now; only keeping it failed.
                logger.warning(
                    "Perspective Connect token refreshed but not kept (%s)", type(exc).__name__
                )
            logger.info("Perspective Connect token refreshed")
            return merged.access_token

    # ------------------------------------------------------------- sign out

    def sign_out(self) -> None:
        """Revoke the refresh token (best effort), then forget both tokens."""
        bundle = self.bundle()
        token = bundle.refresh_token or bundle.access_token
        client_id = self.client_id
        if token and client_id:
            try:
                self._post(REVOKE_PATH, {"token": token, "client_id": client_id})
            except (ConnectOfflineError, ValueError):
                pass
        self.wipe()
        logger.info("Perspective Connect signed out")

    def _post(self, path: str, fields: dict[str, str]) -> dict[str, Any]:
        from quill.core.connect.client import require_secure

        url = f"{self.base_url}{path}"
        require_secure(url)
        try:
            return self._poster(url, fields)
        except OSError:
            logger.info("Perspective Connect POST %s: network failure", path)
            raise ConnectOfflineError(OFFLINE_MESSAGE) from None


def _loopback(app: ConnectApp, state: str) -> CallbackWaiter:
    return LoopbackListener(app, state)


def _remember(bundle: TokenBundle) -> None:
    """Scrub the tokens from every redacted log line in this process."""
    from quill.stability.redaction import remember_secret

    remember_secret(bundle.access_token)
    remember_secret(bundle.refresh_token)


__all__ = [
    "NAMESPACE",
    "REFRESH_SKEW_S",
    "SIGN_IN_TIMEOUT_S",
    "BrowserOpener",
    "CallbackWaiter",
    "ConnectSession",
    "LoopbackListener",
    "Poster",
    "WaiterFactory",
    "authorization_url",
    "new_state",
]
