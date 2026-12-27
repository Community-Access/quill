"""Strict agent voice grammar and fail-closed action routing (Phase 4).

Recognition is a local interpretation step, never authorization or dispatch.
Only explicit voice-mode utterances can match commands. Speech in a normal
dictation field remains verbatim text. The broker and user-review UI stay the
authority for any action.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from quill.core.ai.permissions import Decision, PermissionCategory, RiskLevel


class VoiceCommand(StrEnum):
    DICTATE = "dictate"
    SEND = "send"
    STOP = "stop"
    STEER = "steer"
    READ_LAST = "read_last"
    CHANGES = "changes"
    STATUS = "status"
    NEXT_QUESTION = "next_question"
    APPROVE_ONCE = "approve_once"
    CONFIRM_REVIEWED = "confirm_reviewed"
    DENY = "deny"
    UNDO_TURN = "undo_turn"
    SWITCH_LOOK = "switch_look"
    BRIEF_ME = "brief_me"
    CHANGE_WORDS = "change_words"
    SCRATCH = "scratch"
    READ_BACK = "read_back"
    HOLD = "hold"
    RESUME = "resume"
    END = "end"


@dataclass(frozen=True, slots=True)
class VoiceIntent:
    command: VoiceCommand
    text: str = ""
    replacement: str = ""


_EXACT = {
    "send": VoiceCommand.SEND,
    "stop": VoiceCommand.STOP,
    "read the last answer": VoiceCommand.READ_LAST,
    "what changed": VoiceCommand.CHANGES,
    "what is it doing": VoiceCommand.STATUS,
    "next question": VoiceCommand.NEXT_QUESTION,
    "yes allow that once": VoiceCommand.APPROVE_ONCE,
    "yes do it": VoiceCommand.CONFIRM_REVIEWED,
    "no": VoiceCommand.DENY,
    "undo that turn": VoiceCommand.UNDO_TURN,
    "brief me": VoiceCommand.BRIEF_ME,
    "scratch that": VoiceCommand.SCRATCH,
    "read it back": VoiceCommand.READ_BACK,
    "hold on": VoiceCommand.HOLD,
    "go on": VoiceCommand.RESUME,
    "that's all": VoiceCommand.END,
}
_LOOKS = {
    "classic",
    "answer list",
    "terminal",
    "workbench",
    "outline",
    "document",
    "changes",
    "braille first",
    "guided",
}
# Editable aliases cannot introduce a new way to submit, approve, undo or
# execute anything; those fixed phrases deserve the most conservative parser.
_ALIASABLE = frozenset({
    VoiceCommand.READ_LAST,
    VoiceCommand.CHANGES,
    VoiceCommand.STATUS,
    VoiceCommand.NEXT_QUESTION,
    VoiceCommand.BRIEF_ME,
    VoiceCommand.READ_BACK,
    VoiceCommand.HOLD,
    VoiceCommand.RESUME,
    VoiceCommand.END,
    VoiceCommand.STOP,
})
_READ_ONLY = frozenset({
    PermissionCategory.READ_SELECTION,
    PermissionCategory.READ_DOCUMENT,
    PermissionCategory.READ_WORKSPACE,
})


def _normalized(text: str) -> str:
    return " ".join(text.casefold().replace(",", " ").rstrip(".?! ").split())


def parse_voice_command(
    utterance: str,
    *,
    voice_mode: bool = False,
    aliases: Mapping[str, VoiceCommand] | None = None,
) -> VoiceIntent:
    """Commands must occupy the whole utterance, except explicit argument forms."""
    if not voice_mode:
        return VoiceIntent(VoiceCommand.DICTATE, utterance)
    words = _normalized(utterance)
    if words in _EXACT:
        return VoiceIntent(_EXACT[words])
    steer = re.fullmatch(r"\s*steer\s*:\s*(\S.*)", utterance, flags=re.I | re.S)
    if steer:
        return VoiceIntent(VoiceCommand.STEER, steer[1])
    look = re.fullmatch(r"switch to (.+) look", words)
    if look and look[1] in _LOOKS:
        return VoiceIntent(VoiceCommand.SWITCH_LOOK, look[1].replace(" ", "_"))
    correction = re.fullmatch(
        r"\s*change\s+['\"]([^'\"]+)['\"]\s+to\s+['\"]([^'\"]+)['\"][.!?]?\s*",
        utterance,
        flags=re.I,
    )
    if correction:
        return VoiceIntent(VoiceCommand.CHANGE_WORDS, correction[1], correction[2])
    # Speech recognizers do not reliably insert quotation marks. An explicit
    # command-mode utterance with one unambiguous "to" delimiter can mean the
    # same review-only correction. Multiple delimiters remain ordinary text.
    natural = re.fullmatch(r"\s*change\s+(.+?)\s+to\s+(.+?)\s*[.!?]?\s*", utterance, re.I)
    if natural and len(re.findall(r"\s+to\s+", utterance, flags=re.I)) == 1:
        source, replacement = natural[1], natural[2]
        if not any(char in source + replacement for char in ("\n", '"', "'")):
            return VoiceIntent(VoiceCommand.CHANGE_WORDS, source, replacement)
    if aliases:
        alias = aliases.get(words)
        if alias in _ALIASABLE:
            return VoiceIntent(alias)
    return VoiceIntent(VoiceCommand.DICTATE, utterance)


APPROVAL_COMMANDS = frozenset({
    VoiceCommand.APPROVE_ONCE,
    VoiceCommand.CONFIRM_REVIEWED,
    VoiceCommand.DENY,
})


class VoiceApproval(StrEnum):
    DENY = "deny"
    ALLOW_ONCE = "allow_once"
    REVIEW = "review"
    NO_ACTION = "no_action"


@dataclass(frozen=True, slots=True)
class PendingVoiceApproval:
    """The live broker request identity, not text guessed from an AI message."""

    request_id: str
    category: PermissionCategory
    decision: Decision
    risk: RiskLevel
    outward_or_destructive: bool = False
    review_required: bool = False


def voice_approval(
    intent: VoiceIntent,
    pending: PendingVoiceApproval | None,
    *,
    captured_request_id: str = "",
    readback_request_id: str = "",
) -> VoiceApproval:
    """Return a candidate for the existing broker UI; never grant a task lease.

    Denied rules cannot become an approval. A high-risk or outward request
    always requires the actual native review/confirmation; recognizing a
    second phrase still does not bypass the broker.
    """
    if pending is None or not pending.request_id or captured_request_id != pending.request_id:
        return VoiceApproval.NO_ACTION
    if intent.command is VoiceCommand.DENY:
        return VoiceApproval.DENY
    if intent.command not in (VoiceCommand.APPROVE_ONCE, VoiceCommand.CONFIRM_REVIEWED):
        return VoiceApproval.NO_ACTION
    if pending.decision is Decision.DENY:
        return VoiceApproval.DENY
    if (
        pending.decision is not Decision.PREVIEW_REQUIRED
        and pending.risk is RiskLevel.LOW
        and pending.category in _READ_ONLY
        and not pending.outward_or_destructive
        and not pending.review_required
        and (
            intent.command is VoiceCommand.APPROVE_ONCE or readback_request_id == pending.request_id
        )
    ):
        return VoiceApproval.ALLOW_ONCE
    return VoiceApproval.REVIEW
