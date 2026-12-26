"""Deliberate local voice commands using the existing native views, never approval/send."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.ai.agent_look_preferences import LookPreference
from quill.core.ai.conversation_model import RecordKind, RecordState
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent
from quill.ui.agent_brief_host import private_summary


def dispatch_local_command(
    view: Any,
    intent: VoiceIntent,
    *,
    brief: Callable[[], None],
) -> bool:
    """Only view/model reading operations. No tool, draft mutation or agent message."""
    if any(record.state is RecordState.PENDING for record in view.model.records):
        return False
    command = intent.command
    if command is VoiceCommand.READ_LAST:
        latest = next(
            (row for row in reversed(view.model.records) if row.kind is RecordKind.ANSWER),
            None,
        )
        if latest is None:
            view._announce("No answer yet.")
        else:
            from quill.core.ai.chat_navigation import ChatMessage
            from quill.ui.ai_conversation_tools import read_message_as_text

            read_message_as_text(
                view.window, ChatMessage(1, 1, "Agent answer", private_summary(latest.full_text))
            )
        return True
    if command is VoiceCommand.STATUS:
        view._announce("Current conversation: " + view.model.session.state.value.replace("_", " "))
        return True
    if command is VoiceCommand.BRIEF_ME:
        brief()
        return True
    if command in (VoiceCommand.CHANGES, VoiceCommand.SWITCH_LOOK):
        requested = "changes" if command is VoiceCommand.CHANGES else intent.text
        if requested not in ("classic", *view._panels):
            return False
        from quill.ui.agent_guided_host import can_switch_guided

        if not can_switch_guided(view, requested):
            return False
        view.use(LookPreference(requested, view.look.tab_to_review))
        if command is VoiceCommand.CHANGES and not view.model.changes:
            view._announce("No recorded changes.")
        return True
    # No voice approval, send, steer, undo, stop-task, arbitrary correction or
    # continuous-mode command is executed here. All remain explicit review.
    return False
