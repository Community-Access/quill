"""Deliberate local voice commands using the existing native views, never approval/send."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.ai.agent_look_preferences import LookPreference
from quill.core.ai.conversation_model import RecordKind, RecordState, SessionState
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent
from quill.ui.agent_brief_host import private_summary


def dispatch_local_command(
    view: Any,
    intent: VoiceIntent,
    *,
    brief: Callable[[], None],
    stop_task: Callable[[], None] | None = None,
    expected_pending: object | None = None,
) -> bool:
    """Only view/model reading operations. No tool, draft mutation or agent message."""
    command = intent.command
    pending = next((row for row in view.model.records if row.state is RecordState.PENDING), None)
    if command is VoiceCommand.NEXT_QUESTION:
        if pending is not expected_pending:
            return False
        if pending is None:
            view._announce("No question waiting.")
        elif pending.kind in (RecordKind.QUESTION, RecordKind.APPROVAL):
            from quill.core.ai.chat_navigation import ChatMessage
            from quill.ui.ai_conversation_tools import read_message_as_text

            read_message_as_text(
                view.window,
                ChatMessage(1, 1, "Waiting request", private_summary(pending.full_text)),
            )
        else:
            return False
        return True
    if pending is not None or expected_pending is not None:
        return False
    if command is VoiceCommand.STOP:
        if (
            stop_task is None
            or getattr(view.window, "_views", None) is not view
            or not getattr(view.window, "_running", False)
            or view.model.session.state is not SessionState.WORKING
            or not view.window.IsActive()
        ):
            return False
        stop_task()
        return True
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
    # No voice approval, send, steer, undo, arbitrary correction or
    # continuous-mode command is executed here. All remain explicit review.
    return False


def command_aliases(view: Any, *, stop_task: bool, continuous: bool) -> tuple[VoiceCommand, ...]:
    """Offer only local handlers this specific host actually provides."""
    commands = [
        VoiceCommand.READ_LAST,
        VoiceCommand.STATUS,
        VoiceCommand.BRIEF_ME,
        VoiceCommand.NEXT_QUESTION,
        VoiceCommand.READ_BACK,
    ]
    if "changes" in view._panels:
        commands.append(VoiceCommand.CHANGES)
    if stop_task:
        commands.append(VoiceCommand.STOP)
    if continuous:
        commands.extend((VoiceCommand.HOLD, VoiceCommand.END))
    return tuple(commands)


def command_context_current(panel: Any) -> bool:
    """The captured turn, model and runner must not have changed."""
    return (
        getattr(panel, "_command_context", None)
        == getattr(panel, "command_context", lambda: None)()
    )


def finish_pending_review(panel: Any, result: CaptureResult) -> bool:
    """The sole pending-request voice action is read-only, with exact identity."""
    expected = panel._expected
    if expected is None or expected.pending_approval is None:
        return False
    if (
        result.route is CaptureRoute.COMMAND
        and result.intent is not None
        and result.intent.command is VoiceCommand.NEXT_QUESTION
        and expected.same_as(panel._target.target())
        and command_context_current(panel)
        and panel.command(result.intent)
    ):
        panel._result = panel._expected = None
        panel._status("Waiting request reviewed. Nothing approved.")
    else:
        panel._result = CaptureResult(CaptureRoute.REVIEW, result.text)
        panel._status("Waiting request unchanged. Use the keyboard to answer it.")
    return True


def edit_host_voice_commands(panel: Any) -> None:
    if not panel.capture.active:
        from quill.ui.agent_voice_alias_dialog import edit_voice_commands

        edit_voice_commands(
            panel,
            panel.settings,
            save=panel._save,
            announce=panel._announce,
            supported=panel.alias_commands(),
        )
