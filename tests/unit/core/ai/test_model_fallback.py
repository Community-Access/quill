"""A retired model is swapped for the account's closest one, once, for every app (#4156).

Issue #4156: Google stopped offering ``gemini-2.5-flash`` to new keys, QUILL
named it by default, and a good key answered every request with a 404. And an
OpenRouter account restricted to its own provider keys answered a 404 that no
choice of model can fix, which QUILL repeated cut off mid-sentence.
"""

from __future__ import annotations

from io import BytesIO
from urllib.error import HTTPError

import pytest

from quill.core import assistant_ai
from quill.core.ai import model_fallback
from quill.core.ai.model_fallback import (
    account_problem,
    explain,
    model_gone,
    remembered,
    replacement_after,
)

GEMINI_GONE = (
    "This models/gemini-2.5-flash is no longer available to new users. Please update "
    "your code to use models/gemini-3.5-flash."
)
OPENROUTER_BYOK = (
    "This workspace is restricted to BYOK capacity, please add provider keys at "
    "https://openrouter.ai/settings/integrations"
)
GEMINI_LIST = [
    "models/gemini-3.5-pro",
    "models/gemini-3.5-flash-lite",
    "models/gemini-3.5-flash",
    "models/gemini-3.0-flash",
    "models/text-embedding-004",
]


@pytest.fixture
def listed(monkeypatch):
    """Answer the model-list request with *models*, counting the calls."""
    calls: list[str] = []
    state = {"models": list(GEMINI_LIST), "error": ""}

    def fake_list(connection, key, **_kw):
        calls.append(connection.provider)
        return list(state["models"]), (state["error"] or None)

    monkeypatch.setattr(assistant_ai, "list_assistant_models", fake_list)
    return state, calls


# -- what counts as a retired model ---------------------------------------------------


@pytest.mark.parametrize(
    ("provider", "status", "message", "gone"),
    [
        ("gemini", 404, GEMINI_GONE, True),
        ("gemini", 404, "", True),  # Gemini names the model in the address
        ("openai", 404, "The model `gpt-4-old` does not exist or you do not have access", True),
        ("openrouter", 404, "No endpoints found for meta-llama/old:free.", True),
        ("openrouter", 404, OPENROUTER_BYOK, False),  # the account, not the model
        ("openrouter", 404, "", False),
        ("gemini", 401, GEMINI_GONE, False),
        ("gemini", 429, "quota", False),
        ("openai", 400, "Incorrect API key provided", False),
        ("ollama", 404, "model 'llama3' not found, try pulling it first", False),
    ],
)
def test_only_a_model_failure_counts_as_a_retired_model(provider, status, message, gone) -> None:
    assert model_gone(provider, status, message) is gone


# -- OpenRouter's BYOK-only workspace ------------------------------------------------------


def test_openrouter_byok_refusal_becomes_one_sentence_saying_what_to_change() -> None:
    sentence = account_problem("openrouter", f"HTTP 404 from https://x: {OPENROUTER_BYOK}")
    assert "openrouter.ai/settings/integrations" in sentence
    assert "turn that restriction off" in sentence
    assert explain("openrouter", OPENROUTER_BYOK) == sentence
    # Already explained: recognised again (the setup probe sees this form).
    assert account_problem("openrouter", sentence) == sentence
    assert account_problem("gemini", OPENROUTER_BYOK) == ""
    assert explain("openai", "HTTP 500") == "HTTP 500"


# -- choosing and remembering the successor ---------------------------------------------


def test_a_retired_flash_is_replaced_by_the_newest_flash_and_remembered(listed) -> None:
    _state, calls = listed

    swap = replacement_after("gemini", "https://g", "k", "gemini-2.4-flash", 404, GEMINI_GONE)

    assert swap == "gemini-3.5-flash"  # not Flash-Lite, not Pro, not the older Flash
    assert calls == ["gemini"]
    assert remembered("gemini", "gemini-2.4-flash") == "gemini-3.5-flash"
    assert remembered("gemini", "gemini-2.4-pro") == "gemini-2.4-pro"  # untouched
    assert remembered("openai", "gemini-2.4-flash") == "gemini-2.4-flash"  # per provider


def test_a_replacement_that_fails_too_is_not_replaced_again(listed) -> None:
    _state, calls = listed
    replacement_after("gemini", "https://g", "k", "gemini-2.4-flash", 404, GEMINI_GONE)

    again = replacement_after("gemini", "https://g", "k", "gemini-3.5-flash", 404, "")

    assert again == ""
    assert calls == ["gemini"]  # no second list: the person hears the real error


def test_no_replacement_when_the_list_fails_or_offers_nothing_else(listed) -> None:
    state, _calls = listed
    state["error"] = "HTTP 500"
    assert replacement_after("gemini", "h", "k", "gemini-2.4-flash", 404, "") == ""
    state["error"], state["models"] = "", ["models/gemini-2.4-flash"]
    assert replacement_after("gemini", "h", "k", "gemini-2.4-flash", 404, "") == ""
    assert remembered("gemini", "gemini-2.4-flash") == "gemini-2.4-flash"


