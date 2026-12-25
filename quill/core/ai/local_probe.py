"""Which address "is AI ready?" would ask over the network, if any (#3654)."""

from __future__ import annotations

DEFAULT_OLLAMA_HOST = "http://localhost:11434"


def local_probe_host() -> str:
    """The address ``onboarding.ai_connection_ready`` would ask, or ``""``.

    Non-empty only when the active connection is a no-key provider (local
    Ollama), where "ready" means "a server answers". A caller on the UI thread
    uses this to know the check must be made in the background first.
    """
    from quill.core.ai.providers import provider_requires_api_key
    from quill.core.assistant_ai import load_assistant_connection_settings

    try:
        conn = load_assistant_connection_settings()
    except Exception:  # noqa: BLE001 - unreadable connection: nothing to ask
        return ""
    provider = conn.provider.strip().lower()
    if provider in ("", "off") or provider_requires_api_key(provider):
        return ""
    return conn.host or DEFAULT_OLLAMA_HOST
