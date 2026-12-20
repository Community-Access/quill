"""AI core parsing and classification correctness (tracker #4707).

#3162 non-finite usage values, #3160 the exact alt attribute, #3166 Document
Q&A follow-ups, #2938 key failures by QUILL's own sentence, #2940 the bounded
sidecar read. In-memory fakes only: no provider is reached.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from quill.core.ai import (
    chatgpt_usage,
    connection_usage,
    document_qa,
    grammar_check,
    sidecar_context,
    spell_check,
    thesaurus,
)
from quill.core.ai.doc_images import list_document_images, with_alt_text
from quill.core.ai.provider_errors import is_key_failure
from quill.core.assistant_ai import (
    ASSISTANT_KEY_UNLOCK_FAILED_MESSAGE,
    AssistantConnectionSettings,
    _api_key_required_message,
    _message_for_category,
)

_CONN = AssistantConnectionSettings(provider="openai", model="gpt-4o-mini")
_BAD_KEY = _message_for_category("auth_invalid", endpoint="")


# -- #3162 ---------------------------------------------------------------------


@pytest.mark.parametrize("value", ["inf", "-inf", "Infinity", "nan", "1e999", "-5"])
def test_a_non_finite_or_negative_header_is_no_count(value: str) -> None:
    connection_usage.clear_rate_limits()
    connection_usage.remember_rate_limits(
        "openai",
        {"x-ratelimit-remaining-requests": value, "x-ratelimit-remaining-tokens": "120"},
    )
    snapshot = connection_usage.last_rate_limits("openai")
    assert snapshot is not None
    assert snapshot.remaining_requests is None
    assert snapshot.remaining_tokens == 120
    connection_usage.clear_rate_limits()


def test_only_non_finite_headers_keep_the_last_real_numbers() -> None:
    connection_usage.clear_rate_limits()
    connection_usage.remember_rate_limits("openai", {"x-ratelimit-remaining-requests": "7"})
    connection_usage.remember_rate_limits(
        "openai",
        {"x-ratelimit-remaining-requests": "inf", "x-ratelimit-remaining-tokens": "nan"},
    )
    snapshot = connection_usage.last_rate_limits("openai")
    assert snapshot is not None and snapshot.remaining_requests == 7
    connection_usage.clear_rate_limits()


def test_a_local_record_holding_infinity_reads_as_zero(tmp_path: Path) -> None:
    now = datetime(2026, 12, 19, 10, 0)
    path = chatgpt_usage.usage_path(tmp_path, "chatgpt")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '{"version": 1, "days": {"2026-12-19": '
        '{"requests": Infinity, "input_tokens": NaN, "output_tokens": 3}}}',
        encoding="utf-8",
    )
    count = chatgpt_usage.local_count(tmp_path, "chatgpt", now=now)
    assert count.requests_today == 0
    assert count.input_tokens_today == 0
    assert count.output_tokens_today == 3


def test_recording_non_finite_tokens_never_raises(tmp_path: Path) -> None:
    now = datetime(2026, 12, 19, 10, 0)
    chatgpt_usage.record_request(
        tmp_path,
        "chatgpt",
        input_tokens=float("inf"),  # type: ignore[arg-type]
        output_tokens=float("nan"),  # type: ignore[arg-type]
        now=now,
    )
    count = chatgpt_usage.local_count(tmp_path, "chatgpt", now=now)
    assert count.requests_today == 1
    assert count.input_tokens_today == 0 and count.output_tokens_today == 0


# -- #3160 ---------------------------------------------------------------------


def test_data_alt_is_kept_and_alt_is_added() -> None:
    text = '<img data-alt="keep me" src="a.png">'
    revised = with_alt_text(text, 1, "A chart")
    assert 'data-alt="keep me"' in revised
    assert 'alt="A chart"' in revised.replace('data-alt="keep me"', "")
    assert list_document_images(revised)[0].alt_text == "A chart"


def test_data_alt_is_kept_and_the_real_alt_is_replaced() -> None:
    text = '<img data-alt="keep me" src="a.png" alt="old">'
    revised = with_alt_text(text, 1, "new")
    assert revised == '<img data-alt="keep me" src="a.png" alt="new">'


def test_alt_text_inside_another_attribute_is_not_touched() -> None:
    text = '<img title="alt=\'x\'" src="a.png">'
    revised = with_alt_text(text, 1, "Photo")
    assert "title=\"alt='x'\"" in revised
    assert revised.startswith('<img alt="Photo" ')


def test_an_unquoted_alt_is_replaced_not_doubled() -> None:
    revised = with_alt_text('<img src="a.png" alt=old>', 1, "new")
    assert revised.count("alt=") == 1
    assert 'alt="new"' in revised


# -- #2938 ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "error",
    [
        _BAD_KEY,
        _message_for_category("forbidden", endpoint=""),
        ASSISTANT_KEY_UNLOCK_FAILED_MESSAGE,
        _api_key_required_message("openai"),
    ],
)
def test_quills_own_key_sentences_are_key_failures(error: str) -> None:
    assert is_key_failure(error)


@pytest.mark.parametrize(
    "error",
    [
        "The author field was rejected by the model.",
        "HTTP 500 from https://example.invalid: keyboard layout 401 not found",
        "Unexpected key 'choices' missing from the reply.",
        "",
    ],
)
def test_incidental_words_are_not_key_failures(error: str) -> None:
    assert not is_key_failure(error)


@pytest.mark.parametrize(
    ("call", "auth_error", "base_error"),
    [
        (
            lambda: grammar_check._run_grammar_check_on_chunk("text", _CONN, "k"),
            grammar_check.GrammarCheckAuthError,
            grammar_check.GrammarCheckError,
        ),
        (
            lambda: spell_check._run_spell_check_on_chunk("text", _CONN, "k"),
            spell_check.SpellCheckAuthError,
            spell_check.SpellCheckError,
        ),
        (
            lambda: thesaurus.get_synonyms("bright", _CONN, "k"),
            thesaurus.ThesaurusAuthError,
            thesaurus.ThesaurusError,
        ),
        (
            lambda: document_qa.ask_document("Why?", "Because.", _CONN, "k"),
            document_qa.DocumentQAAuthError,
            document_qa.DocumentQAError,
        ),
    ],
)
def test_errors_are_classified_by_sentence_not_by_word(
    monkeypatch: pytest.MonkeyPatch, call, auth_error, base_error
) -> None:
    for module in (grammar_check, spell_check, thesaurus, document_qa):
        monkeypatch.setattr(module, "generate_assistant_response", lambda *a, **k: (None, said[0]))
    said = ["The author's network dropped the request."]
    with pytest.raises(base_error) as caught:
        call()
    assert not isinstance(caught.value, auth_error)

    said[0] = _BAD_KEY
    with pytest.raises(auth_error):
        call()


# -- #3166 ---------------------------------------------------------------------


def test_a_follow_up_keeps_the_selected_instruction(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[tuple[str, str]] = []

    def fake(conn, key, prompt, **kw):  # type: ignore[no-untyped-def]
        sent.append((prompt, kw.get("system_prompt", "")))
        return "An answer.", None

    monkeypatch.setattr(document_qa, "generate_assistant_response", fake)
    monkeypatch.setattr(
        document_qa,
        "split_instruction",
        lambda task, prompt, **_k: ("CHOSEN " + task, prompt),
    )
    session = document_qa.ConversationContext(document_text="The sky is blue.")
    session.ask("What colour is the sky?", _CONN)
    session.ask("And at night?", _CONN)

    assert [system for _p, system in sent] == ["CHOSEN document_qa", "CHOSEN document_qa"]
    assert "What colour is the sky?" in sent[1][0]


@pytest.mark.parametrize("reply", [None, "", "   ", 42, ["a"], {"text": "a"}])
def test_a_follow_up_refuses_a_result_that_is_not_text(
    monkeypatch: pytest.MonkeyPatch, reply: object
) -> None:
    monkeypatch.setattr(document_qa, "generate_assistant_response", lambda *a, **k: (reply, None))
    session = document_qa.ConversationContext(document_text="The sky is blue.")
    with pytest.raises(document_qa.DocumentQAError):
        session.ask("What colour is the sky?", _CONN)
    assert session.turns == []


def test_a_first_question_refuses_a_result_that_is_not_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(document_qa, "generate_assistant_response", lambda *a, **k: (42, None))
    with pytest.raises(document_qa.DocumentQAError):
        document_qa.ask_document("Why?", "Because.", _CONN)


# -- #2940 ---------------------------------------------------------------------


def test_the_sidecar_is_read_only_up_to_its_bound(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    document = tmp_path / "notes.md"
    document.write_text("x", encoding="utf-8")
    sidecar = sidecar_context.document_context_path(document)
    assert sidecar is not None
    bound = sidecar_context._MAX_CONTEXT_CHARS
    sidecar.write_text("a" * (bound * 50), encoding="utf-8")

    asked: list[int] = []
    real_open = Path.open

    def spying_open(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        handle = real_open(self, *args, **kwargs)
        real_read = handle.read

        def read(size: int = -1):  # type: ignore[no-untyped-def]
            asked.append(size)
            return real_read(size)

        handle.read = read
        return handle

    monkeypatch.setattr(Path, "open", spying_open)
    monkeypatch.setattr(
        Path, "read_text", lambda *_a, **_k: pytest.fail("the whole sidecar was read")
    )
    context = sidecar_context.load_sidecar_context(document)

    assert asked and all(0 < size <= bound + 1 for size in asked)
    assert context.truncated is True
    assert len(context.text) == bound


def test_a_sidecar_exactly_at_the_bound_is_not_truncated(tmp_path: Path) -> None:
    document = tmp_path / "notes.md"
    sidecar = sidecar_context.document_context_path(document)
    assert sidecar is not None
    sidecar.write_text("b" * sidecar_context._MAX_CONTEXT_CHARS, encoding="utf-8")
    context = sidecar_context.load_sidecar_context(document)
    assert context.truncated is False
    assert len(context.text) == sidecar_context._MAX_CONTEXT_CHARS
