"""Ordered real settings and per-window look selection; rollback failed persistence."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from quill.core.ai.agent_learning_chooser import LearningResult
from quill.core.ai.agent_looks import LookId
from quill.core.transcription_settings import EditorDictationSettings

_FIELDS = (
    "agent_narration",
    "agent_signal_mode",
    "agent_signal_pack",
    "agent_voice_input_enabled",
    "agent_voice_output_enabled",
    "ai_prompt_send_key",
    "agent_last_preset",
    "agent_first_run_seen",
)


@dataclass(frozen=True)
class PreferenceSnapshot:
    values: tuple[tuple[str, str | bool], ...]


def preference_snapshot(settings: EditorDictationSettings) -> PreferenceSnapshot:
    values: list[tuple[str, str | bool]] = []
    for field in _FIELDS:
        value = getattr(settings, field)
        if not isinstance(value, (str, bool)):
            raise ValueError("Invalid agent preference.")
        values.append((field, value))
    return PreferenceSnapshot(tuple(values))


def restore_preferences(settings: EditorDictationSettings, previous: PreferenceSnapshot) -> None:
    for field, value in previous.values:
        setattr(settings, field, value)


@dataclass(frozen=True)
class LearningCommit:
    accepted: bool
    message: str = ""


def persist_learning(
    settings: EditorDictationSettings,
    previous: PreferenceSnapshot,
    result: LearningResult,
    current_look: LookId,
    *,
    save: Callable[[], None],
    save_look: Callable[[LookId], bool],
) -> LearningCommit:
    changed = preference_snapshot(settings) != previous
    wrote = False
    try:
        if changed:
            save()
            wrote = True
        if result.look != current_look and not save_look(result.look):
            raise OSError("The look preference could not be saved.")
    except Exception:  # noqa: BLE001
        restore_preferences(settings, previous)
        if wrote:
            try:
                save()
            except Exception:  # noqa: BLE001
                return LearningCommit(
                    False,
                    "Preset not applied. Previous settings restored here, "
                    "but settings file could not be restored.",
                )
        return LearningCommit(False, "Preset not applied. Previous settings and look kept.")
    return LearningCommit(True)
