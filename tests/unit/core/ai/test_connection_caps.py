"""The capability registry (codex.md 10A.7) and the one-key switch sentences (10A.8)."""

from __future__ import annotations

import pytest

from quill.core.ai import connection_caps as caps


@pytest.fixture(autouse=True)
def _no_overrides():
    caps.clear_model_capabilities()
    yield
    caps.clear_model_capabilities()


def test_every_connection_claims_every_capability_with_a_source() -> None:
    for provider in ("openai", "gemini"):
        for record in caps.all_records(own_key_provider=provider, web_search_enabled=True):
            assert set(record.claims) == set(caps.CAPABILITIES), record.connection
            for capability, claim in record.claims.items():
                assert claim.source.strip(), (record.connection, capability)


def test_the_table_of_10a7() -> None:
    free = caps.record_for("free")
    assert caps.can(free, "text") and not caps.can(free, "pictures")
    assert not caps.can(free, "web_search")
    assert caps.can(caps.record_for("free", web_search_enabled=True), "web_search")
    plan = caps.record_for("chatgpt")
    assert caps.can(plan, "pictures") and caps.can(plan, "streaming")
    assert caps.can(plan, "agent_tools") and not caps.can(plan, "image_generation")
    assert caps.can(caps.record_for("own_key", own_key_provider="gemini"), "pictures")
    assert caps.can(caps.record_for("own_key", own_key_provider="openai"), "pictures")
    assert caps.can(caps.record_for("own_key", own_key_provider="claude"), "pictures")
    assert caps.can(caps.record_for("own_key"), "image_generation")


@pytest.mark.parametrize(
    "provider",
    ["openai", "gemini", "claude", "openrouter", "ollama_cloud", "custom", "ollama"],
)
def test_supported_own_key_providers_can_run_agent_tasks(provider: str) -> None:
    record = caps.record_for("own_key", own_key_provider=provider)

    assert caps.can(record, "agent_tools")
    assert record.claim("agent_tools").source


def test_auto_chooses_the_first_ready_route_with_every_required_capability() -> None:
    records = [
        caps.record_for("free"),
        caps.record_for("chatgpt"),
        caps.record_for("copilot", available=True),
        caps.record_for("codex", available=True),
        caps.record_for("own_key", own_key_provider="gemini"),
    ]
    assert caps.auto_connection(("text",), records, set_up=["chatgpt", "copilot"]) == "chatgpt"
    assert (
        caps.auto_connection(("agent_tools",), records, set_up=["copilot", "codex", "own_key"])
        == "copilot"
    )
    assert (
        caps.auto_connection(
            ("agent_tools",), records, set_up=["copilot", "codex", "own_key"], exclude=["copilot"]
        )
        == "codex"
    )
    assert caps.auto_connection(("pictures", "web_search"), records, set_up=["free"]) == ""
    with pytest.raises(ValueError):
        caps.auto_connection(("telepathy",), records, set_up=["free"])


def test_copilot_and_codex_are_not_available_yet_and_so_can_do_nothing() -> None:
    for name in ("copilot", "codex"):
        record = caps.record_for(name)
        assert not record.available
        assert record.claim("agent_tools").supported  # what it will do
        assert not caps.can(record, "text")  # what it can do in this build


def test_require_raises_a_coded_sentence_naming_the_missing_capability() -> None:
    caps.require(caps.record_for("chatgpt"), "text", "pictures")
    with pytest.raises(caps.CapabilityMissing) as raised:
        caps.require(caps.record_for("free"), "text", "pictures")
    assert raised.value.code == "QUILL-AI-CAPS-MISSING"
    assert raised.value.capability == "pictures"
    assert str(raised.value.args[0]) == "Pictures need a connection that can see. Nothing was sent."
    with pytest.raises(ValueError):
        caps.require(caps.record_for("free"), "telepathy")


def test_a_model_override_needs_a_source_and_wins_for_that_model_only() -> None:
    with pytest.raises(ValueError):
        caps.set_model_capabilities("chatgpt", "gpt-text", {"pictures": False}, source=" ")
    caps.set_model_capabilities(
        "chatgpt", "gpt-text", {"pictures": False}, source="the plan's /models metadata"
    )
    assert not caps.can(caps.record_for("chatgpt", model="gpt-text"), "pictures")
    assert caps.record_for("chatgpt", model="gpt-text").claim("pictures").source
    assert caps.can(caps.record_for("chatgpt", model="gpt-6"), "pictures")


def test_the_switch_offer_names_a_set_up_connection_that_can() -> None:
    offer = caps.switch_offer("pictures", set_up=["free", "chatgpt"], in_use="free")
    assert offer.sentence == (
        "Pictures need a connection that can see. My ChatGPT plan can. Switch to it and ask?"
    )
    assert offer.target == "chatgpt"


def test_the_offer_lists_who_could_when_nothing_set_up_can() -> None:
    offer = caps.switch_offer("pictures", set_up=["free"], in_use="free")
    assert offer.sentence == (
        "Pictures need My ChatGPT plan, My GitHub Copilot, Codex or an OpenAI, Gemini or "
        "Claude key. Choose one now?"
    )
    assert offer.target == "" and offer.open_row == "chatgpt"
    tasks = caps.switch_offer("agent_tools", set_up=["free"], in_use="free")
    assert tasks.sentence == (
        "Agent tasks need My ChatGPT plan, My GitHub Copilot, Codex or My own key. Choose one now?"
    )


def test_openai_gemini_and_claude_keys_see_and_are_offered_by_name() -> None:
    for provider, name in (("openai", "OpenAI"), ("gemini", "Gemini"), ("claude", "Claude")):
        offer = caps.switch_offer(
            "pictures", set_up=["own_key"], in_use="free", own_key_provider=provider
        )
        assert offer.target == "own_key"
        assert offer.sentence == (
            f"Pictures need a connection that can see. Your {name} key can. Switch to it and ask?"
        )
    openrouter = caps.switch_offer(
        "pictures", set_up=["own_key"], in_use="free", own_key_provider="openrouter"
    )
    assert openrouter.target == ""


def test_every_own_key_picture_claim_cites_where_it_was_read() -> None:
    """The OpenAI and Claude claims (2026-11-01) cite the provider's vision page."""
    records = caps.own_key_records()
    assert "images-vision" in records["openai"].claim("pictures").source
    assert "build-with-claude/vision" in records["claude"].claim("pictures").source
    for provider in ("openai", "gemini", "claude"):
        assert records[provider].claim("pictures").supported
    assert records["openai"].claim("pictures").note == "per model"
    for provider in ("openrouter", "ollama_cloud", "custom"):
        assert not records[provider].claim("pictures").supported


def test_menu_labels_say_what_a_command_needs() -> None:
    assert caps.needs_label("pictures") == "(needs a connection that sees)"
    assert caps.needs_label("agent_tools") == "(needs an AI that runs tasks)"
