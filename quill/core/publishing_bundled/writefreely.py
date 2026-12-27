"""Bundled-provider adapter for the in-tree WriteFreely implementation."""

from __future__ import annotations

from quill.core.publishing_adapters import BundledPublishingProviderAdapter
from quill.core.publishing_clients import publishing_provider_client
from quill.core.publishing_providers import (
    WRITEFREELY_PROVIDER_ID,
    publishing_provider_definition,
)


def writefreely_bundled_provider_adapter() -> BundledPublishingProviderAdapter:
    """Return WriteFreely in the trusted bundled-provider package shape."""
    definition = publishing_provider_definition(WRITEFREELY_PROVIDER_ID)
    client = publishing_provider_client(WRITEFREELY_PROVIDER_ID)
    if definition is None or client is None:
        raise RuntimeError("The in-tree WriteFreely publishing provider is incomplete.")
    return BundledPublishingProviderAdapter(
        provider_id=WRITEFREELY_PROVIDER_ID,
        definition=definition,
        client=client,
        network_capability_rationale=(
            "User-initiated Write.as API requests sign in, list the account's blogs, "
            "publish a post or save a draft, and sign out."
        ),
    )