def test_an_account_refusal_never_lists_models(listed) -> None:
    _state, calls = listed
    assert replacement_after("openrouter", "h", "k", "openrouter/auto", 404, OPENROUTER_BYOK) == ""
    assert calls == []


def test_the_swap_is_one_file_every_app_reads(listed) -> None:
    replacement_after("gemini", "h", "k", "gemini-2.4-flash", 404, GEMINI_GONE)
    from quill.core.paths import app_data_dir
    from quill.core.storage import read_json

    saved = read_json(app_data_dir() / model_fallback.REPLACEMENTS_FILE, {})
    assert saved == {
        "schema_version": 1,
        "replacements": {"gemini": {"gemini-2.4-flash": "gemini-3.5-flash"}},
    }


def test_a_damaged_file_means_nothing_was_replaced() -> None:
    from quill.core.paths import app_data_dir

    path = app_data_dir() / model_fallback.REPLACEMENTS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    assert remembered("gemini", "gemini-2.4-flash") == "gemini-2.4-flash"


# -- the request path every keyed provider shares ----------------------------------------


def _fetch_error(status: int, message: str):
    return assistant_ai._FetchError("http_error", message, status, None)


def _settings(provider: str, model: str):
    return assistant_ai.AssistantConnectionSettings(
        provider=provider, host="https://example.test", model=model
    )


def test_a_request_to_a_retired_model_is_answered_by_its_successor(monkeypatch, listed) -> None:
    asked: list[str] = []

    def fake_post(endpoint, headers, body, provider, **_kw):
        asked.append(endpoint)
        if "gemini-2.4-flash" in endpoint:
            return None, _fetch_error(404, f"HTTP 404 from {endpoint}: {GEMINI_GONE}")
        return "An answer.", None

    monkeypatch.setattr(assistant_ai, "_post_chat", fake_post)

    text, error = assistant_ai.generate_assistant_response(
        _settings("gemini", "gemini-2.4-flash"), "k", "hello", max_attempts=1
    )
    assert (text, error) == ("An answer.", None)
    assert [("2.4" in url, "3.5-flash" in url) for url in asked] == [(True, False), (False, True)]

    # The next request goes straight to the successor: no 404 first.
    asked.clear()
    assistant_ai.generate_assistant_response(
        _settings("gemini", "gemini-2.4-flash"), "k", "again", max_attempts=1
    )
    assert len(asked) == 1 and "gemini-3.5-flash" in asked[0]


def test_openrouter_byok_refusal_is_explained_not_retried(monkeypatch, listed) -> None:
    _state, calls = listed
    monkeypatch.setattr(
        assistant_ai,
        "_post_chat",
        lambda *_a, **_k: (None, _fetch_error(404, f"HTTP 404 from x: {OPENROUTER_BYOK}")),
    )
    text, error = assistant_ai.generate_assistant_response(
        _settings("openrouter", "openrouter/auto"), "k", "hello", max_attempts=1
    )
    assert text is None
    assert error == account_problem("openrouter", OPENROUTER_BYOK)
    assert calls == []


# -- the Gemini own-key stream (Use My Own AI Key, every app) ----------------------------


def test_the_gemini_own_key_stream_moves_to_the_successor(monkeypatch, listed) -> None:
    from quill.core.ai import own_key_gemini

    asked: list[str] = []

    def fake_open(endpoint, headers, body, **_kw):
        asked.append(endpoint)
        if "gemini-2.4-flash" in endpoint:
            raise HTTPError(endpoint, 404, "Not Found", {}, BytesIO(b"{}"))  # type: ignore[arg-type]
        return "Streamed answer."

    monkeypatch.setattr(own_key_gemini, "_open_stream", fake_open)

    said = own_key_gemini.stream_answer(
        "k", "gemini-2.4-flash", "system", "user", host="https://generativelanguage.example"
    )

    assert said == "Streamed answer."
    assert len(asked) == 2 and "gemini-3.5-flash" in asked[1]
    assert remembered("gemini", "gemini-2.4-flash") == "gemini-3.5-flash"


# -- the setup wizard's key check ----------------------------------------------------------


def test_setup_probe_rejects_a_byok_only_openrouter_account(monkeypatch, listed) -> None:
    from quill.core.ai import provider_backend
    from quill.ui.ai_setup_probe import _probe_provider

    def refuse(self, prompt):
        raise RuntimeError(explain("openrouter", OPENROUTER_BYOK))

    monkeypatch.setattr(provider_backend.ProviderChatBackend, "respond", refuse)
    state, _calls = listed
    state["models"] = ["openrouter/auto"]  # the list works: it alone would say "ready"

    ok, detail = _probe_provider("openrouter", "k")

    assert ok is False
    assert "openrouter.ai/settings/integrations" in detail


def test_the_gemini_default_is_one_google_still_offers() -> None:
    from quill.core.ai.providers import default_model_for_provider

    assert default_model_for_provider("gemini") == "gemini-3.8-flash"


