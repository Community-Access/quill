"""Connections an app never offers in Choose Your AI.

An excluded connection has no row in that app's Choose Your AI, is never one of
Auto's candidates, is never offered as a switch, and has no line in AI Usage.
GitHub Copilot and Codex are for writing and code: QUILL Scan reads paper and
Quill Weather reads forecasts, so offering them there is two rows every listener
hears on every visit and nobody can use (Jeff, 2026-12-07). A choice of one
made before this reads as no AI in use until another is chosen.

QUILL Scan goes further (Jeff, 2026-12-08): every AI feature it has reads or
makes a picture, and each of them sends straight to a company with the
person's own key. QUILL's free AI and a ChatGPT plan cannot carry those
requests, so offering them in Scan only invites the question of why nothing
works. Scan offers My own key, and Auto, which then has only that to choose;
and in Use My Own AI Key only the companies whose keys read pictures there
(:data:`APP_OWN_KEY_PROVIDERS`).

Keyed by app id (the ``APP_KEYMAPS`` key). wx-free and strict-typed.
"""

from __future__ import annotations

from quill.core.ai.connection_caps import CHATGPT, CODEX, COPILOT, FREE

__all__ = [
    "APP_EXCLUDED_CONNECTIONS",
    "APP_OWN_KEY_PROVIDERS",
    "excluded_connections",
    "own_key_providers",
]

APP_EXCLUDED_CONNECTIONS: dict[str, frozenset[str]] = {
    "scan": frozenset({FREE, CHATGPT, COPILOT, CODEX}),
    "weather": frozenset({COPILOT, CODEX}),
    # QUILL Capture asks about a recording's check and its frames, never about
    # code: the coding connections are two rows nobody there can use.
    "capture": frozenset({COPILOT, CODEX}),
}


#: The own-key companies an app offers, in order; an app with no entry offers all.
#: Scan's are the three whose keys read pictures on every model it uses.
APP_OWN_KEY_PROVIDERS: dict[str, tuple[str, ...]] = {
    "scan": ("openai", "gemini", "claude"),
}


def excluded_connections(app: str) -> frozenset[str]:
    """The connections *app* never offers; empty for an app with no entry."""
    return APP_EXCLUDED_CONNECTIONS.get(app, frozenset())


def own_key_providers(app: str) -> tuple[str, ...] | None:
    """The own-key companies *app* offers, or None for every one."""
    return APP_OWN_KEY_PROVIDERS.get(app)
