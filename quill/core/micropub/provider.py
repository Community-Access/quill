"""Micropub as a ``PublishingProviderClient`` in the publishing registry.

Registered beside WordPress and WriteFreely in
:mod:`quill.core.publishing_clients`, with its definition in
:mod:`quill.core.publishing_providers` and its bundled adapter in
:mod:`quill.core.publishing_bundled.micropub`. It declares **verify** (the
endpoint's ``q=config`` answers the token) and **create** / **publish** (a
draft, or a post, to the destination named by the profile's ``destination``).

The profile's ``site_url`` is the Micropub *endpoint*; its ``destination`` is a
place key, ``"<publish|draft>|<destination uid>"`` (:func:`place_key`), with an
empty uid for a site that has no destinations. The body arrives as Markdown for
Micro.blog and as HTML elsewhere, because
:func:`quill.core.publishing.create_publishing_remote_item` converts to the
profile's ``content_format``. The *secret* is the token; there is no password.

No ``wx``.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING

from quill.core.micropub import api
from quill.core.publishing_providers import MICROPUB_PROVIDER_ID

if TYPE_CHECKING:
    from quill.core.publishing_clients import (
        PublishingRemoteDocument,
        PublishingRemoteItemSummary,
    )

__all__ = ["MicropubPublishingClient", "error_sentence", "place_key", "split_place"]

_NOT_HERE = "Micropub publishing in QUILL sends new posts; it does not {what}."


def place_key(draft: bool, uid: str) -> str:
    """The ``destination`` a profile keeps for a place: draft or publish, and where."""
    return f"{'draft' if draft else 'publish'}|{uid}"


def split_place(key: str) -> tuple[bool, str]:
    """``(draft, uid)`` for a place key; an unknown key is a draft, the safe side."""
    kind, _sep, uid = (key or "").partition("|")
    return kind != "publish", uid


def error_sentence(error: BaseException) -> str:
    """The plain sentence an error carries, without its support code."""
    if error.args and isinstance(error.args[0], str):
        return error.args[0]
    return str(error)


class MicropubPublishingClient:
    """The registry's Micropub client. Stateless; one instance is shared."""

    provider_id = MICROPUB_PROVIDER_ID

    def verify_connection(
        self,
        profile: object,
        secret: str,
        *,
        timeout_seconds: float,
    ) -> tuple[bool, str]:
        endpoint = str(getattr(profile, "site_url", "")).strip()
        if not secret.strip():
            return False, "Sign in to your Micropub site first."
        try:
            config = api.get_config(endpoint, secret, timeout=timeout_seconds)
        except api.MicropubError as error:
            return False, error_sentence(error)
        count = len(config.destinations)
        host = api.display_host(endpoint)
        if not count:
            return True, f"Signed in to {host}."
        noun = "blog" if count == 1 else "blogs"
        return True, f"Signed in to {host}, with {count} {noun}."

    def browse_content(
        self,
        profile: object,
        secret: str,
        *,
        content_kinds: tuple[str, ...],
        statuses: tuple[str, ...],
        timeout_seconds: float,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> tuple[bool, str, list[PublishingRemoteItemSummary]]:
        return False, _NOT_HERE.format(what="list existing posts"), []

    def load_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        remote_id: str,
        timeout_seconds: float,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]:
        return False, _NOT_HERE.format(what="open existing posts"), None

    def update_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        remote_id: str,
        title: str,
        body_html: str,
        timeout_seconds: float,
        status: str | None = None,
        scheduled_at: datetime | None = None,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]:
        return False, _NOT_HERE.format(what="change existing posts"), None

    def create_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        title: str,
        body_html: str,
        status: str,
        timeout_seconds: float,
        scheduled_at: datetime | None = None,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]:
        """Post to the profile's destination, published or as a draft.

        *body_html* is Markdown for Micro.blog (the parameter keeps the
        protocol's name). The place's own draft flag and *status* agree, because
        the commands set both; *status* is what decides.
        """
        from quill.core.publishing_clients import PublishingRemoteDocument

        endpoint = str(getattr(profile, "site_url", "")).strip()
        site = str(getattr(profile, "account_identifier", "")).strip() or endpoint
        if not secret.strip():
            return False, "Sign in to your Micropub site first.", None
        if scheduled_at is not None:
            return False, "Micropub posts cannot be scheduled from QUILL.", None
        draft = status.strip().lower() != "publish"
        _draft, uid = split_place(str(getattr(profile, "destination", "")))
        content_format = str(getattr(profile, "content_format", "html")).strip().lower()
        clean_title = "" if title.strip() == "(untitled)" else title
        try:
            post = api.create_post(
                endpoint,
                secret,
                content=body_html,
                title=clean_title,
                content_format="markdown" if content_format == "markdown" else "html",
                destination=uid,
                draft=draft,
                timeout=timeout_seconds,
            )
        except api.MicropubError as error:
            return False, error_sentence(error), None
        place = api.display_host(uid) if uid else api.display_host(site)
        message = _outcome(post, place)
        document = PublishingRemoteDocument(
            provider_id=MICROPUB_PROVIDER_ID,
            site_url=endpoint,
            remote_id=post.url,
            remote_url=post.url,
            title=clean_title,
            status="draft" if draft and post.published_anyway is not True else "publish",
            content_kind="post",
            body=body_html,
        )
        return True, message, document


def _outcome(post: api.MicropubPost, place: str) -> str:
    """One or two sentences: where it went, and whether a draft stayed a draft."""
    no_link = "" if post.url else f" {place} did not give back the post's address."
    if not post.draft_requested:
        return f"Published on {place}.{no_link}"
    if post.published_anyway is True:
        return (
            f"{place} published the post instead of keeping it as a draft, so readers "
            f"can see it now.{no_link}"
        )
    if post.published_anyway is False:
        return f"Saved as a draft on {place}. Only you can see it until you publish it there."
    return (
        f"Sent to {place} as a draft. {place} did not confirm it kept it as one, so "
        f"check the post before you share its link.{no_link}"
    )