def test_setup_rejected_openrouter_key_cannot_pass_via_model_listing(monkeypatch, listed):
    from quill.ui.ai_setup_probe import _probe_provider

    state, calls = listed
    state["models"] = ["openrouter/auto"]

    def unauthorized(request, **kwargs):
        raise HTTPError(request.full_url, 401, "Unauthorized", {}, BytesIO(b"{}"))

    monkeypatch.setattr(assistant_ai, "urlopen", unauthorized)
    ok, detail = _probe_provider("openrouter", "synthetic")
    assert not ok
    assert detail == "Authentication failed. Check your API key."
    assert calls == []


@pytest.mark.parametrize("remembered_swap", [False, True])
def test_setup_cannot_add_gemini_with_only_rejected_models(monkeypatch, listed, remembered_swap):
    from quill.core.ai.providers import default_model_for_provider
    from quill.ui.ai_setup_probe import _probe_provider

    state, calls = listed
    default = default_model_for_provider("gemini")
    state["models"] = [f"models/{default}", "models/text-embedding-004"]
    if remembered_swap:
        state["models"].append("models/gemini-3.0-flash")
    asked = []

    def gone(endpoint, *args, **kwargs):
        asked.append(endpoint)
        return None, _fetch_error(404, "HTTP 404 from model: no longer available")

    monkeypatch.setattr(assistant_ai, "_post_chat", gone)
    ok, detail = _probe_provider("gemini", "synthetic")
    assert not ok
    assert "unavailable" in detail
    assert len(asked) == (2 if remembered_swap else 1)


@pytest.mark.parametrize("provider", ["gemini", "openrouter", "openai"])
def test_setup_still_accepts_list_only_access_when_chat_is_unsupported(
    monkeypatch, listed, provider
):
    from quill.core.ai import provider_backend
    from quill.ui.ai_setup_probe import _probe_provider

    state, calls = listed
    state["models"] = ["an-alternative-model"]

    def unsupported(self, prompt):
        raise RuntimeError("Chat probe unavailable")

    monkeypatch.setattr(provider_backend.ProviderChatBackend, "respond", unsupported)
    assert _probe_provider(provider, "synthetic") == (True, "")
    assert calls == [provider]


def test_setup_retains_gemini_list_fallback_with_a_different_usable_model(monkeypatch, listed):
    from quill.core.ai import provider_backend
    from quill.ui.ai_setup_probe import _probe_provider

    def gone(self, prompt):
        raise RuntimeError("HTTP 404 from model: no longer available")

    monkeypatch.setattr(provider_backend.ProviderChatBackend, "respond", gone)
    assert _probe_provider("gemini", "synthetic") == (True, "")


def test_setup_still_verifies_an_empty_chat_response_by_listing(monkeypatch, listed):
    from quill.core.ai import provider_backend
    from quill.ui.ai_setup_probe import _probe_provider

    monkeypatch.setattr(provider_backend.ProviderChatBackend, "respond", lambda self, prompt: "")
    assert _probe_provider("gemini", "synthetic") == (True, "")


# -- models the provider shut down but still answers for (2026-12-15) ---------------------

RETIRED_GEMINI = ("gemini-2.5-pro", "gemini-2.5-flash")


@pytest.mark.parametrize("old", RETIRED_GEMINI)
def test_a_saved_retired_gemini_model_is_asked_for_as_the_default(old: str) -> None:
    """Google shut these down on 2026-12-01 and reroutes them: no 404 ever comes."""
    from quill.core.ai.providers import default_model_for_provider

    assert remembered("gemini", old) == default_model_for_provider("gemini")
    assert remembered("gemini", f"models/{old}") == default_model_for_provider("gemini")
    assert remembered("openrouter", old) == old  # per provider
    assert remembered("gemini", "gemini-2.5-flash-lite") == "gemini-2.5-flash-lite"  # not retired


@pytest.mark.parametrize("old", RETIRED_GEMINI)
def test_no_list_a_person_chooses_from_offers_a_retired_gemini_model(old: str) -> None:
    from quill.core.ai.free_models import PREFERRED_FREE_MODELS
    from quill.core.ai.own_key_models import ordered, usable
    from quill.core.ai.providers import (
        default_model_for_provider,
        recommended_model_guidance,
        recommended_models_for_provider,
    )

    listing = [f"models/{old}", "models/gemini-3.8-flash", "models/gemini-2.5-flash-lite"]
    assert old not in usable(listing, "gemini") and old not in ordered(listing, "gemini")
    assert "gemini-2.5-flash-lite" in usable(listing, "gemini")
    assert old not in recommended_models_for_provider("gemini")
    assert old not in [row.model for row in recommended_model_guidance("gemini")]
    assert old != default_model_for_provider("gemini")
    assert all(old not in models for models in PREFERRED_FREE_MODELS.values())
    # The AI Hub's raw list (assistant_ai) drops it too.
    item = {"name": f"models/{old}", "displayName": "Gemini"}
    assert assistant_ai._extract_names_from_model_item(item) == []
