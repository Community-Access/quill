"""Shared QUILL and Lite agent preferences, without changing editor voice settings."""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from typing import TYPE_CHECKING, Any, TypedDict

from quill.core.action_feedback import ActionFeedback, coerce
from quill.core.ai import agent_narration, prompt_send
from quill.core.ai.agent_looks import (
    PRESETS,
    LookId,
    LookSettings,
    PreferenceField,
    PresetProposal,
    SignalPackId,
    apply_preset,
)
from quill.core.ai.agent_voice_turns import normalize_silence_tenths

if TYPE_CHECKING:
    from quill.core.transcription_settings import EditorDictationSettings

LOCAL_AGENT_VOICE_ENGINES = ("phonon", "sapi5", "macos", "kokoro", "piper", "espeak", "dectalk")
_MAX_VOICE_SETTINGS = 65_536


class VoiceRef(TypedDict):
    engine: str
    voice_id: str


class LocalVoices(TypedDict, total=False):
    default: VoiceRef
    by_engine: dict[str, VoiceRef]
    by_role: dict[str, VoiceRef]


def _bounded_text(value: object, limit: int) -> str | None:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        return None
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        return None
    return value


def _voice_ref(raw: object) -> VoiceRef | None:
    if not isinstance(raw, Mapping):
        return None
    engine = raw.get("engine")
    voice_id = _bounded_text(raw.get("voice_id"), 1024)
    if not isinstance(engine, str) or engine not in LOCAL_AGENT_VOICE_ENGINES or voice_id is None:
        return None
    return VoiceRef(engine=engine, voice_id=voice_id)


def _voice_map(raw: object) -> dict[str, VoiceRef]:
    result: dict[str, VoiceRef] = {}
    if isinstance(raw, Mapping):
        for key, value in raw.items():
            if len(result) == 64:
                break
            name, ref = _bounded_text(key, 256), _voice_ref(value)
            if name is not None and ref is not None:
                result[name] = ref
    return result


def read_local_voices(raw: object) -> LocalVoices:
    if not isinstance(raw, str) or len(raw) > _MAX_VOICE_SETTINGS:
        return {}
    try:
        decoded = json.loads(raw)
    except (ValueError, RecursionError):
        return {}
    if not isinstance(decoded, Mapping):
        return {}
    result: LocalVoices = {}
    if (default := _voice_ref(decoded.get("default"))) is not None:
        result["default"] = default
    if engines := _voice_map(decoded.get("by_engine")):
        result["by_engine"] = engines
    if roles := _voice_map(decoded.get("by_role")):
        result["by_role"] = roles
    return result


def write_local_voices(voices: LocalVoices) -> str:
    raw = json.dumps(voices, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    if len(raw) > _MAX_VOICE_SETTINGS:
        raise ValueError("Too many local voice preferences.")
    return json.dumps(
        read_local_voices(raw), ensure_ascii=True, sort_keys=True, separators=(",", ":")
    )


def normalize_fields(data: Mapping[str, Any]) -> dict[str, Any]:
    from quill.core.ai.agent_voice_aliases import read_voice_aliases, write_voice_aliases

    signal_mode = data.get("agent_signal_mode")
    if not isinstance(signal_mode, str) or signal_mode not in tuple(
        mode.value for mode in ActionFeedback
    ):
        signal_mode = "inherit"
    pack, preset = data.get("agent_signal_pack"), data.get("agent_last_preset")
    try:
        voices = write_local_voices(read_local_voices(data.get("agent_local_voice_choices")))
    except (ValueError, TypeError):
        voices = "{}"
    return {
        "agent_signal_mode": signal_mode,
        "agent_signal_pack": pack if pack == "vscode_signals" else "current",
        "agent_voice_input_enabled": data.get("agent_voice_input_enabled") is True,
        "agent_voice_output_enabled": data.get("agent_voice_output_enabled") is True,
        "agent_first_run_seen": data.get("agent_first_run_seen") is not False,
        "agent_last_preset": preset
        if isinstance(preset, str) and any(card.id == preset for card in PRESETS)
        else "",
        "agent_local_voice_choices": voices,
        "agent_voice_aliases": write_voice_aliases(
            read_voice_aliases(data.get("agent_voice_aliases"))
        ),
        "agent_voice_review_corrections": data.get("agent_voice_review_corrections") is True,
        "agent_voice_silence_tenths": normalize_silence_tenths(
            data.get("agent_voice_silence_tenths")
        ),
    }


def options_for(settings: EditorDictationSettings, look: LookId) -> LookSettings:
    inherited = getattr(settings, "action_feedback", ActionFeedback.SOUND)
    signals = (
        coerce(inherited)
        if settings.agent_signal_mode == "inherit"
        else coerce(settings.agent_signal_mode)
    )
    pack: SignalPackId = (
        "vscode_signals" if settings.agent_signal_pack == "vscode_signals" else "current"
    )
    return LookSettings(
        look,
        narration=agent_narration.normalize_mode(settings.agent_narration),
        signals=signals,
        signal_pack=pack,
        voice_input=settings.agent_voice_input_enabled,
        voice_output=settings.agent_voice_output_enabled,
        send_key=prompt_send.normalize_mode(settings.ai_prompt_send_key),
    )


def apply_to_editor(
    settings: EditorDictationSettings,
    current_look: LookId,
    proposal: PresetProposal,
    selected: Collection[PreferenceField],
    *,
    expected_signal_mode: str,
    supported: Collection[LookId],
    local_voice_input: bool = False,
    local_voice_output: bool = False,
    vscode_signals: bool = False,
    current_signals: bool = False,
) -> LookId:
    if settings.agent_signal_mode != expected_signal_mode:
        raise ValueError("Settings changed; review the preset again.")
    applied = apply_preset(
        options_for(settings, current_look),
        proposal,
        selected,
        supported=supported,
        local_voice_input=local_voice_input,
        local_voice_output=local_voice_output,
        vscode_signals=vscode_signals,
        current_signals=current_signals,
    )
    if "narration" in selected:
        settings.agent_narration = applied.narration
    if "send_key" in selected:
        settings.ai_prompt_send_key = applied.send_key
    if "signals" in selected:
        settings.agent_signal_mode = applied.signals.value
    if "signal_pack" in selected:
        settings.agent_signal_pack = applied.signal_pack
    if "voice_input" in selected:
        settings.agent_voice_input_enabled = applied.voice_input
    if "voice_output" in selected:
        settings.agent_voice_output_enabled = applied.voice_output
    if selected:
        settings.agent_last_preset = proposal.preset_id
    return applied.look
