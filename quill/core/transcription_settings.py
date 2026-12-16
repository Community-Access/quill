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


def editor_fields(data: Mapping[str, Any]) -> dict[str, Any]:
    """Keep a saved False. A file from before these switches defaults to on."""
    return load_fields(data) | {
        "notify_transcription_finished": bool(data.get("notify_transcription_finished", True)),
        "toasts_enabled": bool(data.get("toasts_enabled", True)),
    }


def notification_specs(spec: type[SettingSpec]) -> tuple[SettingSpec, ...]:
    """Keep the preferences next to the defaults they edit."""
    return (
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
    )
