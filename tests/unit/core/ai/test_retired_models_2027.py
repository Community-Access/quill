"""Read-aloud, chat and picture models their makers shut down by early 2027.

Phase 0 of the transcription plan, second part (2026-12-15). Each date and
replacement is from the vendor's own page, read that day:

* Google (aistudio.google.com/docs/deprecations): gemini-2.5-flash-preview-tts
  and gemini-2.5-pro-preview-tts shut down 2026-12-18, replaced by the stable
  gemini-3.8-flash-tts and gemini-3.8-flash-lite-tts; gemini-2.5-flash-image
  shuts down 2027-03-15, replaced by the stable gemini-3.1-flash-lite-image.
* OpenAI (developers.openai.com/api/docs/deprecations): gpt-4o, gpt-4o-mini,
  gpt-4.1 and gpt-4.1-mini shut down 2027-01-14, replaced by gpt-6-luna;
  tts-1, tts-1-hd and gpt-4o-mini-tts shut down 2027-01-06 with only a
  Realtime replacement, which the speech endpoint does not take -- so OpenAI
  is no longer a read-aloud choice at all.

A saved choice of any of them moves to the replacement where it is used, and
none of them is in a list a person chooses from.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core import assistant_ai
from quill.core.ai import cloud_tts, gemini_tts, image_generation, model_fallback
from quill.core.ai.model_fallback import remembered, successor

RETIRED_GEMINI_TTS = (
    "gemini-2.5-flash-preview-tts",
    "gemini-2.5-pro-preview-tts",
    "gemini-3.1-flash-tts-preview",
)
RETIRED_OPENAI_TTS = ("tts-1", "tts-1-hd", "gpt-4o-mini-tts")
RETIRED_OPENAI_CHAT = ("gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-mini")


# -- Gemini read-aloud ------------------------------------------------------------------


@pytest.mark.parametrize("old", RETIRED_GEMINI_TTS)
def test_a_saved_retired_gemini_voice_model_becomes_3_8_flash(old: str) -> None:
    assert gemini_tts.current_model(old) == "gemini-3.8-flash-tts"
    assert gemini_tts.current_model(f"models/{old}") == "gemini-3.8-flash-tts"
    assert cloud_tts.current_model("gemini", old) == "gemini-3.8-flash-tts"


def test_the_current_gemini_voice_models_are_kept() -> None:
    assert gemini_tts.DEFAULT_MODEL == "gemini-3.8-flash-tts"
    assert gemini_tts.current_model("gemini-3.8-flash-lite-tts") == "gemini-3.8-flash-lite-tts"
    assert gemini_tts.current_model("") == ""


def test_a_saved_retired_gemini_model_moves_silently_and_keeps_its_voice() -> None:
    settings = SimpleNamespace(
        ai_tts_provider="gemini", ai_tts_model="gemini-2.5-pro-preview-tts", ai_tts_voice="Puck"
    )
    assert cloud_tts.move_retired_choice(settings) == ""
    assert settings.ai_tts_model == "gemini-3.8-flash-tts"
    assert (settings.ai_tts_provider, settings.ai_tts_voice) == ("gemini", "Puck")


# -- OpenAI read-aloud ------------------------------------------------------------------


def test_a_saved_openai_voice_moves_to_gemini_and_says_why_once() -> None:
    settings = SimpleNamespace(
        ai_tts_provider="openai", ai_tts_model="tts-1-hd", ai_tts_voice="nova"
    )
    notice = cloud_tts.move_retired_choice(settings)
    assert "6 January 2027" in notice and "Google Gemini" in notice
    # The OpenAI model and voice were OpenAI's own, so they go with it.
    assert (settings.ai_tts_provider, settings.ai_tts_model, settings.ai_tts_voice) == (
        "gemini",
        "",
        "",
    )
    # Saved, it is said once: a second look finds nothing to move.
    assert cloud_tts.move_retired_choice(settings) == ""


def test_the_ai_voice_setting_defaults_to_gemini_and_still_loads_a_saved_openai() -> None:
    from quill.core.settings import Settings

    assert Settings().ai_tts_provider == "gemini"
    assert Settings.from_dict({"ai_tts_provider": "openai"}).ai_tts_provider == "openai"
    assert Settings.from_dict({"ai_tts_provider": "nonsense"}).ai_tts_provider == "gemini"


def test_a_voice_reply_set_to_openai_is_read_in_quills_own_voice_and_says_why() -> None:
    from quill.core.ai.voice_reply import plan_voice_reply

    settings = SimpleNamespace(
        ai_voice_reply_mode="ai_voice", ai_tts_provider="openai", ai_voice_reply_announce_limit=140
    )
    plan = plan_voice_reply("The answer is four.", settings)  # type: ignore[arg-type]
    assert plan.mode == "local_tts"
    assert "6 January 2027" in plan.fallback_reason


def test_a_translation_target_naming_openai_is_refused_with_the_reason() -> None:
    from quill.core.speech.document_speech import (
        CLOUD_ENGINES,
        RETIRED_CLOUD_ENGINES,
        DocumentSpeechError,
        SynthesisSpec,
        make_synthesizer,
    )

    assert "openai" in RETIRED_CLOUD_ENGINES and "openai" not in CLOUD_ENGINES
    with pytest.raises(DocumentSpeechError, match="6 January 2027"):
        make_synthesizer(SynthesisSpec(engine="openai", voice="nova"))


def test_companion_voice_services_no_longer_speak() -> None:
    from quill.ui.voice_services import VoiceServices

    services = VoiceServices()
    assert services.output_available() is False
    assert not hasattr(services, "play") and not hasattr(services, "save")


# -- Chooser lists ----------------------------------------------------------------------


def _settings_choices(key: str) -> list[str]:
    from quill.core.settings_specs import SETTING_SPECS

    spec = next(spec for spec in SETTING_SPECS if spec.key == key)
    return [value for value, _label in spec.choices]


def test_no_read_aloud_list_offers_a_retired_model_or_openai() -> None:
    from quill.core.speech.voice_languages import cloud_voices_for_language

    models = _settings_choices("ai_tts_model")
    for old in RETIRED_GEMINI_TTS + RETIRED_OPENAI_TTS:
        assert old not in models
    assert "gemini-3.8-flash-tts" in models and "gemini-3.8-flash-lite-tts" in models
    assert "openai" not in _settings_choices("ai_tts_provider")
    openai_voices = {"alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx"}
    assert not openai_voices & set(_settings_choices("ai_tts_voice"))
    assert all(v.engine != "openai" for v in cloud_voices_for_language("fr"))
    assert "openai" not in cloud_tts.PROVIDERS


# -- OpenAI chat ------------------------------------------------------------------------


@pytest.mark.parametrize("old", RETIRED_OPENAI_CHAT)
def test_a_saved_retiring_openai_chat_model_asks_for_gpt_6_luna(old: str) -> None:
    assert remembered("openai", old) == "gpt-6-luna"
    assert remembered("openrouter", f"openai/{old}") == "openai/gpt-6-luna"
    # Another OpenAI-compatible service keeps its own models and dates.
    assert remembered("custom", old) == old


def test_a_dated_snapshot_moves_with_the_model_it_pins() -> None:
    assert successor("openai", "gpt-4o-2024-08-06") == "gpt-6-luna"
    assert successor("openai", "gpt-4.1-mini-2025-04-14") == "gpt-6-luna"
    assert successor("openai", "gpt-6-luna") == ""
    assert successor("openai", "gpt-4o-mini-transcribe") == ""  # transcription has its own rule


@pytest.mark.parametrize("old", RETIRED_OPENAI_CHAT)
def test_no_chat_list_offers_a_retiring_openai_model(old: str) -> None:
    from quill.core.ai.own_key_models import ordered, usable
    from quill.core.ai.picture_cost import PRICES
    from quill.core.ai.providers import (
        default_model_for_provider,
        recommended_model_guidance,
        recommended_models_for_provider,
    )

    listing = [old, "gpt-6-luna", "gpt-6.1-terra"]
    assert old not in usable(listing, "openai") and old not in ordered(listing, "openai")
    for provider in ("openai", "custom", "openrouter", ""):
        recommended = recommended_models_for_provider(provider)
        assert old not in recommended and f"openai/{old}" not in recommended
        guidance = [row.model for row in recommended_model_guidance(provider)]
        assert old not in guidance and f"openai/{old}" not in guidance
    assert old not in PRICES["openai"]
    assert assistant_ai._extract_names_from_model_item({"id": old}) == []
    assert default_model_for_provider("openai") == "gpt-6-luna"
    assert default_model_for_provider("custom") == "gpt-6-luna"


def test_gpt_6_luna_is_a_low_cost_model() -> None:
    from quill.core.ai.free_models import TIER_LOW, cost_tier_for

    assert cost_tier_for("gpt-6-luna") == TIER_LOW


def test_openai_requests_name_their_length_limit_the_way_gpt_6_requires() -> None:
    from quill.core.ai.vision import build_image_description_body

    body = build_image_description_body("openai", "gpt-6-luna", "Describe", "AAAA", "image/png")
    assert "max_completion_tokens" in body and "max_tokens" not in body
    other = build_image_description_body("openrouter", "x", "Describe", "AAAA", "image/png")
    assert "max_tokens" in other
    chat = assistant_ai.build_chat_body("openai", "gpt-6-luna", "Hi", max_tokens=100)
    assert chat["max_completion_tokens"] == 25_000 and "temperature" not in chat


def test_ai_chat_send_prompt_uses_max_completion_tokens_for_openai(monkeypatch) -> None:
    from quill.core import ai_chat

    sent: dict = {}

    def fake_post(url, payload, headers, timeout):
        sent.update(payload)
        return {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(ai_chat, "_post_json", fake_post)
    assert ai_chat.send_prompt("openai", "gpt-6-luna", "hi", api_key="k") == "ok"
    assert sent["max_completion_tokens"] == 25_000 and "max_tokens" not in sent


# -- Gemini pictures --------------------------------------------------------------------


def test_gemini_pictures_default_to_3_1_flash_lite_image() -> None:
    assert image_generation.DEFAULT_MODELS["gemini"] == "gemini-3.1-flash-lite-image"
    request = image_generation.ImageRequest(provider="gemini", api_key="k", prompt="a fox")
    assert request.effective_model == "gemini-3.1-flash-lite-image"


def test_a_saved_gemini_2_5_picture_model_asks_for_its_replacement() -> None:
    request = image_generation.ImageRequest(
        provider="gemini", api_key="k", prompt="a fox", model="gemini-2.5-flash-image"
    )
    endpoint, _headers, _body = image_generation.build_request(request)
    assert "/models/gemini-3.1-flash-lite-image:generateContent" in endpoint


# -- OpenAI pictures (gpt-image-2 shuts down 2027-02-10) -----------------------------


def test_openai_pictures_default_to_gpt_image_2_6_flare() -> None:
    assert image_generation.DEFAULT_MODELS["openai"] == "gpt-image-2.6-flare"
    request = image_generation.ImageRequest(provider="openai", api_key="k", prompt="a fox")
    assert request.effective_model == "gpt-image-2.6-flare"


@pytest.mark.parametrize(
    "saved",
    ["gpt-image-2", "gpt-image-2-2026-04-21", "gpt-image-1.5", "gpt-image-1", "dall-e-3"],
)
def test_a_saved_retired_openai_picture_model_asks_for_flare(saved: str) -> None:
    import json

    request = image_generation.ImageRequest(provider="openai", api_key="k", prompt="a", model=saved)
    _endpoint, _headers, body = image_generation.build_request(request)
    assert json.loads(body)["model"] == "gpt-image-2.6-flare"


def test_an_edit_on_a_retired_picture_model_asks_for_flare() -> None:
    sent: list[bytes] = []

    class _Reply:
        def __enter__(self) -> _Reply:
            return self

        def __exit__(self, *_a: object) -> bool:
            return False

        def read(self) -> bytes:
            return b'{"data": [{"b64_json": "iVBORw0KGgo="}]}'

    def opener(request: object, **_k: object) -> _Reply:
        sent.append(request.data)  # type: ignore[attr-defined]
        return _Reply()

    image_generation.edit_image(
        "openai", "k", b"\x89PNG", "darker", model="gpt-image-2", opener=opener
    )
    assert b'name="model"\r\n\r\ngpt-image-2.6-flare' in sent[0]
    assert b"gpt-image-2\r\n" not in sent[0]


def test_retired_tables_cover_every_provider_named() -> None:
    assert set(model_fallback.RETIRED) == {"gemini", "openai", "openrouter"}
