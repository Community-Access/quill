"""The cost line before a Describe a Folder run on the person's own key (#2283)."""

from __future__ import annotations

import re
from datetime import date

import pytest

from quill.core.ai import picture_cost
from quill.core.ai.picture_cost import (
    PRICE_SOURCES,
    PRICES,
    PRICES_AS_OF,
    cost_line,
    estimate_dollars,
    price_for,
    with_cost_line,
)


@pytest.mark.parametrize("connection", ["free", "chatgpt", "copilot", "codex", "auto", ""])
def test_nothing_is_said_off_the_persons_own_key(connection: str) -> None:
    assert cost_line(connection, "openai", "gpt-6.1-terra", 50) == ""


def test_nothing_is_said_when_nothing_is_sent() -> None:
    assert cost_line("own_key", "openai", "gpt-6.1-terra", 0) == ""


def test_ollama_on_this_computer_is_no_charge() -> None:
    assert cost_line("own_key", "ollama", "llava", 300) == (
        "Cost: no charge. Ollama runs on this computer."
    )


def test_ollama_cloud_is_your_plan() -> None:
    assert cost_line("own_key", "ollama_cloud", "qwen3-vl", 300) == (
        "Cost: your plan. Ollama Cloud bills by its plan, not by the picture."
    )


def test_a_custom_service_has_no_price_known() -> None:
    assert cost_line("own_key", "custom", "anything", 3) == (
        "Cost: no price known for your own service."
    )


@pytest.mark.parametrize(
    ("provider", "model", "company"),
    [
        ("openai", "gpt-4.1-nano", "OpenAI"),
        ("gemini", "gemini-9-ultra", "Google"),
        ("claude", "claude-imaginary-1", "Anthropic"),
        ("openrouter", "meta/llama-vision", "OpenRouter"),
    ],
)
def test_an_unlisted_model_says_no_price_known_and_never_guesses(
    provider: str, model: str, company: str
) -> None:
    line = cost_line("own_key", provider, model, 10)
    assert line == f"Cost: no price known for {model}. {company}'s own price list has it."
    assert "$" not in line


def test_a_listed_model_gets_a_dated_estimate() -> None:
    line = cost_line("own_key", "openai", "gpt-6.1-terra", 50)
    assert line.startswith("Estimated cost: about $0.")
    assert "for 50 pictures on your OpenAI account with gpt-6.1-terra" in line
    assert f"from QUILL's price list of {PRICES_AS_OF}. It is an estimate, not a bill." in line


def test_a_tiny_run_is_less_than_a_cent() -> None:
    line = cost_line("own_key", "claude", "claude-haiku-5-5", 1)
    assert "less than 1 cent for 1 picture on your Anthropic account" in line


def test_gemini_says_the_free_tier_may_not_charge() -> None:
    line = cost_line("own_key", "gemini", "gemini-3-flash-preview", 100)
    assert line.startswith("Estimated cost: about $")
    assert line.endswith("A key on Google's free tier may not be charged at all.")


def test_an_empty_provider_means_openai_as_it_always_has() -> None:
    assert "OpenAI account" in cost_line("own_key", "", "gpt-6-luna", 5)


def test_the_arithmetic_is_pictures_times_one_pictures_tokens() -> None:
    price = PRICES["claude"]["claude-sonnet-5"]
    per = (
        (picture_cost.IMAGE_TOKENS["claude"] + picture_cost.PROMPT_TOKENS) * price.input_per_million
        + picture_cost.OUTPUT_TOKENS * price.output_per_million
    ) / 1_000_000
    assert estimate_dollars(200, "claude-sonnet-5", "claude") == pytest.approx(200 * per)


@pytest.mark.parametrize(
    ("model", "provider", "expected"),
    [
        ("gpt-6-luna-2026-09-01", "openai", "gpt-6-luna"),
        ("models/gemini-3-flash-preview", "gemini", "gemini-3-flash-preview"),
        ("claude-sonnet-5-20260101", "claude", "claude-sonnet-5"),
        ("anthropic/claude-sonnet-4.6", "openrouter", "claude-sonnet-4-6"),
        ("openai/gpt-6.1-terra", "openrouter", "gpt-6.1-terra"),
        ("google/gemini-3.1-pro-preview", "openrouter", "gemini-3.1-pro-preview"),
    ],
)
def test_snapshots_aliases_and_openrouter_ids_price_as_the_model(
    model: str, provider: str, expected: str
) -> None:
    found = price_for(model, provider)
    assert found is not None
    company, price = found
    assert PRICES[company][expected] == price


def test_a_model_from_another_company_is_not_priced_there() -> None:
    assert price_for("claude-sonnet-5", "openai") is None


def test_a_failure_in_the_arithmetic_is_no_price_never_a_crash(monkeypatch) -> None:
    def boom(*_a, **_k):
        raise RuntimeError("broken table")

    monkeypatch.setattr(picture_cost, "estimate_dollars", boom)
    assert cost_line("own_key", "openai", "gpt-6-luna", 3).startswith("Cost: no price known")


def test_every_row_has_a_source_and_a_plausible_price() -> None:
    assert date.fromisoformat(PRICES_AS_OF)
    for company, table in PRICES.items():
        assert company in PRICE_SOURCES
        assert table
        for model, price in table.items():
            assert model == model.lower().strip()
            assert 0 < price.input_per_million <= price.output_per_million <= 200, model


def test_the_line_goes_just_before_the_question() -> None:
    question = "3 pictures will go to OpenAI, one at a time. Send them?"
    line = "Cost: no charge. Ollama runs on this computer."
    assert with_cost_line(question, line) == (
        "3 pictures will go to OpenAI, one at a time. "
        "Cost: no charge. Ollama runs on this computer. Send them?"
    )
    assert with_cost_line(question, "") == question


def test_no_invisible_characters_in_any_line() -> None:
    for line in (
        cost_line("own_key", "gemini", "gemini-3.1-pro-preview", 12),
        cost_line("own_key", "ollama", "x", 1),
    ):
        assert re.fullmatch(r"[ -~]+", line), line
