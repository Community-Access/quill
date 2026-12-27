"""Ghost as a ``PublishingProviderClient`` in the publishing registry.

Registered beside WordPress, WriteFreely and Micropub in
:mod:`quill.core.publishing_clients`, with its definition in
:mod:`quill.core.publishing_providers` and its bundled adapter in
:mod:`quill.core.publishing_bundled.ghost`. It declares **verify** (the key
reads the site's posts) and **create** / **publish** (a draft, or a published
post). The body arrives as HTML -- the same HTML QUILL sends WordPress, made by
:func:`quill.core.publishing.create_publishing_remote_item` -- and goes with
``?source=html``. The *secret* is the Admin API key; there is no password.

A draft's link is its place in Ghost's editor, where it is finished and
published; a published post's link is its public address.

No ``wx``.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING

from quill.core.ghost import api
from quill.core.publishing_providers import GHOST_PROVIDER_ID

if TYPE_CHECKING:
    from quill.core.publishing_clients import (
        PublishingRemoteDocument,
        PublishingRemoteItemSummary,
    )

__all__ = ["GhostPublishingClient", "error_sentence"]

_NOT_HERE = "Ghost publishing in QUILL sends new posts; it does not {what}."


def error_sentence(error: BaseException) -> str:
    """The plain sentence an error carries, without its support code."""
    if error.args and isinstance(error.args[0], str):
        return error.args[0]
    return str(error)


class GhostPublishingClient:
    """The registry's Ghost client. Stateless; one instance is shared."""

    provider_id = GHOST_PROVIDER_ID

    def verify_connection(
        self,
        profile: object,
        secret: str,
        *,
        timeout_seconds: float,
    ) -> tuple[bool, str]:
        site_url = str(getattr(profile, "site_url", "")).strip()
        if not secret.strip():
            return False, "Sign in to your Ghost site first."
        try:
            api.verify_key(site_url, secret, timeout=timeout_seconds)
        except api.GhostError as error:
            return False, error_sentence(error)
        return True, f"Signed in to {api.display_host(site_url)}."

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
        """Publish now (``status="publish"``), or save a draft."""
        from quill.core.publishing_clients import PublishingRemoteDocument

        site_url = str(getattr(profile, "site_url", "")).strip()
        if not secret.strip():
            return False, "Sign in to your Ghost site first.", None
        if scheduled_at is not None:
            return False, "Ghost posts cannot be scheduled from QUILL.", None
        draft = status.strip().lower() != "publish"
        clean_title = "" if title.strip() == "(untitled)" else title
        try:
            post = api.create_post(
                site_url,
                secret,
                title=clean_title,
                html=body_html,
                draft=draft,
                timeout=timeout_seconds,
            )
        except api.GhostError as error:
            return False, error_sentence(error), None
        host = api.display_host(site_url)
        if draft:
            url = api.editor_url(site_url, post.id) if post.id else ""
            message = (
                f"Saved as a draft on {host}. Only you can see it; the link opens it in "
                "Ghost's editor, where you can publish it."
            )
        else:
            url = post.url
            message = f"Published on {host}."
        document = PublishingRemoteDocument(
            provider_id=GHOST_PROVIDER_ID,
            site_url=site_url,
            remote_id=post.id,
            remote_url=url,
            title=post.title,
            status="draft" if draft else "publish",
            content_kind="post",
            body=body_html,
        )
        return True, message, document
