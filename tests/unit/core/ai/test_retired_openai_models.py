"""OpenAI's GPT-5 family is retired, and a saved choice of one moves on (#2566).

OpenAI's deprecations page (read 2026-12-22) shut gpt-5, gpt-5-mini and
gpt-5-nano down on 2026-12-11 and names a replacement for each; the price page
no longer lists them. A person who chose one before that must not be left with
a setting that fails every request, so every loader that reads a saved model
hands back the replacement -- in QUILL, QUILL Lite and the apps that keep their
own AI choice.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.ai import model_fallback, own_key_models, picture_cost

SUCCESSORS = {
    "gpt-5": "gpt-6.2-sol",
    "gpt-5-mini": "gpt-6.1-terra",
    "gpt-5-nano": "gpt-6-luna",
}


@pytest.mark.parametrize(("retired", "successor"), sorted(SUCCESSORS.items()))
def test_each_retired_model_goes_to_the_replacement_openai_names(retired, successor):
    assert model_fallback.successor("openai", retired) == successor
    assert model_fallback.successor("openai", f"{retired}-2025-08-07") == successor
    assert model_fallback.successor("openrouter", f"openai/{retired}") == f"openai/{successor}"
    # Another OpenAI-compatible host keeps its own models and its own dates.
    assert model_fallback.successor("custom", retired) == ""


def test_every_successor_is_a_model_the_price_list_still_carries():
    for successor in SUCCESSORS.values():
        assert successor in picture_cost.PRICES["openai"]
    for retired in SUCCESSORS:
        assert retired not in picture_cost.PRICES["openai"]


def test_models_still_listed_are_not_retired():
    for kept in ("gpt-5.1", "gpt-5.2", "gpt-5.4-mini", "gpt-5.4-nano", "gpt-5-search-api"):
        assert model_fallback.successor("openai", kept) == ""


def test_the_model_list_leaves_the_retired_three_out():
    offered = own_key_models.usable(["gpt-5", "gpt-5-mini", "gpt-5-nano", "gpt-6-luna"], "openai")
    assert offered == ["gpt-6-luna"]


def test_quill_settings_load_a_retired_choice_as_its_successor():
    from quill.core.settings import Settings

    loaded = Settings.from_dict({
        "ai_own_key_provider": "openai",
        "ai_own_key_model": "gpt-5-mini",
        "ai_codex_model": "gpt-5",
        "ai_chat_default_provider": "openai",
        "ai_chat_default_model": "gpt-5-nano",
    })
    assert loaded.ai_own_key_model == "gpt-6.1-terra"
    assert loaded.ai_codex_model == "gpt-6.2-sol"
    assert loaded.ai_chat_default_model == "gpt-6-luna"


def test_quill_settings_leave_another_providers_model_alone():
    from quill.core.settings import Settings

    loaded = Settings.from_dict({
        "ai_own_key_provider": "custom",
        "ai_own_key_model": "gpt-5",
        "ai_codex_model": "",
    })
    assert loaded.ai_own_key_model == "gpt-5"
    assert loaded.ai_codex_model == ""


def test_quill_lite_loads_a_retired_choice_as_its_successor(tmp_path: Path):
    from quill.core.lite import settings as lite

    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({"ai_own_key_model": "gpt-5-nano", "ai_codex_model": "gpt-5-mini"}),
        encoding="utf-8",
    )
    loaded = lite.load(path)
    assert loaded.ai_own_key_model == "gpt-6-luna"
    assert loaded.ai_codex_model == "gpt-6.1-terra"


def test_cast_loads_a_retired_choice_as_its_successor(tmp_path: Path):
    from quill.core.podcasts.history import PodcastHistory, load_history, save_history

    history = PodcastHistory()
    history.ai_own_key_model = "gpt-5"
    history.ai_codex_model = "gpt-5-nano"
    save_history(tmp_path, history)
    loaded = load_history(tmp_path)
    assert (loaded.ai_own_key_model, loaded.ai_codex_model) == ("gpt-6.2-sol", "gpt-6-luna")


def test_radio_loads_a_retired_choice_as_its_successor(tmp_path: Path):
    from quill.core.radio.history import RadioHistory
    from quill.core.radio.history_store import load_history, save_history

    history = RadioHistory()
    history.ai_own_key_provider = "openai"
    history.ai_own_key_model = "gpt-5-mini"
    save_history(tmp_path, history)
    assert load_history(tmp_path).ai_own_key_model == "gpt-6.1-terra"


def test_a_picture_estimate_for_a_retired_model_prices_what_is_sent():
    line = picture_cost.cost_line("own_key", "openai", "gpt-5-nano", 100)
    assert "with gpt-6-luna" in line
    assert "2026-12-22" in line
    assert "no price known" not in line
