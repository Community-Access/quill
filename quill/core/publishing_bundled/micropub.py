"""Bundled-provider adapter for the in-tree Micropub implementation."""

from __future__ import annotations

from quill.core.publishing_adapters import BundledPublishingProviderAdapter
from quill.core.publishing_clients import publishing_provider_client
from quill.core.publishing_providers import (
    MICROPUB_PROVIDER_ID,
    publishing_provider_definition,
)


def micropub_bundled_provider_adapter() -> BundledPublishingProviderAdapter:
    """Return Micropub in the trusted bundled-provider package shape."""
    definition = publishing_provider_definition(MICROPUB_PROVIDER_ID)
    client = publishing_provider_client(MICROPUB_PROVIDER_ID)
    if definition is None or client is None:
        raise RuntimeError("The in-tree Micropub publishing provider is incomplete.")
    return BundledPublishingProviderAdapter(
        provider_id=MICROPUB_PROVIDER_ID,
        definition=definition,
        client=client,
        network_capability_rationale=(
            "User-initiated Micropub and IndieAuth requests find the site's endpoints, "
            "read its configuration, publish a post or save a draft, and finish a "
            "browser sign-in."
        ),
    )
