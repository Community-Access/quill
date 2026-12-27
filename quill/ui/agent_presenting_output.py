"""Explicitly owner-installed protection for existing presentation-only routes.

The owner still must close/rebuild all old dialogs and native reader caches
before enabling anything. No toggle or setting here; raw model/broker data
never becomes authority through these output helpers.
"""

from __future__ import annotations

from typing import Any, cast

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.presented_conversation import ConversationReader, presented_reader

REVIEW_HELD = "Exit Presenting before reviewing or answering this request. It is still waiting."


def presentation_policy(window: Any) -> Presenting:
    direct = getattr(window, "_presentation_policy", None)
    if isinstance(direct, Presenting):
        return direct
    reader = getattr(window, "_model", None)
    policy = getattr(reader, "policy", None)
    return policy if isinstance(policy, Presenting) else Presenting()


def presenting(window: Any) -> bool:
    return presentation_policy(window).enabled


def protected_text(window: Any, text: str) -> str:
    return presentation_policy(window).text(text)


def conversation_output_pairs(window: Any) -> list[tuple[str, str]]:
    """The actual hosted list/accessible view/copy route; never the engine's context."""
    conversation = window._conversation
    if not presenting(window):
        return [(turn.speaker, turn.text) for turn in conversation.turns]
    return presented_reader(conversation.model, enabled=True).messages()


def reader_for_output(window: Any) -> ConversationReader:
    """Fresh read projection if an actual model still backs a presentation action."""
    model = window._model
    if not presenting(window):
        return cast(ConversationReader, model)
    if isinstance(getattr(model, "policy", None), Presenting):
        return cast(ConversationReader, model)
    return presented_reader(model, enabled=True)
