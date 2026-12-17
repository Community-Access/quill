"""How much a reasoning model may think, and what to say when it ran out.

OpenAI's chat models since GPT-5 reason before they answer, and the reasoning
is paid out of the same allowance as the answer: ``max_completion_tokens`` is
"an upper bound for the number of tokens that can be generated for a
completion, including visible output tokens and reasoning tokens" (Chat
Completions reference, read 2026-12-15). Left at the default effort
(``medium``), a 1,024-token allowance can be spent on thinking alone, and the
reply comes back with ``finish_reason: "length"`` and no text at all.

QUILL's tasks through this path are quick ones -- rewrite, summarise, chat,
describe a picture -- so it asks for the lowest effort each model accepts:

- ``gpt-6-luna`` (the default since 2026-12-15) lists ``none`` among its
  efforts (https://developers.openai.com/api/docs/models/gpt-6-luna).
- Every other reasoning model gets ``low``: the reasoning guide says some
  GPT-6 models refuse ``none`` (GPT-6 Astra, GPT-6.1 Sol, GPT-6.2 Astra and
  Sol) and GPT-6.1 Sol refuses ``minimal`` too, while ``low`` is accepted
  throughout (https://developers.openai.com/api/docs/guides/reasoning).

The allowance is raised to :data:`REASONING_FLOOR` for those models. It is a
ceiling, not a charge -- the reply costs what it uses -- and OpenAI recommends
"reserving at least 25,000 tokens for reasoning and outputs" (same guide).

Only OpenAI's own host gets either field. OpenRouter and custom hosts route to
models QUILL cannot vouch for, and an unknown field there is a 400.
"""

from __future__ import annotations

import re

__all__ = [
    "REASONING_FLOOR",
    "SPENT_THINKING_MESSAGE",
    "completion_fields",
    "is_reasoning_model",
    "reasoning_effort",
    "spent_thinking",
]

#: OpenAI's recommended reservation for reasoning plus the answer.
REASONING_FLOOR = 25_000

#: Said instead of nothing when the allowance went to thinking (never silence).
SPENT_THINKING_MESSAGE = (
    "The AI used its whole allowance thinking and wrote no answer. "
    "Try again, or ask for something shorter."
)

#: GPT-5 and later, and the o-series (o1, o3, o4-mini ...).
_REASONING = re.compile(r"^(gpt-[5-9]|gpt-\d{2,}|o\d)")

#: Models whose own page lists ``none`` as an effort.
_NONE_OK = frozenset({"gpt-6-luna"})

#: Snapshot suffix, as model_fallback strips it.
_SNAPSHOT = re.compile(r"-\d{4}-\d{2}-\d{2}$")


def _base(model: str) -> str:
    name = (model or "").strip().lower()
    return _SNAPSHOT.sub("", name.removeprefix("openai/"))


def is_reasoning_model(model: str) -> bool:
    """True for an OpenAI model that spends reasoning tokens before answering."""
    name = _base(model)
    # The search models and gpt-5-chat-latest do not reason and refuse the field.
    return bool(_REASONING.match(name)) and "search" not in name and "-chat" not in name


def reasoning_effort(model: str) -> str | None:
    """The lowest effort *model* accepts, or None for a model that does not reason."""
    if not is_reasoning_model(model):
        return None
    return "none" if _base(model) in _NONE_OK else "low"


def completion_fields(provider: str, model: str, max_tokens: int | None) -> dict[str, object]:
    """The answer-length fields for one chat request body.

    OpenAI's host gets ``max_completion_tokens`` (GPT-6 refuses ``max_tokens``),
    raised to :data:`REASONING_FLOOR` and paired with ``reasoning_effort`` for a
    reasoning model. Every other OpenAI-compatible host keeps ``max_tokens``.
    ``None`` asks for no ceiling at all.
    """
    if provider.strip().lower() != "openai":
        return {} if max_tokens is None else {"max_tokens": max_tokens}
    effort = reasoning_effort(model)
    fields: dict[str, object] = {}
    if max_tokens is not None:
        floor = REASONING_FLOOR if effort is not None else 0
        fields["max_completion_tokens"] = max(max_tokens, floor)
    if effort is not None:
        fields["reasoning_effort"] = effort
    return fields


def spent_thinking(payload: object) -> str | None:
    """:data:`SPENT_THINKING_MESSAGE` when a chat reply ran out of room with no text."""
    if not isinstance(payload, dict):
        return None
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return None
    first = choices[0]
    message = first.get("message")
    text = message.get("content") if isinstance(message, dict) else None
    if isinstance(text, str) and text.strip():
        return None
    if str(first.get("finish_reason") or "").lower() == "length":
        return SPENT_THINKING_MESSAGE
    return None
