"""Why an agent task stopped, said plainly per layer (#2612), and held at a limit (#2617)."""

from __future__ import annotations

import importlib
import inspect
import re
from datetime import UTC, datetime, timedelta

import pytest

from quill.core.ai import task_failures as tf
from quill.core.ai.chatgpt_errors import ChatGptLimitError, ChatGptSignedOutError
from quill.core.ai.copilot_chat_parts import CopilotLimitReached, CopilotNotForAccount
from quill.core.ai.gateway_errors import GatewayOfflineError, GatewayQuotaError
from quill.core.ai.harness import codex
from quill.core.error_codes import CodedError


def _coded_classes() -> list[type[CodedError]]:
    found: list[type[CodedError]] = []
    for name in tf.AGENT_ERROR_MODULES:
        module = importlib.import_module(name)
        for _n, cls in inspect.getmembers(module, inspect.isclass):
            if issubclass(cls, CodedError) and cls.__module__ == name and cls.code:
                found.append(cls)
    return found


def test_every_agent_window_error_code_has_a_row() -> None:
    """GATE-EC style: a new coded error the windows can show needs its sentence."""
    classes = _coded_classes()
    assert len(classes) > 30
    missing = sorted({cls.code for cls in classes} - set(tf.EXPLANATIONS))
    assert missing == []


@pytest.mark.parametrize("code", sorted(tf.EXPLANATIONS))
def test_each_row_is_plain_and_names_no_key(code: str) -> None:
    layer, sentence, remedy = tf.EXPLANATIONS[code]
    assert isinstance(layer, tf.Layer) and layer is not tf.Layer.UNKNOWN
    text = f"{sentence} {remedy}"
    assert sentence.strip()
    assert "QUILL-" not in text
    assert not re.search(r"\b(?:Ctrl|Alt|Shift|Control|F\d{1,2}|Press)\b", text), text
    assert not re.search(r"\b(?:try|trying|retrying) again automatically\b", text, re.I)
    if layer is not tf.Layer.LIMIT:
        assert text.rstrip().endswith("."), text


@pytest.mark.parametrize(
    ("error", "layer"),
    [
        (GatewayOfflineError("No internet."), tf.Layer.NETWORK),
        (ChatGptSignedOutError("Signed out."), tf.Layer.SIGN_IN),
        (CopilotNotForAccount("Off."), tf.Layer.PROVIDER),
        (CopilotLimitReached("Spent."), tf.Layer.LIMIT),
        (ConnectionResetError("reset by peer"), tf.Layer.NETWORK),
        (KeyError("model"), tf.Layer.QUILL),
    ],
)
def test_each_layer_is_named_from_the_exception(error: BaseException, layer: tf.Layer) -> None:
    said = tf.explain(str(error), tf.failure_code(error))
    assert said.layer is layer
    assert said.detail == str(error).strip()  # the raw words are kept, not spoken


def test_distinct_refusals_are_never_one_credential_error() -> None:
    """Blind Pilot's five faults read as one: here each says its own layer."""
    layers = {
        tf.explain(str(GatewayOfflineError("x"))).layer,
        tf.explain(str(ChatGptSignedOutError("x"))).layer,
        tf.explain(str(CopilotNotForAccount("x"))).layer,
        tf.explain(str(ChatGptLimitError("x"))).layer,
        tf.explain("", tf.TASK_INTERNAL).layer,
    }
    assert len(layers) == 5


def test_the_code_prefix_alone_is_enough_and_never_spoken() -> None:
    said = tf.explain("[QUILL-AI-COPILOT-SIGNIN-ENDED] GitHub said 401.")
    assert said.code == "QUILL-AI-COPILOT-SIGNIN-ENDED"
    assert "QUILL-" not in said.spoken
    assert said.detail.startswith("[QUILL-AI-COPILOT-SIGNIN-ENDED]")


def test_codex_sentences_without_a_class_are_recognised() -> None:
    assert tf.explain(codex.LIMIT_SENTENCE).code == tf.CODEX_LIMIT
    assert tf.explain(codex._SIGNED_OUT).layer is tf.Layer.SIGN_IN


def test_unknown_words_keep_their_own_sentence() -> None:
    said = tf.explain("The task stopped after 40 requests to Copilot.")
    assert said.layer is tf.Layer.UNKNOWN
    assert said.spoken == "The task stopped after 40 requests to Copilot."
    assert said.detail == ""


def test_a_content_refusal_is_a_decline_not_a_failure() -> None:
    settled = tf.settle(
        "error", "[QUILL-AI-OWN-KEY-FAILED] Blocked by the content filter.", acted=False
    )
    assert settled.status == "declined"
    assert "declined" in settled.said and "not sent again" in settled.said


@pytest.mark.parametrize("reply", ["", "   ", "I'm sorry, but I can't help with that request."])
def test_an_empty_or_refusing_reply_is_declined(reply: str) -> None:
    settled = tf.settle("completed", final_text=reply, acted=False)
    assert settled.status == "declined"
    assert settled.said.startswith(tf.DECLINED_SENTENCE)


def test_a_task_that_acted_or_answered_is_not_declined() -> None:
    assert tf.settle("completed", final_text="", acted=True).status == "completed"
    answer = "I can't help noticing the headings skip a level, so I fixed them."
    assert tf.settle("completed", final_text=answer * 10, acted=False).status == "completed"


def test_a_limit_pauses_with_its_reset_time() -> None:
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC).astimezone()
    later = now.replace(hour=15, minute=40)
    error = GatewayQuotaError("Used up.", reset_at=later.isoformat())
    settled = tf.settle("error", str(error), tf.failure_code(error), acted=False)
    assert settled.status == "paused"
    phrase = tf.reset_phrase(later.isoformat(), now=now)
    assert phrase == "it resets at 3:40 PM"
    status = tf.paused_status(tf.explain(str(error)), later.isoformat(), now=now)
    assert status == "Paused: your QUILL AI allowance is used up, it resets at 3:40 PM."
    assert "Nothing was sent again" in settled.said and "Resume" in settled.said


def test_a_limit_on_another_day_names_the_day() -> None:
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC).astimezone()
    tomorrow = now + timedelta(days=1)
    assert tf.reset_phrase(tomorrow.isoformat(), now=now).startswith("it resets on December")


def test_a_limit_without_a_reset_says_quill_cannot_tell() -> None:
    settled = tf.settle("error", str(CopilotLimitReached("Spent.")), acted=False)
    assert settled.status == "paused"
    assert "QUILL cannot tell when it resets" in settled.said
    assert settled.status_text.startswith("Paused: your GitHub Copilot limit is reached")


def test_a_providers_limit_words_pause_even_without_a_code() -> None:
    settled = tf.settle("error", "429 Too Many Requests: rate limit exceeded", acted=False)
    assert settled.status == "paused"


def test_every_limit_code_is_a_limit_row() -> None:
    assert tf.CODEX_LIMIT in tf.LIMIT_CODES
    assert "QUILL-AI-COPILOT-LIMIT" in tf.LIMIT_CODES
    assert "QUILL-AI-GATEWAY-OFFLINE" not in tf.LIMIT_CODES
