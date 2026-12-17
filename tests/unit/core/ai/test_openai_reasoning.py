"""GPT-6 reasons out of the answer's allowance: lowest effort, room to think, never silence."""

from __future__ import annotations

import json

import pytest

import quill.core.ai_chat as ai_chat
import quill.core.assistant_ai as assistant_ai
from quill.core.ai import openai_reasoning
from quill.core.ai.openai_reasoning import (
    REASONING_FLOOR,
    SPENT_THINKING_MESSAGE,
    completion_fields,
    reasoning_effort,
    spent_thinking,
)
from quill.core.ai.vision import build_image_description_body
from quill.core.assistant_ai import AssistantConnectionSettings, build_chat_body

_SPENT = {
    "choices": [{"message": {"role": "assistant", "content": ""}, "finish_reason": "length"}],
    "usage": {"completion_tokens_details": {"reasoning_tokens": 1024}},
}


@pytest.mark.parametrize(
    ("model", "effort"),
    [
        ("gpt-6-luna", "none"),
        ("gpt-6-luna-2026-11-01", "none"),
        ("openai/gpt-6-luna", "none"),
        ("gpt-6.1-terra", "low"),
        ("gpt-6.2-sol", "low"),
        ("gpt-5.6-terra", "low"),
        ("o4-mini", "low"),
        ("gpt-5-search-api", None),
        ("gpt-5-chat-latest", None),
        ("gpt-4o", None),
        ("llama3", None),
    ],
)
def test_the_lowest_effort_each_model_accepts(model: str, effort: str | None) -> None:
    assert reasoning_effort(model) == effort


def test_openai_reasoning_models_get_room_and_the_lowest_effort() -> None:
    assert completion_fields("openai", "gpt-6-luna", 1024) == {
        "max_completion_tokens": REASONING_FLOOR,
        "reasoning_effort": "none",
    }
    assert completion_fields("openai", "gpt-6.1-terra", 16) == {
        "max_completion_tokens": REASONING_FLOOR,
        "reasoning_effort": "low",
    }
    # A larger ask than the floor is kept; None keeps "no ceiling" but still sets the effort.
    assert completion_fields("openai", "gpt-6-luna", 64_000)["max_completion_tokens"] == 64_000
    assert completion_fields("openai", "gpt-6-luna", None) == {"reasoning_effort": "none"}


def test_other_hosts_and_non_reasoning_models_are_unchanged() -> None:
    assert completion_fields("openrouter", "openai/gpt-6-luna", 1024) == {"max_tokens": 1024}
    assert completion_fields("custom", "gpt-6-luna", 1024) == {"max_tokens": 1024}
    assert completion_fields("openai", "gpt-5-search-api", 1024) == {"max_completion_tokens": 1024}


def test_every_openai_body_builder_carries_the_fields() -> None:
    chat = build_chat_body("openai", "gpt-6-luna", "hi")
    assert chat["max_completion_tokens"] == REASONING_FLOOR and chat["reasoning_effort"] == "none"
    assert "max_tokens" not in chat
    picture = build_image_description_body("openai", "gpt-6-luna", "describe", "QUJD", "image/png")
    assert picture["reasoning_effort"] == "none" and "max_tokens" not in picture


def test_ai_chat_sends_the_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: dict[str, object] = {}

    def fake_post(url: str, payload: dict, headers: dict, timeout: int) -> dict:  # type: ignore[type-arg]
        sent.update(payload)
        return {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}

    monkeypatch.setattr(ai_chat, "_post_json", fake_post)
    assert ai_chat.send_prompt("openai", "gpt-6-luna", "hi", api_key="k") == "ok"
    assert sent["reasoning_effort"] == "none"
    assert sent["max_completion_tokens"] == REASONING_FLOOR


def test_spent_thinking_is_recognised_and_a_real_answer_is_not() -> None:
    assert spent_thinking(_SPENT) == SPENT_THINKING_MESSAGE
    assert (
        spent_thinking({"choices": [{"message": {"content": "hi"}, "finish_reason": "length"}]})
        is None
    )
    assert (
        spent_thinking({"choices": [{"message": {"content": ""}, "finish_reason": "stop"}]}) is None
    )
    assert spent_thinking(None) is None and spent_thinking({}) is None


def test_ai_chat_says_a_sentence_instead_of_returning_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ai_chat, "_post_json", lambda *_a: _SPENT)
    with pytest.raises(ai_chat.AIChatProviderError, match="allowance thinking"):
        ai_chat.send_prompt("openai", "gpt-6-luna", "hi", api_key="k")


class _Reply:
    def __init__(self, payload: object) -> None:
        self._data = json.dumps(payload).encode("utf-8")
        self.headers: dict[str, str] = {}

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False

    def read(self, _size: int = -1) -> bytes:
        return self._data


def test_assistant_chat_reports_the_spent_allowance_once(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[bytes] = []

    def fake_urlopen(
        request: object, timeout: float | None = None, context: object = None
    ) -> _Reply:
        calls.append(request.data)  # type: ignore[attr-defined]
        return _Reply(_SPENT)

    monkeypatch.setattr(assistant_ai, "urlopen", fake_urlopen)
    monkeypatch.setattr(assistant_ai.time, "sleep", lambda _s: None)
    settings = AssistantConnectionSettings(
        provider="openai", host="https://api.openai.com", model="gpt-6-luna"
    )
    text, error = assistant_ai.generate_assistant_response(settings, "k", "hi")
    assert text is None
    assert error == openai_reasoning.SPENT_THINKING_MESSAGE
    assert len(calls) == 1  # not retried: asking again would spend it again
    body = json.loads(calls[0])
    assert body["reasoning_effort"] == "none"
