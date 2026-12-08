"""Connections an app never offers in Choose Your AI.

An excluded connection has no row in that app's Choose Your AI, is never one of
Auto's candidates, is never offered as a switch, and has no line in AI Usage.
GitHub Copilot and Codex are for writing and code: QUILL Scan reads paper and
Quill Weather reads forecasts, so offering them there is two rows every listener
hears on every visit and nobody can use (Jeff, 2026-12-07). A choice of one
made before this reads as no AI in use until another is chosen.

Keyed by app id (the ``APP_KEYMAPS`` key). wx-free and strict-typed.
"""

from __future__ import annotations

from quill.core.ai.connection_caps import CODEX, COPILOT

__all__ = ["APP_EXCLUDED_CONNECTIONS", "excluded_connections"]

APP_EXCLUDED_CONNECTIONS: dict[str, frozenset[str]] = {
    "scan": frozenset({COPILOT, CODEX}),
    "weather": frozenset({COPILOT, CODEX}),
}


def excluded_connections(app: str) -> frozenset[str]:
    """The connections *app* never offers; empty for an app with no entry."""
    return APP_EXCLUDED_CONNECTIONS.get(app, frozenset())
