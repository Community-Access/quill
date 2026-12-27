"""WriteFreely as a ``PublishingProviderClient`` in the publishing registry.

Registered beside WordPress in :mod:`quill.core.publishing_clients`, with its
definition in :mod:`quill.core.publishing_providers` and its bundled adapter in
:mod:`quill.core.publishing_bundled.writefreely`. It implements what WriteFreely
publishing needs and declares no more: **verify** (the account's blogs answer)
and **create** / **publish** (a draft, or a post to the blog named by the
profile's ``destination``). Browse, open, update and schedule are not declared,
so :mod:`quill.core.publishing` refuses them by name rather than calling here.

The *secret* every method receives is the access token, never a password: a
password is only ever handed to :func:`quill.core.writefreely.api.log_in`.
The body arrives as Markdown, because the provider's content format is
``markdown`` and :func:`quill.core.publishing.create_publishing_remote_item`
converts for it.

No ``wx``.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING

from quill.core.publishing_providers import WRITEFREELY_PROVIDER_ID
from quill.core.writefreely import api

if TYPE_CHECKING:
    from quill.core.publishing_clients import (
        PublishingRemoteDocument,
        PublishingRemoteItemSummary,
    )

__all__ = ["WriteFreelyPublishingClient", "error_sentence"]

_NOT_HERE = "WriteFreely publishing in QUILL sends new posts; it does not {what}."


def error_sentence(error: BaseException) -> str:
    """The plain sentence an error carries, without its support code."""
    if error.args and isinstance(error.args[0], str):
        return error.args[0]
    return str(error)


class WriteFreelyPublishingClient:
    """The registry's WriteFreely client. Stateless; one instance is shared."""

    provider_id = WRITEFREELY_PROVIDER_ID

    def verify_connection(
        self,
        profile: object,
        secret: str,
        *,
        timeout_seconds: float,
    ) -> tuple[bool, str]:
        site_url = str(getattr(profile, "site_url", "")).strip()
        if not secret.strip():
            return False, "Sign in to WriteFreely first."
        try:
            blogs = api.list_collections(site_url, secret, timeout=timeout_seconds)
        except api.WriteFreelyError as error:
            return False, error_sentence(error)
        count = len(blogs)
        noun = "blog" if count == 1 else "blogs"
        return True, f"Signed in to {api.display_host(site_url)}, with {count} {noun}."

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
        """Publish to the profile's ``destination`` blog, or save to Drafts.

        *body_html* is Markdown here (the parameter keeps the protocol's name).
        ``status="publish"`` needs a destination; ``"draft"`` ignores it.
        """
        from quill.core.publishing_clients import PublishingRemoteDocument

        site_url = str(getattr(profile, "site_url", "")).strip()
        if not secret.strip():
            return False, "Sign in to WriteFreely first.", None
        if scheduled_at is not None:
            return False, "WriteFreely posts cannot be scheduled from QUILL.", None
        draft = status.strip().lower() != "publish"
        alias = "" if draft else str(getattr(profile, "destination", "")).strip()
        if not draft and not alias:
            return False, "Choose a blog to publish to, or choose Drafts.", None
        clean_title = "" if title.strip() == "(untitled)" else title
        try:
            post = api.publish_post(
                site_url,
                secret,
                body=body_html,
                title=clean_title,
                collection_alias=alias,
                timeout=timeout_seconds,
            )
        except api.WriteFreelyError as error:
            return False, error_sentence(error), None
        host = api.display_host(site_url)
        if post.draft:
            message = f"Saved to your Drafts on {host}. Only you can see it until you publish it."
        else:
            message = f"Published to {post.collection_title} on {host}."
        document = PublishingRemoteDocument(
            provider_id=WRITEFREELY_PROVIDER_ID,
            site_url=site_url,
            remote_id=post.id,
            remote_url=post.url,
            title=post.title,
            status="draft" if post.draft else "publish",
            content_kind="post",
            body=body_html,
        )
        return True, message, document
