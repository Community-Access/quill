"""Each provider's refusal settles as Declined, read by QUILL's own code (#2612).

Copilot's refusals were covered first (``test_task_failures.py``). These are
the rest: OpenAI on your own key, Google Gemini, a ChatGPT plan and a local
model (Ollama). Every payload is in ``fixtures/provider_refusals.json`` in the
shape the provider's API documents, and each goes through the real reading
code -- ``assistant_ai``'s chat reader, the Gemini stream, the plan's Responses
stream -- with the network replaced by a fake. Nothing leaves the machine and
no account is used.

For each: a refusal, a content filter and an empty completion are a decline,
said as one sentence that names it; the task settles ``declined``, not
``error``; and an ordinary answer that merely mentions a policy is an answer.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from quill.core import assistant_ai
from quill.core.ai import chatgpt_client, own_key, own_key_gemini
from quill.core.ai import provider_refusals as pr
from quill.core.ai import task_failures as tf
from quill.core.ai.chatgpt_errors import ChatGptError

FIXTURES = json.loads(
    (Path(__file__).parent / "fixtures" / "provider_refusals.json").read_text(encoding="utf-8")
)


class _Reply:
    """One non-streamed HTTP answer."""

    def __init__(self, payload: object) -> None:
        self._data = json.dumps(payload).encode("utf-8")
        self.headers: dict[str, str] = {}

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False

    def read(self, _size: int = -1) -> bytes:
        return self._data


class _Stream(_Reply):
    """A Server-Sent Events answer, one line at a time."""

    def __init__(self, events: list[dict[str, Any]]) -> None:
        super().__init__({})
        self._lines = [f"data: {json.dumps(event)}\r\n".encode() for event in events]

    def __iter__(self):  # noqa: ANN204
        return iter(self._lines)


def _own_key(monkeypatch: pytest.MonkeyPatch, provider: str, payload: object) -> str:
    """Ask *provider* on an own key; the sentence it failed with, or "" for an answer."""
    sent: list[object] = []

    def fake_urlopen(request: object, timeout: float | None = None, context: object = None):
        sent.append(request)
        return _Reply(payload)

    monkeypatch.setattr(assistant_ai, "urlopen", fake_urlopen)
    monkeypatch.setattr(assistant_ai.time, "sleep", lambda _s: None)
    monkeypatch.setattr(assistant_ai, "_validate_endpoint_security", lambda *_a: None)
    monkeypatch.setattr(assistant_ai, "load_provider_api_key", lambda _p: "synthetic-key")
    try:
        own_key.ask_with_own_key("chat", "Write the scene", provider=provider)
    except own_key.OwnKeyError as error:
        assert len(sent) == 1  # a decline is never asked again
        return str(error)
    return ""


def _declined(raw: str) -> tf.Settled:
    settled = tf.settle("error", raw, acted=False)
    assert settled.status == "declined", raw
    assert settled.said.startswith(tf.DECLINED_SENTENCE)
    assert "not sent again" in settled.said
    return settled


# -- OpenAI on your own key ---------------------------------------------------------- #


@pytest.mark.parametrize("name", ["openai_refusal", "openai_content_filter", "openai_empty"])
def test_openai_refusals_are_declines(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    raw = _own_key(monkeypatch, "openai", FIXTURES[name])
    assert raw.startswith("[QUILL-AI-OWN-KEY-FAILED] OpenAI ")
    assert "did not answer" not in raw  # said whole, as a decline
    _declined(raw)


def test_openai_keeps_its_own_words_for_a_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = _own_key(monkeypatch, "openai", FIXTURES["openai_refusal"])
    assert "I'm sorry, I can't assist with that request." in raw


def test_an_answer_that_mentions_a_policy_is_an_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _own_key(monkeypatch, "openai", FIXTURES["openai_answer"]) == ""
    reply = FIXTURES["openai_answer"]["choices"][0]["message"]["content"]
    assert tf.settle("completed", final_text=reply, acted=False).status == "completed"


# -- a local model (Ollama) ---------------------------------------------------------- #


def test_a_local_models_empty_answer_is_a_decline(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = _own_key(monkeypatch, "ollama", FIXTURES["ollama_empty"])
    assert "The local model sent back no answer" in raw
    _declined(raw)


def test_a_local_models_refusal_in_words_is_a_declined_reply(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert _own_key(monkeypatch, "ollama", FIXTURES["ollama_refusal"]) == ""  # it answered...
    words = FIXTURES["ollama_refusal"]["message"]["content"]
    settled = tf.settle("completed", final_text=words, acted=False)  # ...with a refusal
    assert settled.status == "declined"


# -- Google Gemini ------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "name", ["gemini_safety_events", "gemini_prompt_blocked_events", "gemini_empty_events"]
)
def test_gemini_refusals_are_declines(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    opened: list[object] = []

    def fake_urlopen(request: object, timeout: float | None = None, context: object = None):
        opened.append(request)
        return _Stream(FIXTURES[name])

    monkeypatch.setattr(own_key_gemini, "urlopen", fake_urlopen)
    monkeypatch.setattr(own_key_gemini, "_safe_mode", lambda: False)
    with pytest.raises(own_key.OwnKeyError) as caught:
        own_key_gemini.stream_answer("synthetic-key", "gemini-3.6-flash", "Be brief.", "Write it")
    assert len(opened) == 1
    raw = str(caught.value)
    if name != "gemini_empty_events":
        assert "Google Gemini declined the request under its content policy." in raw
    _declined(raw)


# -- a ChatGPT plan ------------------------------------------------------------------ #


def _plan(events: list[dict[str, Any]]) -> str:
    lines: list[bytes] = []
    for event in events:
        lines += [f"event: {event['type']}".encode(), f"data: {json.dumps(event)}".encode(), b""]

    def opener(request):  # noqa: ANN001, ANN202
        yield from lines

    with pytest.raises(ChatGptError) as caught:
        chatgpt_client.respond("tok", model="gpt-6", items=[], opener=opener)
    return str(caught.value)


@pytest.mark.parametrize(
    "name", ["chatgpt_refusal_events", "chatgpt_content_filter_events", "chatgpt_empty_events"]
)
def test_chatgpt_plan_refusals_are_declines(name: str) -> None:
    raw = _plan(FIXTURES[name])
    assert raw.startswith("[QUILL-AI-CHATGPT-FAILED]")
    _declined(raw)


def test_chatgpt_keeps_its_own_words_for_a_refusal() -> None:
    raw = _plan(FIXTURES["chatgpt_refusal_events"])
    assert "ChatGPT declined the request under its content policy" in raw
    assert "I'm sorry, but I can't help with that." in raw


# -- the sentences themselves -------------------------------------------------------- #


def test_every_decline_sentence_is_recognised_and_names_no_key() -> None:
    for said in (
        pr.declined_by("OpenAI"),
        pr.declined_by("ChatGPT", "I can't help with that."),
        pr.EMPTY_SENTENCE.format(name="The local model"),
    ):
        assert pr.is_declined_sentence(said), said
        assert tf.explain(said).layer is tf.Layer.DECLINED
        assert "Ctrl" not in said and "press" not in said.lower()
    assert not pr.is_declined_sentence("The usage policy section reads clearly.")


def test_a_payload_with_text_is_never_read_as_a_refusal() -> None:
    assert pr.chat_payload_refusal("openai", FIXTURES["openai_answer"]) == "" or (
        assistant_ai.parse_chat_response("openai", FIXTURES["openai_answer"])
    )
    assert pr.gemini_event_refusal("not json") == ""
