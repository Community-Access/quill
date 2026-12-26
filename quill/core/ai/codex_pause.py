"""Codex is paused in this version while gate G3 is checked (#2570).

Owner decision, 2026-12-25: offline, the pinned Codex app-server offered the
model its own ``exec`` tool and listed QUILL's tools only inside it, and
``exec`` needs a helper program QUILL does not ship. Until a live check settles
that (``docs/engineering/codex-g3-live-check.md``), Codex is not offered
anywhere: no row in Choose Your AI, never one of Auto's candidates, no engine
in the AI Hub's list, no agent harness. The code stays; turning Codex back on
is the one line below.

``QUILL_CODEX_LIVE_CHECK=1`` turns it back on for one run, for the owner's live
check only. It is not a setting and no guide mentions it.

Someone who had Codex chosen moves to My ChatGPT plan -- the same sign-in, and
where Codex's single requests already went (decision 21), which now runs agent
tasks through QUILL's own loop (:mod:`quill.core.ai.harness.chatgpt_tools`) --
and hears :data:`PAUSED_SENTENCE` once: the stored choice changes, so the next
launch has nothing to say.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from typing import Any

from quill.core.ai.connection_caps import CHATGPT, CODEX

__all__ = [
    "CODEX_PAUSED",
    "LIVE_CHECK_ENV",
    "PAUSED_SENTENCE",
    "codex_paused",
    "fall_back_from_paused",
    "paused_connections",
]

#: The one line: set to False to offer Codex again.
CODEX_PAUSED: bool = True

#: Set to 1 to offer Codex for one run, for the live check of gate G3.
LIVE_CHECK_ENV = "QUILL_CODEX_LIVE_CHECK"

#: Said once to someone whose stored choice was Codex.
PAUSED_SENTENCE = (
    "Codex is paused in this version, so My ChatGPT plan now answers your requests "
    "and runs your tasks."
)


def codex_paused(environ: Mapping[str, str] | None = None) -> bool:
    """Whether Codex is withheld in this run."""
    if not CODEX_PAUSED:
        return False
    env = os.environ if environ is None else environ
    return str(env.get(LIVE_CHECK_ENV, "") or "").strip() != "1"


def paused_connections(environ: Mapping[str, str] | None = None) -> frozenset[str]:
    """The connections no app offers in this run (empty once Codex is back)."""
    return frozenset({CODEX}) if codex_paused(environ) else frozenset()


def fall_back_from_paused(
    settings: Any,
    *,
    save: Callable[[], None] | None = None,
    environ: Mapping[str, str] | None = None,
) -> str:
    """Move a stored Codex choice to My ChatGPT plan; the sentence to say, or "".

    The choice is saved at once, so the sentence is said once and never again
    on a later launch.
    """
    if settings is None or not codex_paused(environ):
        return ""
    stored = str(getattr(settings, "ai_connection", "") or "").strip().lower()
    if stored != CODEX:
        return ""
    settings.ai_connection = CHATGPT
    if save is not None:
        try:
            save()
        except Exception:  # noqa: BLE001 - the move holds for this session regardless
            pass
    return PAUSED_SENTENCE
