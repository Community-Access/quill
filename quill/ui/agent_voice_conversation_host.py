"""Continuous voice only for the native text-only conversation send route."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.agent_local_capture import installed_local_engines
from quill.core.ai.agent_local_voice_runtime import installed_agent_voices
from quill.core.ai.agent_voice_conversation import LocalVoiceConversation
from quill.core.ai.agent_voice_turns import VoiceTurnState
from quill.core.ai.conversation_model import SessionState
from quill.core.dictation_owner import microphone_holder
from quill.ui.dialog_contract import show_modal_dialog


class NativeVoiceConversation:
    def __init__(self, view: Any, binding: Any, *, send: Callable[[], bool]) -> None:
        self.view = view
        self.binding = binding
        self.panel = binding.panel
        self._send = send
        self.loop: LocalVoiceConversation | None = None
        self.panel.continuous_result = self._captured
        self.panel.on_voice_pref_disabled = self.stop
        self.panel.capture.on_incomplete = self.incomplete
        self.panel.on_manual_start = self.manual_start
        self.panel.on_manual_finish = self.manual_finish
        self.panel.on_manual_cancel = self.manual_cancel
        self.panel.on_manual_stop_reply = self.manual_stop_reply

    @property
    def active(self) -> bool:
        return self.loop is not None and self.loop.active

    def _idle(self) -> bool:
        if self.binding.closed or not self.view.window.IsActive():
            return False
        composer = self.binding.composer()
        try:
            no_mic = microphone_holder() is None
        except Exception:  # noqa: BLE001
            return False
        return bool(
            composer is not None
            and not composer.GetValue()
            and composer.IsEnabled()
            and composer.IsEditable()
            and self.binding.pending() is None
            and self.view.model.session.state in (SessionState.IDLE, SessionState.DONE)
            and not getattr(self.view.window, "_busy", False)
            and self.panel.settings.agent_voice_input_enabled
            and self.panel.settings.agent_voice_output_enabled
            and not self.panel.capture.active
            and self.panel.readback.ready_to_listen()
            and no_mic
        )

    def _submit(self, text: str) -> bool:
        return self.panel.append_continuous(text) and self._send()

    def _play(self, text: str, complete: Callable[[bool], None]) -> bool:
        if self.binding.closed or not self.view.window.IsActive():
            return False
        try:
            if microphone_holder() is not None:
                return False
        except Exception:  # noqa: BLE001
            return False
        engine = str(
            getattr(getattr(self.view.window, "_service", None), "connection_in_use", "") or ""
        )
        return self.panel.readback.deliver(
            text,
            self.panel.settings,
            agent_engine=engine,
            role="agent",
            conversation_mode=True,
            announce_default=False,
            on_complete=complete,
        )

    def _captured(self, result: Any, unchanged: bool) -> bool:
        return bool(self.loop and self.loop.captured(result, unchanged=unchanged))

    def _report(self, text: str) -> None:
        self.panel._status(text)

    def _available(self) -> bool:
        try:
            language = self.panel.settings.windows_dictation_language or "en"
            return bool(
                installed_local_engines(language)
                and any(
                    row.installed and row.id
                    for rows in installed_agent_voices(self.panel.settings).values()
                    for row in rows
                )
            )
        except Exception:  # noqa: BLE001
            return False

    def start(self) -> None:
        if self.active:
            self._report("Voice conversation is already open. Pause, resume or end it.")
            return
        if not self._idle() or not self._available():
            self._report(
                "Enable local voice input and output, install local speech, "
                "and clear the idle draft first."
            )
            return
        dialog = wx.MessageDialog(
            self.view.window,
            "In this text-only conversation, ordinary recognized requests will be sent "
            "automatically after the selected silence; text goes to the connected AI, "
            "including configured document context, but audio stays on this computer. "
            "The local voice reads the "
            "answer, then listening can resume. Voice cannot approve actions or issue "
            "tool commands. Hold on pauses, that's all ends. Ctrl F9 ends listening "
            "or pauses playback. Closing, leaving the window, or a pending question "
            "stops automatic listening. Start this session?",
            "Start local voice conversation",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        dialog.SetHelpText("Choose Yes to opt into automatic text-only requests for this session.")
        try:
            if show_modal_dialog(dialog, "Start local voice conversation") != wx.ID_YES:
                return
        finally:
            dialog.Destroy()
        silence = wx.NumberEntryDialog(
            self.view.window,
            "Pause before sending ordinary speech. Enter tenths of a second.",
            "Tenths of a second",
            "Voice conversation silence",
            12,
            2,
            100,
        )
        silence.SetHelpText("12 means 1.2 seconds. 2 to 100 tenths are supported.")
        try:
            if show_modal_dialog(silence, "Voice conversation silence") != wx.ID_OK:
                return
            seconds = silence.GetValue() / 10
        finally:
            silence.Destroy()

        wx.CallAfter(self.begin_confirmed, seconds)

    def begin_confirmed(self, seconds: float) -> None:
        if self.active or not self._idle():
            return
        if not self.panel.IsShown():
            self.binding.toggle_panel()
        self.loop = LocalVoiceConversation(
            model=lambda: self.view.model,
            idle=self._idle,
            capture=lambda seconds, end: self.panel.start_listening(
                silence_seconds=seconds, on_silence=end
            ),
            finish_capture=self.panel.finish_listening,
            cancel_capture=lambda: self.panel.cancel_listening(notify=False),
            submit=self._submit,
            play=self._play,
            stop_playback=self.panel.readback.stop,
            report=self._report,
            silence_seconds=seconds,
        )
        self.loop.start()

    def incomplete(self) -> None:
        if self.active and self.loop is not None:
            self.loop.pause("Local speech did not produce a final request. Resume explicitly.")
        else:
            self.panel.restore_incomplete_review()

    def manual_start(self) -> None:
        if self.active:
            self._report("Use Pause or resume voice conversation, or end it first.")
        else:
            self.panel.start_listening()

    def manual_finish(self) -> None:
        if self.active and self.loop is not None:
            self.loop.finish_now()
        else:
            self.panel.finish_listening()

    def manual_cancel(self) -> None:
        if self.active:
            self.stop(notify=True)
        else:
            self.panel.cancel_listening()

    def manual_stop_reply(self) -> None:
        if self.active and self.loop is not None:
            self.loop.pause()
        else:
            self.panel.readback.stop()

    def pause_resume(self) -> None:
        if self.loop is None or not self.loop.active:
            self._report("No voice conversation is open.")
        elif self.loop.turns.state is VoiceTurnState.PAUSED:
            if not self.loop.resume():
                self._report(
                    "The conversation is not ready. Finish the waiting turn and clear the draft."
                )
        else:
            self.loop.pause()

    def key(self) -> bool:
        if self.loop is None or not self.loop.active:
            return False
        if self.loop.turns.state is VoiceTurnState.LISTENING:
            self.loop.finish_now()
        else:
            self.pause_resume()
        return True

    def changed(self) -> None:
        release = getattr(self.binding, "release_send_host", None)
        if release is not None:
            release.reset_if_changed()
        if self.loop is not None and self.loop.active:
            self.loop.model_changed()

    def composer_changed(self) -> None:
        if self.loop is not None and self.loop.active and not self.loop.submitting:
            self.stop()

    def reply(self, text: str) -> bool:
        return bool(self.loop and self.loop.reply(text))

    def stop(self, *, notify: bool = False) -> None:
        if self.loop is not None:
            self.loop.end(notify=notify)


def install_voice_conversation(view: Any, binding: Any, send: Callable[[], bool]) -> None:
    conversation = NativeVoiceConversation(view, binding, send=send)
    binding.continuous = conversation
    from quill.ui.agent_release_send_host import install_release_send

    install_release_send(view, binding, send)
    for label, command in (
        ("Start voice conversation...", conversation.start),
        ("Pause or resume voice conversation", conversation.pause_resume),
        ("End voice conversation", lambda: conversation.stop(notify=True)),
    ):
        item = view._view_menu.Append(wx.ID_ANY, label)
        view.window.Bind(wx.EVT_MENU, lambda _event, run=command: run(), item)


def submit_text_only(window: Any) -> bool:
    """Reuse the real chat send route, never slash commands or setup dialogs."""
    if not window or window._busy:
        return False
    model = window._conversation.model
    before = len(model.turns)
    window._send(local_commands=False, continuous=True)
    return bool(window._busy or (window._conversation.model is model and len(model.turns) > before))
