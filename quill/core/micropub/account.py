"""Signing in to a Micropub site, remembering it, and signing out -- token only.

The account is a :class:`~quill.core.publishing.PublishingConnectionProfile`
with ``provider_id="micropub"`` in the publishing connection store, beside every
other publishing connection. What it keeps:

* in the profile: the **Micropub endpoint** (``site_url``, where posts go), the
  site address the person typed (``account_identifier`` -- in the IndieWeb a
  site's address *is* the account), the content format (``markdown`` for
  Micro.blog, ``html`` elsewhere) and the place the last post went
  (``destination``), so the next Publish starts there;
* in the publishing secret store (Windows Credential Manager, or a DPAPI file
  where that is missing): the **token**, and nothing else.

Two ways in, and neither saves a password, because neither ever sees one:
an **app token** pasted from the site (Micro.blog: Account, App tokens), or
the **browser sign-in** (IndieAuth), where the password is typed into the
site's own page and QUILL receives only the token. The token is registered with
:func:`quill.stability.redaction.remember_secret`, so it cannot reach a log line
or a diagnostic bundle in this process.

Sign Out deletes the token here. Micropub has no sign-out request, so the token
stays valid on the site until it is deleted there; Sign Out says so.
No ``wx``.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import replace

from quill.core import publishing
from quill.core.micropub import api, indieauth
from quill.core.publishing import PublishingConnectionProfile
from quill.core.publishing_providers import (
    AUTH_METHOD_ACCESS_TOKEN,
    AUTH_METHOD_BROWSER_SESSION,
    MICROPUB_PROVIDER_ID,
)

__all__ = [
    "BrowserSignIn",
    "MicropubSession",
    "forget_token",
    "remember_destination",
    "saved_account",
    "saved_session",
    "sign_in_with_token",
    "sign_out",
]

#: How long the browser sign-in waits for the person to approve QUILL.
BROWSER_WAIT_SECONDS = 300.0


class MicropubSession:
    """A signed-in site: the saved profile and its token, for one command."""

    __slots__ = ("profile", "token")

    def __init__(self, profile: PublishingConnectionProfile, token: str) -> None:
        self.profile = profile
        self.token = token

    @property
    def endpoint(self) -> str:
        return self.profile.site_url

    @property
    def site(self) -> str:
        return self.profile.account_identifier or self.profile.site_url

    @property
    def host(self) -> str:
        return api.display_host(self.site)


def saved_account() -> PublishingConnectionProfile | None:
    """The Micropub connection on file, signed in or not."""
    store = publishing.load_publishing_connections()
    for profile in store.connections:
        if profile.provider_id == MICROPUB_PROVIDER_ID:
            return profile
    return None


def saved_session() -> MicropubSession | None:
    """The saved site and its token, or ``None`` when signing in is needed."""
    profile = saved_account()
    if profile is None or not profile.site_url:
        return None
    token = publishing.load_publishing_secret(profile.id)
    if not token:
        return None
    _remember(token)
    return MicropubSession(profile, token)


def sign_in_with_token(site: str, token: str) -> MicropubSession:
    """Find the site's endpoint, check the token answers, and keep it.

    Runs on a worker thread: discovery, ``q=config`` and the secret-store write.
    """
    clean = token.strip()
    if not clean:
        raise api.MicropubError("Paste your app token and try again.")
    _remember(clean)
    site_url = api.normalize_site_url(site)
    endpoints = api.discover(site_url)
    try:
        api.get_config(endpoints.micropub, clean)
    except api.MicropubSignInExpired:
        raise api.MicropubError(
            f"{api.display_host(endpoints.micropub)} did not accept that token. "
            "Check it and try again."
        ) from None
    return _keep(site_url, endpoints.micropub, clean, AUTH_METHOD_ACCESS_TOKEN)


class BrowserSignIn:
    """One IndieAuth sign-in: :meth:`run` on a worker, :meth:`cancel` from anywhere.

    *open_browser* is handed the authorization page's address; *listener* makes
    the one-time loopback listener (a test passes a stand-in).
    """

    def __init__(
        self,
        site: str,
        *,
        open_browser: Callable[[str], object],
        listener: Callable[..., object] | None = None,
        wait_seconds: float = BROWSER_WAIT_SECONDS,
    ) -> None:
        self._site = site
        self._open_browser = open_browser
        self._listener_factory = listener
        self._wait = wait_seconds
        self._lock = threading.Lock()
        self._listener: object | None = None
        self._cancelled = False

    def cancel(self) -> None:
        with self._lock:
            self._cancelled = True
            listener = self._listener
        if listener is not None:
            listener.cancel()  # type: ignore[attr-defined]

    def run(self) -> MicropubSession:
        site_url = api.normalize_site_url(self._site)
        endpoints = api.discover(site_url)
        factory = self._listener_factory
        if factory is None:
            from quill.core.wordpress.signin_loopback import LoopbackListener

            factory = LoopbackListener
        listener = factory(indieauth.REDIRECT_PATH, timeout=self._wait)
        with self._lock:
            if self._cancelled:
                raise api.MicropubError("Sign-in cancelled.")
            self._listener = listener
        redirect_uri = str(listener.start())  # type: ignore[attr-defined]
        try:
            request = indieauth.begin(endpoints, site_url, redirect_uri)
            self._open_browser(request.url)
            received = listener.wait(self._wait + 5.0)  # type: ignore[attr-defined]
        finally:
            listener.cancel()  # type: ignore[attr-defined]
        if self._cancelled:
            raise api.MicropubError("Sign-in cancelled.")
        if not received:
            raise api.MicropubError(
                "The browser sign-in timed out. Try again, or paste an app token instead."
            )
        code = indieauth.code_from_redirect(request, str(received))
        token, _me = api.exchange_code(
            request.token_endpoint,
            code=code,
            client_id=request.client_id,
            redirect_uri=request.redirect_uri,
            code_verifier=request.code_verifier,
        )
        _remember(token)
        if self._cancelled:  # cancelled while the code was being exchanged
            raise api.MicropubError("Sign-in cancelled.")
        return _keep(site_url, endpoints.micropub, token, AUTH_METHOD_BROWSER_SESSION)


def _keep(site_url: str, endpoint: str, token: str, auth_method: str) -> MicropubSession:
    existing = saved_account()
    same_place = existing is not None and existing.site_url == endpoint
    profile = PublishingConnectionProfile(
        id=existing.id if existing is not None else publishing.generate_publishing_connection_id(),
        label=f"Micropub ({api.display_host(site_url)})",
        provider_id=MICROPUB_PROVIDER_ID,
        site_url=endpoint,
        auth_method=auth_method,
        account_identifier=site_url,
        content_format="markdown" if api.is_micro_blog(endpoint) else "html",
        destination=existing.destination if existing is not None and same_place else "",
    )
    publishing.upsert_publishing_connection(profile)
    publishing.save_publishing_secret(profile.id, token)
    return MicropubSession(profile, token)


def sign_out(session: MicropubSession) -> None:
    """Forget the token here. The site keeps it valid until it is deleted there."""
    forget_token(session.profile)


def forget_token(profile: PublishingConnectionProfile) -> None:
    """Delete the saved token (a refused one, or at Sign Out)."""
    publishing.clear_publishing_secret(profile.id)


def remember_destination(profile: PublishingConnectionProfile, key: str) -> None:
    """Start the next Publish where this one went."""
    if profile.destination == key:
        return
    updated = replace(profile, destination=key)
    publishing.upsert_publishing_connection(updated)
    profile.destination = key


def _remember(secret: str) -> None:
    from quill.stability.redaction import remember_secret

    remember_secret(secret)
