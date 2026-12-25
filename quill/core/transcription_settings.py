"""Editor-local switches for transcriptions and speech model downloads.

QUILL and Lite use the same defaults and field names. These switches are
deliberately outside the dictation settings shared with other apps.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from quill.core.windows_dictation.settings_fields import DictationSettings, load_fields

if TYPE_CHECKING:
    from quill.core.settings_specs import SettingSpec


@dataclass(slots=True)
class EditorDictationSettings(DictationSettings):
    notify_transcription_finished: bool = True
    toasts_enabled: bool = True
    #: AI task notifications (#2559): off | needs_you | every_turn. Off by default.
    notify_ai_task: str = "off"
    #: Spoken progress of AI tasks (#2607): outcomes | steps | quiet.
    agent_narration: str = "outcomes"


def editor_fields(data: Mapping[str, Any]) -> dict[str, Any]:
    """Keep a saved False. A file from before these switches defaults to on."""
    return load_fields(data) | {
        "notify_transcription_finished": bool(data.get("notify_transcription_finished", True)),
        "toasts_enabled": bool(data.get("toasts_enabled", True)),
        "notify_ai_task": _ai_level(data.get("notify_ai_task")),
        "agent_narration": _narration(data.get("agent_narration")),
    }


def _narration(value: Any) -> str:
    from quill.core.ai.agent_narration import normalize_mode

    return normalize_mode(value)


def _ai_level(value: Any) -> str:
    from quill.core.ai.task_notify import normalize_level

    return normalize_level(value)


def notification_specs(spec: type[SettingSpec]) -> tuple[SettingSpec, ...]:
    """Keep the preferences next to the defaults they edit."""
    from quill.core.ai.agent_narration import NARRATION_HELP, NARRATION_LABELS, NARRATION_TITLE
    from quill.core.ai.task_notify import LEVEL_LABELS

    return (
        spec(
            "agent_narration",
            NARRATION_TITLE,
            "ai",
            "choice",
            NARRATION_HELP,
            choices=tuple(NARRATION_LABELS.items()),
            keywords=("AI", "task", "agent", "speech", "progress", "quiet", "steps", "verbosity"),
        ),
        spec(
            "notify_transcription_finished",
            "Notify when a transcription or model download finishes",
            "transcription",
            "bool",
            "Show a Windows notification when a transcription or model "
            "download finishes while QUILL is in the background. Choose it to open the result. "
            "If off, QUILL speaks instead. Quiet Hours can hold a success. "
            "Failures always get through.",
            keywords=("notification", "toast", "transcription", "transcript", "download"),
        ),
        spec(
            "toasts_enabled",
            "Show Windows notifications for transcriptions and downloads",
            "transcription",
            "bool",
            "Turn off all Windows notifications for this work, including failures. "
            "QUILL speaks instead and keeps a record in Notifications.",
            keywords=("notification", "toast", "desktop", "pop-up"),
        ),
        spec(
            "notify_ai_task",
            "Notify me about AI tasks",
            "ai",
            "choice",
            "Show a Windows notification when an AI task needs your answer, stops, or "
            "finishes while QUILL is in the background. Choose it to bring the task "
            "back. Only when a task needs me tells you about questions and stopped "
            "tasks; Every finished turn adds each finished answer. Off by default. "
            "Each one is also kept in Notifications. Focus Assist and Quiet Hours "
            "hold the pop-up back, and QUILL never speaks while you are in another app.",
            choices=tuple(LEVEL_LABELS.items()),
            keywords=("notification", "toast", "AI", "task", "agent", "project", "finished"),
        ),
    )
