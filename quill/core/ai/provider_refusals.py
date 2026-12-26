"""What each provider sends when it declines, read the same way everywhere (#2612) -- wx-free.

A refusal rarely arrives as an error. OpenAI's chat answer comes back with
``content`` empty and a ``refusal`` string, or ``finish_reason:
"content_filter"``; Gemini sends a candidate whose ``finishReason`` is
``SAFETY`` (or a ``promptFeedback.blockReason`` and no candidate at all);
Anthropic stops with ``stop_reason: "refusal"``; the ChatGPT plan's Responses
stream sends ``response.refusal.delta`` events instead of text, or ends
``response.incomplete`` for a content filter; and a local model (Ollama, LM
Studio) simply answers in words, or with nothing.

Before 2026-12-25 every one of those reached the person as "the answer was
empty" or "an invalid response" -- a fault, when nothing was broken and the
fix is to ask differently. This module turns each signal into **one sentence
that names a decline** (:func:`declined_by`), worded so the shared classifier
(:func:`quill.core.ai.picture_declines.is_declined_failure`) reads it as one,
and so :func:`quill.core.ai.task_failures.explain` settles the task, or the
Ask conversation, as *Declined* -- never retried and never a reason to switch
providers.

The payload shapes are recorded in
``tests/unit/core/ai/fixtures/provider_refusals.json``; the test runs each
through the real reading code rather than through this module alone.
"""

from __future__ import annotations

import re
from typing import Any

__all__ = [
    "EMPTY_SENTENCE",
    "GEMINI_BLOCK_REASONS",
    "chat_payload_refusal",
    "declined_by",
    "gemini_event_refusal",
    "is_declined_sentence",
]

#: Gemini's finish reasons that mean the answer was withheld, not finished.
GEMINI_BLOCK_REASONS: frozenset[str] = frozenset({
    "SAFETY",
    "PROHIBITED_CONTENT",
    "BLOCKLIST",
    "SPII",
    "IMAGE_SAFETY",
    "RECITATION",
})

#: An empty completion is a decline too: nothing failed, nothing came back.
EMPTY_SENTENCE = "{name} sent back no answer, so it declined the request."


def declined_by(name: str, words: str = "") -> str:
    """The one sentence for a refusal from *name*, with its own *words* when it gave any."""
    said = " ".join((words or "").split()).strip()
    lead = f"{name} declined the request under its content policy"
    return f"{lead}: {said.rstrip('.')}." if said else f"{lead}."


_OURS = re.compile(
    r"^[\w .()-]{1,40} (?:declined the request under its content policy|sent back (?:no|an "
    r"empty) answer, so (?:it|[\w ]{1,30}) declined the request)",
)


def is_declined_sentence(text: str) -> bool:
    """Whether *text* opens with one of this module's own decline sentences."""
    return bool(_OURS.match(" ".join((text or "").split())))


def _provider_name(provider: str) -> str:
    return {
        "openai": "OpenAI",
        "openrouter": "OpenRouter",
        "gemini": "Google Gemini",
        "claude": "Anthropic",
        "ollama": "The local model",
        "ollama_cloud": "Ollama",
    }.get(provider, "The AI provider")


def _gemini_refusal(payload: dict[str, Any], name: str) -> str:
    feedback = payload.get("promptFeedback")
    if isinstance(feedback, dict) and feedback.get("blockReason"):
        return declined_by(name)
    candidates = payload.get("candidates")
    if isinstance(candidates, list) and candidates and isinstance(candidates[0], dict):
        reason = str(candidates[0].get("finishReason") or "").upper()
        if reason in GEMINI_BLOCK_REASONS:
            return declined_by(name)
    return ""


def gemini_event_refusal(data: str) -> str:
    """The decline sentence for one Gemini stream event's JSON, or ""."""
    import json

    try:
        payload = json.loads(data)
    except (TypeError, ValueError):
        return ""
    return _gemini_refusal(payload, "Google Gemini") if isinstance(payload, dict) else ""


def chat_payload_refusal(provider: str, payload: object) -> str:
    """The decline sentence for a chat answer that carried no text, or "".

    Only called once the ordinary reading found no text, so a long answer that
    happens to mention a policy is never mistaken for a refusal.
    """
    if not isinstance(payload, dict):
        return ""
    provider = (provider or "").strip().lower()
    name = _provider_name(provider)
    if provider == "gemini":
        return _gemini_refusal(payload, name)
    if provider == "claude":
        if str(payload.get("stop_reason") or "") == "refusal":
            return declined_by(name)
        return ""
    if provider == "ollama":
        message = payload.get("message")
        finished = payload.get("done") is True or "response" in payload
        if finished and (isinstance(message, dict) or "response" in payload):
            return EMPTY_SENTENCE.format(name=name)
        return ""
    choices = payload.get("choices")
    if not (isinstance(choices, list) and choices and isinstance(choices[0], dict)):
        return ""
    first = choices[0]
    message = first.get("message")
    refusal = message.get("refusal") if isinstance(message, dict) else None
    if isinstance(refusal, str) and refusal.strip():
        return declined_by(name, refusal)
    finish = str(first.get("finish_reason") or "")
    if finish == "content_filter":
        return declined_by(name)
    if finish == "stop" and isinstance(message, dict):
        return EMPTY_SENTENCE.format(name=name)
    return ""
