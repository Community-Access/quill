"""Editable safe exact voice phrases and review-only corrections."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from quill.core.ai.voice_commands import (
    VoiceCommand,
    VoiceIntent,
    _normalized,
    parse_voice_command,
)

MAX_ALIASES = 40
_MAX_RAW = 16_384
SAFE_ALIAS_COMMANDS = {
    VoiceCommand.READ_LAST: "Read last answer",
    VoiceCommand.CHANGES: "Review changes",
    VoiceCommand.STATUS: "Conversation status",
    VoiceCommand.BRIEF_ME: "Brief me",
    VoiceCommand.NEXT_QUESTION: "Read the current waiting question",
    VoiceCommand.STOP: "Stop this running task",
    VoiceCommand.READ_BACK: "Read previous review",
    VoiceCommand.HOLD: "Pause text-only voice conversation",
    VoiceCommand.END: "End text-only voice conversation",
}
# Even a benign alias must not make a familiar assent/destructive phrase do
# something unexpected. Fixed grammar always keeps priority.
_RESERVED = re.compile(
    r"\b(?:yes|no|ok|okay|sure|allow|approve|confirm|send|steer|undo|delete|"
    r"publish|push|execute|run|remove|change|switch)\b",
    re.I,
)


def normalize_phrase(phrase: object) -> str:
    if not isinstance(phrase, str) or not phrase.strip() or len(phrase) > 120:
        raise ValueError("Enter a voice phrase of 1 to 120 characters.")
    if any(ord(char) < 32 or ord(char) == 127 for char in phrase):
        raise ValueError("A voice phrase must be one line.")
    normalized = _normalized(phrase)
    if not normalized or not any(char.isalpha() for char in normalized):
        raise ValueError("A voice phrase must contain words.")
    if (
        _RESERVED.search(normalized)
        or parse_voice_command(phrase, voice_mode=True).command is not VoiceCommand.DICTATE
    ):
        raise ValueError("That phrase is reserved for a fixed or safety-sensitive command.")
    return normalized


def add_alias(
    aliases: Mapping[str, VoiceCommand], phrase: str, command: VoiceCommand
) -> dict[str, VoiceCommand]:
    key = normalize_phrase(phrase)
    if command not in SAFE_ALIAS_COMMANDS:
        raise ValueError("Only implemented safe local commands can have aliases.")
    if key in aliases:
        raise ValueError("That voice phrase is already assigned. Remove it first.")
    if len(aliases) >= MAX_ALIASES:
        raise ValueError("There are too many voice phrases. Remove one before adding another.")
    candidate = {**aliases, key: command}
    if len(json.dumps(candidate, ensure_ascii=True)) > _MAX_RAW:
        raise ValueError("The voice alias list is too large. Remove a phrase first.")
    return candidate


def read_voice_aliases(raw: object) -> dict[str, VoiceCommand]:
    if not isinstance(raw, str) or len(raw) > _MAX_RAW:
        return {}
    try:
        parsed = json.loads(raw)
    except (ValueError, RecursionError):
        return {}
    if not isinstance(parsed, dict):
        return {}
    aliases: dict[str, VoiceCommand] = {}
    for phrase, value in parsed.items():
        try:
            aliases = add_alias(aliases, phrase, VoiceCommand(value))
        except (ValueError, TypeError):
            continue
    return aliases


def write_voice_aliases(aliases: Mapping[str, VoiceCommand]) -> str:
    validated: dict[str, VoiceCommand] = {}
    for phrase, command in aliases.items():
        validated = add_alias(validated, phrase, command)
    return json.dumps(validated, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


class CorrectionAction(StrEnum):
    REPLACED = "replaced"
    DISCARDED = "discarded"
    READ = "read"
    UNCHANGED = "unchanged"


@dataclass(frozen=True, slots=True)
class ReviewCorrection:
    action: CorrectionAction
    text: str
    message: str


def correct_review(text: str, intent: VoiceIntent) -> ReviewCorrection:
    """Only a unique literal replacement, discard of this review, or explicit reading."""
    if not text.strip():
        return ReviewCorrection(CorrectionAction.UNCHANGED, text, "No previous reviewed text.")
    if intent.command is VoiceCommand.SCRATCH:
        return ReviewCorrection(
            CorrectionAction.DISCARDED, "", "Reviewed text discarded. Draft unchanged."
        )
    if intent.command is VoiceCommand.READ_BACK:
        return ReviewCorrection(
            CorrectionAction.READ, text, "Reviewed text retained. Nothing sent."
        )
    if intent.command is VoiceCommand.CHANGE_WORDS:
        first = text.find(intent.text)
        if (
            not intent.text
            or first < 0
            or text.find(intent.text, first + 1) >= 0
            or not intent.replacement
        ):
            return ReviewCorrection(
                CorrectionAction.UNCHANGED,
                text,
                "Correction needs exactly one matching phrase. Previous review unchanged.",
            )
        return ReviewCorrection(
            CorrectionAction.REPLACED,
            text.replace(intent.text, intent.replacement, 1),
            "Review corrected. Check it before appending to the draft.",
        )
    return ReviewCorrection(CorrectionAction.UNCHANGED, text, "No correction applied.")
