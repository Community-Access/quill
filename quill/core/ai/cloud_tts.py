"""Provider-neutral cloud TTS: catalog, cost estimate, and synthesis dispatch.

The AI Voice feature can read aloud or export through Google Gemini TTS
(:mod:`quill.core.ai.gemini_tts`) or, for export, ElevenLabs
(:mod:`quill.core.ai.elevenlabs_tts`). This module is the thin selection layer
the UI talks to: it lists the providers, their models and voices, estimates the
cost of a synthesis before it runs, and dispatches read-aloud / export to the
right backend. wx-free.

**OpenAI is no longer a provider.** OpenAI shuts down tts-1, tts-1-hd and
gpt-4o-mini-tts on 2027-01-06 and offers no other model on its speech endpoint
(see :mod:`quill.core.ai.tts`). A saved ``"openai"`` choice moves on through
:func:`current_provider`, and the person is told once, where the choice is used.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from quill.core.ai import elevenlabs_tts, gemini_tts
from quill.core.ai.tts import TTSError

PROVIDERS: tuple[str, ...] = ("gemini", "elevenlabs")

#: The AI Voice provider when none, or a retired one, was chosen.
DEFAULT_PROVIDER = "gemini"

#: Read-aloud providers that no longer have a model to ask for, and why, in the
#: words the person hears once when their saved choice moves on.
RETIRED_PROVIDERS: dict[str, str] = {
    "openai": (
        "OpenAI shuts down its read-aloud voices on 6 January 2027 and offers no "
        "replacement QUILL can use"
    ),
}

_PROVIDER_LABELS = {"openai": "OpenAI", "gemini": "Google Gemini", "elevenlabs": "ElevenLabs"}

# Pricing for the live cost estimate. Gemini bills by tokens, approximated from
# characters. Google's pricing page (aistudio.google.com/docs/pricing, read
# 2026-12-15 and checked again 2026-12-22) doubles both 3.8 TTS models from
# 2027-01-01; these are the 2027 prices, so the estimate is never low -- it is
# guidance, not a quote.
_GEMINI_INPUT_PER_MILLION_TOKENS = {
    gemini_tts.DEFAULT_MODEL: 1.00,
    gemini_tts.LITE_MODEL: 1.00,
}
_GEMINI_OUTPUT_PER_MILLION_TOKENS = {
    gemini_tts.DEFAULT_MODEL: 18.0,
    gemini_tts.LITE_MODEL: 12.0,
}
# ~4 chars/token for input; audio output tokens estimated from speaking duration.
_CHARS_PER_TOKEN = 4.0
_AUDIO_TOKENS_PER_CHAR = 0.45


def current_provider(provider: str) -> str:
    """*provider*, or :data:`DEFAULT_PROVIDER` when it is retired or unknown."""
    name = str(provider or "").strip().lower()
    return name if name in PROVIDERS else DEFAULT_PROVIDER


def retired_notice(provider: str) -> str:
    """The one sentence that says a saved *provider* moved on; "" when it did not."""
    reason = RETIRED_PROVIDERS.get(str(provider or "").strip().lower(), "")
    if not reason:
        return ""
    return f"{reason}, so AI Voice now uses {provider_label(DEFAULT_PROVIDER)}."


def current_model(provider: str, model: str) -> str:
    """*model* for *provider*, moved to its replacement when the vendor retired it."""
    if provider == "gemini":
        return gemini_tts.current_model(model)
    if provider == "elevenlabs":
        return elevenlabs_tts.current_model(model)
    return model


def move_retired_choice(settings: object) -> str:
    """Move a saved AI Voice choice off anything retired; return what to say, or "".

    Changes ``ai_tts_provider``, ``ai_tts_model`` and ``ai_tts_voice`` on
    *settings* in place. A retired provider moves to :data:`DEFAULT_PROVIDER`
    and loses its model and voice, which were its own; a retired model of a
    current provider moves to the vendor's replacement, silently, because the
    voice the person hears is the one they chose. The caller saves the settings,
    so the sentence is said once.
    """
    saved = str(getattr(settings, "ai_tts_provider", "") or "").strip().lower()
    provider = current_provider(saved)
    model = str(getattr(settings, "ai_tts_model", "") or "").strip()
    if provider != saved:
        settings.ai_tts_provider = provider  # type: ignore[attr-defined]
        settings.ai_tts_model = ""  # type: ignore[attr-defined]
        settings.ai_tts_voice = ""  # type: ignore[attr-defined]
        return retired_notice(saved)
    if model and current_model(provider, model) != model:
        settings.ai_tts_model = current_model(provider, model)  # type: ignore[attr-defined]
    return ""


def provider_label(provider: str) -> str:
    return _PROVIDER_LABELS.get(provider.strip().lower(), provider)


def models_for(provider: str) -> list[str]:
    if provider == "gemini":
        return [gemini_tts.DEFAULT_MODEL, gemini_tts.LITE_MODEL]
    if provider == "elevenlabs":
        return [model_id for model_id, _label in elevenlabs_tts.MODELS]
    return []


def voices_for(provider: str) -> list[tuple[str, str]]:
    if provider == "gemini":
        return list(gemini_tts.VOICES)
    if provider == "elevenlabs":
        return list(elevenlabs_tts.VOICES)
    return []


def default_voice(provider: str) -> str:
    if provider == "gemini":
        return gemini_tts.DEFAULT_VOICE
    if provider == "elevenlabs":
        return elevenlabs_tts.DEFAULT_VOICE
    return ""


def default_model(provider: str) -> str:
    models = models_for(provider)
    return models[0] if models else ""


def estimate_cost_usd(provider: str, model: str, char_count: int) -> float | None:
    """Estimate the USD cost to synthesize *char_count* characters, or None.

    None means the provider/model has no known price (so the UI omits the line
    rather than implying free).
    """
    chars = max(0, int(char_count))
    if provider == "gemini":
        model = gemini_tts.current_model(model)
        in_rate = _GEMINI_INPUT_PER_MILLION_TOKENS.get(model)
        out_rate = _GEMINI_OUTPUT_PER_MILLION_TOKENS.get(model)
        if in_rate is None or out_rate is None:
            return None
        input_tokens = chars / _CHARS_PER_TOKEN
        output_tokens = chars * _AUDIO_TOKENS_PER_CHAR
        return (input_tokens / 1_000_000.0) * in_rate + (output_tokens / 1_000_000.0) * out_rate
    if provider == "elevenlabs":
        return elevenlabs_tts.estimate_cost_usd(chars, model or elevenlabs_tts.DEFAULT_MODEL)
    return None


def format_cost(cost: float | None) -> str:
    """Human label for a cost estimate (≈ to convey it is approximate)."""
    if cost is None:
        return "Estimated cost: unavailable"
    return f"Estimated cost: ~${cost:.4f}"


def speak_text(
    provider: str,
    text: str,
    api_key: str,
    *,
    model: str,
    voice: str,
    speed: float = 1.0,
    on_chunk_complete: Callable[[int, int], None] | None = None,
    stop_event: threading.Event | None = None,
) -> None:
    """Read *text* aloud through the selected provider (chunked, cancelable)."""
    if provider == "gemini":
        gemini_tts.speak_text(
            text,
            api_key,
            model=model,
            voice=voice,
            on_chunk_complete=on_chunk_complete,
            stop_event=stop_event,
        )
    elif provider == "elevenlabs":
        # 1.0 scope is export only; live per-sentence Read Aloud via ElevenLabs
        # (streaming + continuous consent) is roadmap §4.2 (2.0).
        raise TTSError(
            "ElevenLabs is available for audio export. Live Read Aloud through "
            "ElevenLabs is planned for a future release — use Export Document as Audio."
        )
    else:
        raise TTSError(_unknown(provider))


def export_audio(
    provider: str,
    text: str,
    output_path: str | Path,
    api_key: str,
    *,
    model: str,
    voice: str,
    speed: float = 1.0,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[int, int], None] | None = None,
) -> Path:
    """Export *text* to an audio file, returning the written path.

    ElevenLabs exports MP3; Gemini exports WAV (its native PCM output).
    The caller's chosen extension is honoured where the provider supports it.
    """
    out = Path(output_path)
    if provider == "elevenlabs":
        return elevenlabs_tts.export_audio(
            text,
            out,
            api_key,
            model=model,
            voice=voice,
            speed=speed,
            cancel_event=cancel_event,
            on_progress=on_progress,
        )
    if provider == "gemini":
        wav_out = out if out.suffix.lower() == ".wav" else out.with_suffix(".wav")
        gemini_tts.export_to_wav(
            text,
            wav_out,
            api_key,
            model=model,
            voice=voice,
            cancel_event=cancel_event,
            on_progress=on_progress,
        )
        return wav_out
    raise TTSError(_unknown(provider))


def _unknown(provider: str) -> str:
    return retired_notice(provider) or f"Unknown TTS provider: {provider}"
