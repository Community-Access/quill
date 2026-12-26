"""Whether Codex is withheld in this version: it is not (#2570).

Owner decision, 2026-12-25 (later the same day as the pause): Codex is offered
again, in every app that offers it, and will be tested on real plans before it
ships. QUILL ships OpenAI's code-mode helper, ``codex-code-mode-host.exe``,
beside the app-server, so the ``exec`` tool the pinned program offers can reach
QUILL's tools (``docs/engineering/codex-g3-live-check.md``, option 1). The
"Codex G3:" log lines stay, so a real run can still be read from the log.

The switch below is kept as the one line that withholds Codex again, should a
check need it: no row in Choose Your AI, never one of Auto's candidates, no
engine in the AI Hub's list, no agent harness. Nothing moves a stored choice
and nothing is said; a withheld choice reads as Auto.

wx-free and strict-typed.
"""

from __future__ import annotations

from quill.core.ai.connection_caps import CODEX

__all__ = ["CODEX_PAUSED", "codex_paused", "paused_connections"]

#: The one line: set to True to withhold Codex again.
CODEX_PAUSED: bool = False


def codex_paused() -> bool:
    """Whether Codex is withheld in this run."""
    return CODEX_PAUSED


def paused_connections() -> frozenset[str]:
    """The connections no app offers in this run (empty while Codex is on)."""
    return frozenset({CODEX}) if codex_paused() else frozenset()
