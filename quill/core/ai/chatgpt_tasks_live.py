"""The hidden switch for agent tasks on My ChatGPT plan, for the owner's live check.

Do a Document Task (and Do a Project Task) on a ChatGPT plan run through
QUILL's own tool loop, sending QUILL's tools to OpenAI's Responses API as
function tools (:mod:`quill.core.ai.harness.chatgpt_tools`). No Codex program
is involved. Until a live check on a real plan says the route works, it is off
for everyone: ``QUILL_CHATGPT_TASKS_LIVE_CHECK=1`` turns it on for one run,
modelled on ``QUILL_CODEX_LIVE_CHECK`` in :mod:`quill.core.ai.codex_pause`.
It is not a setting and no guide mentions it
(``docs/engineering/chatgpt-tasks-live-check.md``).

Off, nothing changes: My ChatGPT plan claims no agent tasks
(:mod:`quill.core.ai.connection_caps`) and no task engine is offered for it.

wx-free and strict-typed. Imports nothing from the AI layer, so the capability
registry can read it without a cycle.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

__all__ = ["CLAIM_SOURCE", "LIVE_CHECK_ENV", "chatgpt_tasks_on", "tasks_claim"]

#: Set to 1 to run agent tasks on My ChatGPT plan for one run.
LIVE_CHECK_ENV = "QUILL_CHATGPT_TASKS_LIVE_CHECK"


def chatgpt_tasks_on(environ: Mapping[str, str] | None = None) -> bool:
    """Whether agent tasks may run on My ChatGPT plan in this run."""
    env = os.environ if environ is None else environ
    return str(env.get(LIVE_CHECK_ENV, "") or "").strip() == "1"


#: Where the switched-on claim comes from, for GATE-CAPS (every claim names one).
CLAIM_SOURCE = (
    "QUILL_CHATGPT_TASKS_LIVE_CHECK=1 only (chatgpt_tasks_live.py): Responses API "
    "function tools on the plan (developers.openai.com/siwc/token-sharing-open-source/"
    "models-and-inference), QUILL's own loop; quill/core/ai/harness/chatgpt_tools.py"
)


def tasks_claim(off_source: str, environ: Mapping[str, str] | None = None) -> tuple[bool, str, str]:
    """My ChatGPT plan's agent-tasks claim as ``(supported, source, note)``.

    Off, exactly the claim the plan always made, with *off_source*; on, a
    claim that names the switch.
    """
    if chatgpt_tasks_on(environ):
        return True, CLAIM_SOURCE, "live check only"
    return False, off_source, ""
