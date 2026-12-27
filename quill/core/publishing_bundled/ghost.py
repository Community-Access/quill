"""Bundled-provider adapter for the in-tree Ghost implementation."""

from __future__ import annotations

from quill.core.publishing_adapters import BundledPublishingProviderAdapter
from quill.core.publishing_clients import publishing_provider_client
from quill.core.publishing_providers import (
    GHOST_PROVIDER_ID,
    publishing_provider_definition,
)


def ghost_bundled_provider_adapter() -> BundledPublishingProviderAdapter:
    """Return Ghost in the trusted bundled-provider package shape."""
    definition = publishing_provider_definition(GHOST_PROVIDER_ID)
    client = publishing_provider_client(GHOST_PROVIDER_ID)
    if definition is None or client is None:
        raise RuntimeError("The in-tree Ghost publishing provider is incomplete.")
    return BundledPublishingProviderAdapter(
        provider_id=GHOST_PROVIDER_ID,
        definition=definition,
        client=client,
        network_capability_rationale=(
            "User-initiated Ghost Admin API requests check the site and the key, and "
            "publish a post or save a draft."
        ),
    )
