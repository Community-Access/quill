"""Editor-local switches for transcriptions and speech model downloads.

QUILL and Lite use the same defaults and field names. These switches are
deliberately outside the dictation settings shared with other apps.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from quill.core.ai.agent_voice_turns import (
    DEFAULT_SILENCE_TENTHS,
    MAX_SILENCE_TENTHS,
    MIN_SILENCE_TENTHS,
)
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
    #: Optional budgets for one turn of a project task (#2564); 0 is none.
    agent_step_budget: int = 0
    agent_request_budget: int = 0
    #: The key that sends an AI prompt (#2549): enter | ctrl_enter.
    ai_prompt_send_key: str = "enter"
    agent_signal_mode: str = "inherit"
    agent_signal_pack: str = "current"
    agent_voice_input_enabled: bool = False
    agent_voice_output_enabled: bool = False
    #: Only a genuinely absent profile starts with onboarding pending (False).
    agent_first_run_seen: bool = True
    agent_last_preset: str = ""
    agent_local_voice_choices: str = "{}"
    agent_voice_aliases: str = "{}"
    agent_voice_review_corrections: bool = False
    #: Pause for a deliberately confirmed text-only voice conversation, in tenths.
    agent_voice_silence_tenths: int = DEFAULT_SILENCE_TENTHS


def editor_fields(data: Mapping[str, Any]) -> dict[str, Any]:
    """Keep a saved False. A file from before these switches defaults to on."""
    from quill.core.ai.agent_preferences import normalize_fields

    return (
        load_fields(data)
        | normalize_fields(data)
        | {
            "notify_transcription_finished": bool(data.get("notify_transcription_finished", True)),
            "toasts_enabled": bool(data.get("toasts_enabled", True)),
            "notify_ai_task": _ai_level(data.get("notify_ai_task")),
            "agent_narration": _narration(data.get("agent_narration")),
            "agent_step_budget": _budget(data.get("agent_step_budget")),
            "agent_request_budget": _budget(data.get("agent_request_budget")),
            "ai_prompt_send_key": _send_key(data.get("ai_prompt_send_key")),
        }
    )


def _budget(value: Any) -> int:
    from quill.core.ai.task_usage import clean_budget

    return clean_budget(value)


def _send_key(value: Any) -> str:
    from quill.core.ai.prompt_send import normalize_mode

    return normalize_mode(value)


def _narration(value: Any) -> str:
    from quill.core.ai.agent_narration import normalize_mode

    return normalize_mode(value)


def _ai_level(value: Any) -> str:
    from quill.core.ai.task_notify import normalize_level

    return normalize_level(value)


def notification_specs(spec: type[SettingSpec]) -> tuple[SettingSpec, ...]:
    """Keep the preferences next to the defaults they edit."""
    from quill.core.ai.agent_narration import NARRATION_HELP, NARRATION_LABELS, NARRATION_TITLE
    from quill.core.ai.prompt_send import SEND_KEY_HELP, SEND_KEY_LABELS, SEND_KEY_TITLE
    from quill.core.ai.task_notify import LEVEL_LABELS

    return (
        spec(
            "agent_signal_mode",
            "Agent signal feedback",
            "ai",
            "choice",
            "Agent-only signal feedback; inherit preserves the editor's preference.",
            choices=(
                ("inherit", "Inherit"),
                ("sound", "Sound"),
                ("speech", "Speech"),
                ("both", "Both"),
                ("silent", "Silent"),
            ),
        ),
        spec(
            "agent_signal_pack",
            "Agent signal pack",
            "ai",
            "choice",
            "Agent-only sound scheme, without changing the editor's scheme.",
            choices=(("current", "Current scheme"), ("vscode_signals", "VS Code Signals")),
        ),
        spec(
            "agent_voice_input_enabled",
            "Prefer local agent voice input",
            "ai",
            "bool",
            "Opt in to explicit local agent capture. No wake word or automatic recording.",
        ),
        spec(
            "agent_voice_output_enabled",
            "Prefer local agent voice output",
            "ai",
            "bool",
            "Use an installed local agent voice for completed replies.",
        ),
        spec(
            "agent_voice_silence_tenths",
            "Agent conversation pause (tenths of a second)",
            "ai",
            "int",
            "12 means 1.2 seconds. Applies only to an explicitly started text-only voice "
            "conversation; changing it does not start listening.",
            minimum=MIN_SILENCE_TENTHS,
            maximum=MAX_SILENCE_TENTHS,
        ),
        spec(
            "agent_first_run_seen",
            "Agent learning chooser seen",
            "ai",
            "bool",
            "Existing profiles are exempt; new profiles record the accepted or skipped chooser.",
        ),
        spec(
            "agent_last_preset",
            "Last agent learning preset",
            "ai",
            "text",
            "History of the last explicitly applied preset, not a current settings assertion.",
        ),
        spec(
            "agent_local_voice_choices",
            "Installed local agent voices",
            "ai",
            "text",
            "Machine-local validated voice identifiers; never audio or credentials.",
        ),
        spec(
            "agent_voice_aliases",
            "My agent voice commands",
            "ai",
            "text",
            "Exact safe local command aliases. Built-in safety phrases cannot be replaced.",
        ),
        spec(
            "agent_voice_review_corrections",
            "Review-only spoken corrections",
            "ai",
            "bool",
            "Allow corrections only to the previous unchanged voice review, never send or approve.",
        ),
        spec(
            "ai_prompt_send_key",
            SEND_KEY_TITLE,
            "ai",
            "choice",
            SEND_KEY_HELP,
            choices=tuple(SEND_KEY_LABELS.items()),
            keywords=("AI", "prompt", "send", "Enter", "Control Enter", "new line", "chat"),
        ),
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
            "agent_step_budget",
            "Step budget for a project task",
            "ai",
            "int",
            "How many steps one turn of an AI project task may take before it stops and "
            "asks whether to go on. It tells you once at 80 percent. 0 means no budget: "
            "the task asks after every 40 steps, as before.",
            minimum=0,
            maximum=10000,
            keywords=("AI", "task", "agent", "budget", "steps", "limit"),
        ),
        spec(
            "agent_request_budget",
            "Request budget for a project task",
            "ai",
            "int",
            "How many requests one turn of an AI project task may make to your AI before "
            "it stops and asks whether to go on. It tells you once at 80 percent. It "
            "counts only requests your AI reports; 0 means no budget.",
            minimum=0,
            maximum=10000,
            keywords=("AI", "task", "agent", "budget", "requests", "limit", "usage"),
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
