"""Signing in to WriteFreely, remembering it, and signing out -- token only.

The account is a :class:`~quill.core.publishing.PublishingConnectionProfile`
with ``provider_id="writefreely"`` in the publishing connection store
(``publishing-connections.json``), so it sits beside every other publishing
connection rather than in a file of its own. What it keeps:

* in the profile: the instance address, the username, and the blog the last
  post went to (``destination``; blank for Drafts), so the next Publish starts
  there;
* in the publishing secret store (Windows Credential Manager, or a DPAPI file
  where that is missing -- the store WordPress uses): the **access token** the
  server handed back.

**The password is never saved.** It is passed to
:func:`quill.core.writefreely.api.log_in` and dropped. Both it and the token are
registered with :func:`quill.stability.redaction.remember_secret`, so neither
can reach a log line or a diagnostic bundle in this process.

Sign Out ends the sign-in on the server and deletes the token here; the
instance address and username stay, so signing in again is only the password.
No ``wx``.
"""

from __future__ import annotations

from dataclasses import replace

from quill.core import publishing
from quill.core.publishing import PublishingConnectionProfile
from quill.core.publishing_providers import AUTH_METHOD_PASSWORD, WRITEFREELY_PROVIDER_ID
from quill.core.writefreely import api

__all__ = [
    "WriteFreelySession",
    "forget_token",
    "remember_destination",
    "saved_account",
    "saved_session",
    "sign_in",
    "sign_out",
]


class WriteFreelySession:
    """A signed-in account: the saved profile and its token, for one command."""

    __slots__ = ("profile", "token")

    def __init__(self, profile: PublishingConnectionProfile, token: str) -> None:
        self.profile = profile
        self.token = token

    @property
    def instance_url(self) -> str:
        return self.profile.site_url

    @property
    def host(self) -> str:
        return api.display_host(self.profile.site_url)

    @property
    def username(self) -> str:
        return self.profile.account_identifier


def saved_account() -> PublishingConnectionProfile | None:
    """The WriteFreely connection on file, signed in or not."""
    store = publishing.load_publishing_connections()
    for profile in store.connections:
        if profile.provider_id == WRITEFREELY_PROVIDER_ID:
            return profile
    return None


def saved_session() -> WriteFreelySession | None:
    """The saved account and its token, or ``None`` when signing in is needed."""
    profile = saved_account()
    if profile is None or not profile.site_url:
        return None
    token = publishing.load_publishing_secret(profile.id)
    if not token:
        return None
    _remember(token)
    return WriteFreelySession(profile, token)


def sign_in(instance: str, username: str, password: str) -> WriteFreelySession:
    """Sign in, keep the token, and forget the password. Raises ``WriteFreelyError``.

    Runs on a worker thread: it is the network call and the secret-store write.
    """
    _remember(password)
    instance_url = api.normalize_instance_url(instance)
    token = api.log_in(instance_url, username, password)
    _remember(token)
    existing = saved_account()
    profile = PublishingConnectionProfile(
        id=existing.id if existing is not None else publishing.generate_publishing_connection_id(),
        label=f"WriteFreely ({api.display_host(instance_url)})",
        provider_id=WRITEFREELY_PROVIDER_ID,
        site_url=instance_url,
        auth_method=AUTH_METHOD_PASSWORD,
        account_identifier=username.strip(),
        content_format="markdown",
        destination=(
            existing.destination
            if existing is not None and existing.site_url == instance_url
            else ""
        ),
    )
    publishing.upsert_publishing_connection(profile)
    publishing.save_publishing_secret(profile.id, token)
    return WriteFreelySession(profile, token)


def sign_out(session: WriteFreelySession) -> bool:
    """End the sign-in there and here. ``True`` when the server confirmed it.

    The token is deleted here whatever the server says: a person who pressed
    Sign Out must not stay signed in on this computer because a network was down.
    """
    try:
        api.log_out(session.instance_url, session.token)
        confirmed = True
    except api.WriteFreelyError:
        confirmed = False
    forget_token(session.profile)
    return confirmed


def forget_token(profile: PublishingConnectionProfile) -> None:
    """Delete the saved token (an expired one, or at Sign Out)."""
    publishing.clear_publishing_secret(profile.id)


def remember_destination(profile: PublishingConnectionProfile, alias: str) -> None:
    """Start the next Publish on the blog this one went to (``""`` for Drafts)."""
    if profile.destination == alias:
        return
    updated = replace(profile, destination=alias)
    publishing.upsert_publishing_connection(updated)
    profile.destination = alias


def _remember(secret: str) -> None:
    from quill.stability.redaction import remember_secret

    remember_secret(secret)
