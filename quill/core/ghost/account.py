"""Signing in to a Ghost site, remembering it, and signing out -- the Admin API key only.

The account is a :class:`~quill.core.publishing.PublishingConnectionProfile`
with ``provider_id="ghost"`` in the publishing connection store. What it keeps:

* in the profile: the address the Admin API answers at (``site_url``, after
  any redirect the site made), the site's own title (``account_identifier``),
  and whether the last post was published or kept as a draft (``destination``:
  ``publish`` or ``draft``), so the next Publish starts there;
* in the publishing secret store (Windows Credential Manager, or a DPAPI file
  where that is missing): the **Admin API key**, ``id:secret``, and nothing else.

There is no password: Ghost gives an integration a key, and QUILL signs a
five-minute token with it for each request (:func:`quill.core.ghost.api.make_token`).
The key, its secret half and every token are registered with
:func:`quill.stability.redaction.remember_secret`, so none can reach a log line
or a diagnostic bundle in this process.

Sign Out deletes the key here. The key keeps working until the integration is
deleted in Ghost Admin; Sign Out says so. No ``wx``.
"""

from __future__ import annotations

from dataclasses import replace

from quill.core import publishing
from quill.core.ghost import api
from quill.core.publishing import PublishingConnectionProfile
from quill.core.publishing_providers import AUTH_METHOD_API_KEY, GHOST_PROVIDER_ID

__all__ = [
    "GhostSession",
    "forget_key",
    "remember_destination",
    "saved_account",
    "saved_session",
    "sign_in",
    "sign_out",
]


class GhostSession:
    """A signed-in site: the saved profile and its key, for one command."""

    __slots__ = ("key", "profile")

    def __init__(self, profile: PublishingConnectionProfile, key: str) -> None:
        self.profile = profile
        self.key = key

    @property
    def site_url(self) -> str:
        return self.profile.site_url

    @property
    def host(self) -> str:
        return api.display_host(self.profile.site_url)

    @property
    def title(self) -> str:
        return self.profile.account_identifier or self.host


def saved_account() -> PublishingConnectionProfile | None:
    """The Ghost connection on file, signed in or not."""
    store = publishing.load_publishing_connections()
    for profile in store.connections:
        if profile.provider_id == GHOST_PROVIDER_ID:
            return profile
    return None


def saved_session() -> GhostSession | None:
    """The saved site and its key, or ``None`` when signing in is needed."""
    profile = saved_account()
    if profile is None or not profile.site_url:
        return None
    key = publishing.load_publishing_secret(profile.id)
    if not key:
        return None
    _remember(key)
    return GhostSession(profile, key)


def sign_in(site: str, key: str) -> GhostSession:
    """Check the address is a Ghost site and the key works there, then keep the key.

    Runs on a worker thread: two requests and the secret-store write.
    """
    clean = key.strip()
    _remember(clean)
    api.parse_admin_key(clean)  # the plain sentence for a malformed key, before any request
    info = api.site_info(site)
    api.verify_key(info.api_url, clean)
    existing = saved_account()
    same_place = existing is not None and existing.site_url == info.api_url
    profile = PublishingConnectionProfile(
        id=existing.id if existing is not None else publishing.generate_publishing_connection_id(),
        label=f"Ghost ({api.display_host(info.api_url)})",
        provider_id=GHOST_PROVIDER_ID,
        site_url=info.api_url,
        auth_method=AUTH_METHOD_API_KEY,
        account_identifier=info.title,
        content_format="html",
        destination=existing.destination if existing is not None and same_place else "",
    )
    publishing.upsert_publishing_connection(profile)
    publishing.save_publishing_secret(profile.id, clean)
    return GhostSession(profile, clean)


def sign_out(session: GhostSession) -> None:
    """Forget the key here. It works in Ghost until the integration is deleted."""
    forget_key(session.profile)


def forget_key(profile: PublishingConnectionProfile) -> None:
    """Delete the saved key (a refused one, or at Sign Out)."""
    publishing.clear_publishing_secret(profile.id)


def remember_destination(profile: PublishingConnectionProfile, choice: str) -> None:
    """Start the next Publish on the same choice: ``publish`` or ``draft``."""
    if profile.destination == choice:
        return
    updated = replace(profile, destination=choice)
    publishing.upsert_publishing_connection(updated)
    profile.destination = choice


def _remember(key: str) -> None:
    from quill.stability.redaction import remember_secret

    remember_secret(key)
    _id, _sep, secret = key.partition(":")
    if secret:
        remember_secret(secret)
