"""Opt-in native agent voice panel. No implicit send, grant, cloud or wake word."""

from __future__ import annotations

import time
from collections.abc import Callable

import wx

from quill.core.ai.agent_local_capture import AgentLocalCapture
from quill.core.ai.agent_local_readback import AgentLocalReadback
from quill.core.ai.agent_local_voice_runtime import installed_agent_voices
from quill.core.ai.agent_preferences import VoiceRef
from quill.core.ai.agent_release_send import ReleaseSend
from quill.core.ai.agent_voice_aliases import read_voice_aliases
from quill.core.ai.agent_voice_review_buffer import PriorVoiceReview, VoiceReviewUpdate
from quill.core.ai.agent_voice_scope import (
    AGENT_ANSWER_ROLE,
    LOCAL_NARRATOR_ROLE,
    VoiceScope,
    set_voice_choice,
    voice_choice,
)
from quill.core.ai.agent_voice_turns import automatic_voice_released
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute, ComposerTarget
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent
from quill.core.announce.service import AnnouncementService
from quill.core.dictation_owner import MicrophoneLock
from quill.core.transcription_settings import EditorDictationSettings
from quill.core.windows_dictation.hold import HoldAction, HoldToTalk
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_voice_command_host import (
    command_context_current,
    edit_host_voice_commands,
    finish_pending_review,
)
from quill.ui.agent_voice_composer_target import (
    NativeComposerVoiceTarget as NativeComposerVoiceTarget,
)
from quill.ui.agent_voice_layout import AgentVoiceScrollPanel
from quill.ui.dpi import dip
from quill.ui.read_only_text import add_reading_field, reading_field


class AgentVoiceControls(AgentVoiceScrollPanel):
    def __init__(
        self,
        parent: wx.Window,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        pending: Callable[[], object | None],
        settings: EditorDictationSettings,
        save_settings: Callable[[], None],
        announcements: AnnouncementService,
        announce: Callable[[str], None],
        app: str,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self._save = save_settings
        self._announce = announce
        self._target = NativeComposerVoiceTarget(composer, pending)
        self.command: Callable[[VoiceIntent], bool] = lambda _: False
        self.alias_commands: Callable[[], tuple[VoiceCommand, ...]] = lambda: ()
        self.command_context: Callable[[], object] = lambda: None
        self._command_context: object = None
        self.continuous_result: Callable[[CaptureResult, bool], bool] = lambda *_: False
        self.on_voice_pref_disabled: Callable[[], None] = lambda: None
        self.on_manual_start: Callable[[], object] = self.start_listening
        self.on_manual_finish: Callable[[], object] = self.finish_listening
        self.on_manual_cancel: Callable[[], object] = self.cancel_listening
        self.on_manual_stop_reply: Callable[[], object] = lambda: self.readback.stop()
        self._continuous_capture = False
        self.release_send: ReleaseSend | None = None
        self._release_capture = False
        self._expected: ComposerTarget | None = None
        self._result: CaptureResult | None = None
        self._prior_review = PriorVoiceReview()
        self._hold = HoldToTalk(hold_enabled=settings.windows_dictation_hold_to_talk)
        self._voices: list[tuple[str, str]] = []
        self._voice_labels: list[str] = []
        self._scopes = [VoiceScope()]
        self.current_engine: Callable[[], str] = lambda: ""
        self._closed = False
        set_accessible_name(self, "Agent voice controls")
        self.SetHelpText(
            "Enable local voice explicitly. Review final text before adding to the native draft. "
            "Text-only conversations have separate opt-in send modes. "
            "Voice never approves actions. "
            "Tab through these controls; the focused control scrolls into view."
        )
        root = wx.BoxSizer(wx.VERTICAL)
        pad = dip(self, 3)
        self.input_enabled = wx.CheckBox(self, label="Enable local voice input")
        self.input_enabled.SetValue(settings.agent_voice_input_enabled)
        self.input_enabled.SetHelpText("Opt in to explicit local capture; never starts listening.")
        root.Add(self.input_enabled, 0, wx.ALL, pad)
        self.command_mode = wx.CheckBox(self, label="Recognize local voice commands")
        self.command_mode.SetHelpText(
            "Explicit session-only mode: read the last answer, status, changes, Brief Me, "
            "switch looks, read a waiting request, or stop a running task where supported. "
            "It never sends, steers, undoes or grants an approval."
        )
        root.Add(self.command_mode, 0, wx.ALL, pad)
        self.my_commands = wx.Button(self, label="My voice commands...")
        self.my_commands.SetHelpText(
            "Edit safe voice aliases and optional review corrections. No recording starts."
        )
        root.Add(self.my_commands, 0, wx.ALL, pad)
        self.output_enabled = wx.CheckBox(self, label="Enable local voice output")
        self.output_enabled.SetValue(settings.agent_voice_output_enabled)
        self.output_enabled.SetHelpText("Use installed local voice for completed replies.")
        root.Add(self.output_enabled, 0, wx.ALL, pad)
        row = wx.WrapSizer(wx.HORIZONTAL)
        self.start = wx.Button(self, label="Start listening")
        self.stop = wx.Button(self, label="Stop and review")
        self.cancel = wx.Button(self, label="Cancel voice input")
        self.start.SetHelpText("Explicitly start local capture, after voice playback stops.")
        self.stop.SetHelpText("Keep final local recognition for review.")
        self.cancel.SetHelpText("Discard captured speech and close the microphone.")
        for button in (self.start, self.stop, self.cancel):
            row.Add(button, 0, wx.ALL, pad)
        root.Add(row, 0, wx.EXPAND)
        self.status = wx.StaticText(self, label="Voice input is idle.")
        root.Add(self.status, 0, wx.ALL | wx.EXPAND, pad)
        self.review = reading_field(
            self, name="Provisional and final voice review", min_lines=4, min_chars=55
        )
        self.review.SetHelpText(
            "Provisional text is never inserted. Copy, append, or explicitly insert "
            "at the original selection."
        )
        add_reading_field(root, self.review, border=pad)
        self.insert = wx.Button(self, label="Append reviewed text to draft")
        self.insert.SetHelpText("Append only if the original composer and draft are unchanged.")
        self.insert_selection = wx.Button(self, label="Insert reviewed text at original selection")
        self.insert_selection.SetHelpText(
            "Replace the selection or insert at its caret only if the original composer, draft, "
            "and selection are unchanged. Nothing is sent."
        )
        actions = wx.WrapSizer(wx.HORIZONTAL)
        actions.Add(self.insert, 0, wx.ALL, pad)
        actions.Add(self.insert_selection, 0, wx.ALL, pad)
        root.Add(actions, 0, wx.EXPAND)
        self.create_voice_selector(root, pad)
        self.finish_layout(root)
        self.capture = AgentLocalCapture(
            microphone_lock=MicrophoneLock(app),
            post=wx.CallAfter,
            target=self._target.target,
            preview=self._preview,
            result=self._completed,
            status=self._status,
        )
        self.capture.on_incomplete = self.restore_incomplete_review
        self.readback = AgentLocalReadback(
            announcements=announcements, post=wx.CallAfter, status=self._status
        )
        self.my_commands.Bind(wx.EVT_BUTTON, lambda _: edit_host_voice_commands(self))
        self.input_enabled.Bind(wx.EVT_CHECKBOX, self._input)
        self.output_enabled.Bind(wx.EVT_CHECKBOX, self._output)
        self.start.Bind(wx.EVT_BUTTON, lambda _: self.on_manual_start())
        self.stop.Bind(wx.EVT_BUTTON, lambda _: self.on_manual_finish())
        self.cancel.Bind(wx.EVT_BUTTON, lambda _: self.on_manual_cancel())
        self.insert.Bind(wx.EVT_BUTTON, self._insert)
        self.insert_selection.Bind(
            wx.EVT_BUTTON, lambda event: self._insert(event, at_selection=True)
        )
        self.refresh.Bind(wx.EVT_BUTTON, self._find_voices)
        self.voice.Bind(wx.EVT_CHOICE, self._select_voice)
        self.voice_scope.Bind(wx.EVT_CHOICE, lambda _event: self._render_voice_choices())
        self.stop_reply.Bind(wx.EVT_BUTTON, lambda _: self.on_manual_stop_reply())
        self.Bind(wx.EVT_WINDOW_DESTROY, self._destroyed)
        self._update_buttons()

    def _set_pref(self, name: str, value: bool | str) -> bool:
        old = getattr(self.settings, name)
        setattr(self.settings, name, value)
        try:
            self._save()
        except Exception:  # noqa: BLE001
            setattr(self.settings, name, old)
            self._status("Voice preference could not be saved.")
            return False
        return True

    def _input(self, _event: wx.CommandEvent) -> None:
        if not self.input_enabled.GetValue():
            self.cancel_listening()
        self._set_pref("agent_voice_input_enabled", self.input_enabled.GetValue())
        self.sync_preferences()

    def _output(self, _event: wx.CommandEvent) -> None:
        if not self.output_enabled.GetValue():
            self.readback.stop()
        self._set_pref("agent_voice_output_enabled", self.output_enabled.GetValue())
        self.sync_preferences()

    def sync_preferences(self) -> None:
        if not (
            self.settings.agent_voice_input_enabled and self.settings.agent_voice_output_enabled
        ):
            self.on_voice_pref_disabled()
        self._update_voice_scopes()
        self.input_enabled.SetValue(self.settings.agent_voice_input_enabled)
        self.output_enabled.SetValue(self.settings.agent_voice_output_enabled)
        if not self.settings.agent_voice_input_enabled and self.release_send:
            self.release_send.clear()
        if not self.settings.agent_voice_input_enabled and self.capture.active:
            self.cancel_listening()
        if not self.settings.agent_voice_output_enabled:
            self.readback.stop()
        self._update_buttons()

    def _status(self, message: str) -> None:
        if not self._closed:
            self.label_status(message)
            self._announce(message)
            self._update_buttons()

    def _preview(self, text: str) -> None:
        if not self._closed:
            self.review.ChangeValue(text)

    def _completed(self, result: CaptureResult) -> None:
        self._result = result
        self.review.ChangeValue(result.text)
        if self._continuous_capture:
            self._continuous_capture = False
            expected = self._expected
            unchanged = expected is not None and expected.same_as(self._target.target())
            if automatic_voice_released() and self.continuous_result(result, unchanged):
                self._result = None
                self._expected = None
                self._update_buttons()
            else:
                self._status(
                    "Voice review ready. Automatic conversation paused; check the draft or status."
                )
            return
        if self._release_capture:
            self._release_capture = False
            if (
                automatic_voice_released()
                and self.release_send is not None
                and self.release_send.submit(result)
            ):
                self._expected = self._result = None
                self._status("Text request sent on key release.")
                return
            if result.route is not CaptureRoute.DRAFT:
                self._result = CaptureResult(CaptureRoute.REVIEW, result.text)
            self._status("Voice review ready. Check the draft or status; no automatic retry.")
            return
        if finish_pending_review(self, result):
            return
        update = self._prior_review.finish(
            self._target.target(), result, context_current=command_context_current(self)
        )
        if update is not None:
            self._apply_review_update(update)
            return
        if (
            result.route is CaptureRoute.COMMAND
            and result.intent is not None
            and self._expected is not None
            and self._expected.pending_approval is None
            and self._expected.same_as(self._target.target())
            and command_context_current(self)
            and self.command(result.intent)
        ):
            self._result = None
            self._expected = None
            self.label_status("Local voice command completed. Nothing sent.")
            self._update_buttons()
            return
        self._status(
            "Voice review ready. Append, insert at the original selection, or copy the text."
        )

    def _apply_review_update(self, update: VoiceReviewUpdate, *, notify: bool = True) -> None:
        self._result, self._expected = update.result, update.expected
        self.review.ChangeValue(update.result.text if update.result is not None else "")
        if notify:
            if (
                update.command is not None
                and command_context_current(self)
                and self.command(update.command)
            ):
                self.label_status("Local voice command completed. Previous review kept.")
                self._update_buttons()
            else:
                self._status(update.message)
            if update.read_text:
                self._announce(update.read_text)
        else:
            self.label_status(update.message)
            self._update_buttons()

    def restore_incomplete_review(self, *, notify: bool = True) -> bool:
        if self.release_send:
            self.release_send.clear()
        self._release_capture = False
        update = self._prior_review.cancel(
            self._target.target(), context_current=command_context_current(self)
        )
        if update is None:
            return False
        self._apply_review_update(update, notify=notify)
        return True

    def _update_buttons(self) -> None:
        if self._closed:
            return
        active = self.capture.active
        self.command_mode.Enable(self.settings.agent_voice_input_enabled and not active)
        self.my_commands.Enable(not active)
        self.start.Enable(self.settings.agent_voice_input_enabled and not active)
        self.stop.Enable(active)
        self.cancel.Enable(active)
        reviewed = (
            not active
            and self._result is not None
            and self._expected is not None
            and self._result.route is CaptureRoute.DRAFT
            and self._expected.pending_approval is None
        )
        self.insert.Enable(reviewed)
        self.insert_selection.Enable(reviewed)

    def start_listening(
        self,
        *,
        silence_seconds: float | None = None,
        on_silence: Callable[[], None] | None = None,
        from_key: bool = False,
    ) -> bool:
        if self._closed or self.capture.active or not self.settings.agent_voice_input_enabled:
            return False
        if (
            silence_seconds is not None or on_silence is not None
        ) and not automatic_voice_released():
            return False
        if self._target.composer() is None:
            self._status("No native composer is available.")
            return False
        expected = self._target.target()
        waiting = expected.pending_approval is not None
        if waiting and (
            on_silence is not None or not self.command_mode.GetValue() or self._result is not None
        ):
            self._status(
                "Use local command mode with an empty review to read the waiting question."
            )
            return False
        self.readback.stop()
        if not self.readback.ready_to_listen():
            self._status("Playback is still stopping. Start listening again when it is quiet.")
            return False
        self._release_capture = bool(
            automatic_voice_released()
            and not waiting
            and from_key
            and self._result is None
            and self.release_send
            and self.release_send.arm()
        )
        previous_context_current = command_context_current(self)
        self._command_context = self.command_context()
        self._prior_review.begin(
            expected,
            self._expected,
            self._result,
            enabled=not waiting
            and self.settings.agent_voice_review_corrections
            and self.command_mode.GetValue()
            and on_silence is None
            and not self._release_capture,
            context_current=previous_context_current,
        )
        self._result = None
        self._expected = expected
        self._continuous_capture = on_silence is not None
        self.review.ChangeValue("")
        running = self.capture.start(
            enabled=True,
            microphone=self.settings.windows_dictation_microphone,
            language=self.settings.windows_dictation_language or "en",
            voice_mode=self._continuous_capture or self.command_mode.GetValue(),
            send_on_release=self._release_capture,
            pending_read_only=waiting,
            aliases=read_voice_aliases(self.settings.agent_voice_aliases),
            silence_seconds=silence_seconds,
            on_silence=on_silence,
        )
        if not running:
            self._continuous_capture = False
            self.restore_incomplete_review()
        self._update_buttons()
        return running

    def append_continuous(self, text: str) -> bool:
        if not automatic_voice_released():
            return False
        expected = self._expected
        composer = self._target.composer()
        return bool(
            expected is not None
            and composer is not None
            and not composer.GetValue()
            and self._target.append(expected, text)
        )

    def finish_listening(self, *, released: bool = False) -> bool:
        if not released and self.release_send:
            self.release_send.clear()
        return self.capture.finish(released=released)

    def cancel_listening(self, *, notify: bool = True) -> None:
        self._hold.reset()
        self._continuous_capture = False
        self.capture.cancel()
        if self.restore_incomplete_review(notify=notify):
            return
        self._expected = None
        self._result = None
        if notify:
            self._status("Voice input is idle.")
        else:
            self.label_status("Voice input is idle.")
            self._update_buttons()

    def key_pressed(self, *, key_down: bool, now: float | None = None) -> HoldAction:
        self._hold.hold_enabled = self.settings.windows_dictation_hold_to_talk
        action = self._hold.press(
            now=time.monotonic() if now is None else now,
            active=self.capture.active,
            key_down=key_down,
        )
        if action is HoldAction.START and not self.start_listening(from_key=key_down):
            self._hold.reset()
        elif action is HoldAction.STOP:
            self.finish_listening()
        return action

    def key_polled(self, *, key_down: bool, now: float | None = None) -> HoldAction:
        action = self._hold.poll(now=time.monotonic() if now is None else now, key_down=key_down)
        if action is HoldAction.RELEASE:
            self.finish_listening(released=True)
        return action

    def composer_changed(self) -> None:
        self._target.changed()

    def _insert(self, _event: wx.CommandEvent, *, at_selection: bool = False) -> None:
        result, expected = self._result, self._expected
        if (
            self._closed
            or self.capture.active
            or result is None
            or expected is None
            or result.route is not CaptureRoute.DRAFT
        ):
            return
        apply = self._target.insert_selection if at_selection else self._target.append
        if command_context_current(self) and apply(expected, result.text):
            self._result = None
            self._expected = None
            self._status(
                "Reviewed text inserted at original selection. Nothing sent."
                if at_selection
                else "Reviewed text added to draft. Nothing sent."
            )
        else:
            self._expected = None
            self._status("Conversation or draft changed. Copy reviewed text if needed.")
        self._update_buttons()

    def _scope(self) -> VoiceScope:
        index = self.voice_scope.GetSelection()
        return self._scopes[index] if 0 <= index < len(self._scopes) else VoiceScope()

    def _update_voice_scopes(self) -> None:
        previous = self._scope()
        labels = ["Default for agents"]
        scopes = [VoiceScope()]
        engine = self.current_engine().strip()
        if engine:
            try:
                scopes.append(VoiceScope("by_engine", engine))
            except ValueError:
                pass
            else:
                labels.append("AI connection: " + engine)
        scopes.append(VoiceScope("by_role", AGENT_ANSWER_ROLE))
        labels.append("Agent answer role (overrides connection)")
        scopes.append(VoiceScope("by_role", LOCAL_NARRATOR_ROLE))
        labels.append("Brief and recap narrator")
        self._scopes = scopes
        self.voice_scope.SetItems(labels)
        self.voice_scope.SetSelection(scopes.index(previous) if previous in scopes else 0)
        self._render_voice_choices()

    def _render_voice_choices(self) -> None:
        scope = self._scope()
        inherit = (
            "Automatic installed local voice"
            if scope.kind == "default"
            else "Inherit engine/default voice"
            if scope.kind == "by_role"
            else "Inherit default voice"
        )
        choice = voice_choice(self.settings.agent_local_voice_choices, scope)
        pair = (choice["engine"], choice["voice_id"]) if choice else None
        self.voice.SetItems([inherit, *self._voice_labels])
        self.voice.SetSelection(self._voices.index(pair) + 1 if pair in self._voices else 0)
        self.voice.SetHelpText(
            "The saved voice is not available in this list. Choose a replacement or inherit."
            if pair is not None and pair not in self._voices
            else "Choose an installed voice or remove this scope's override."
        )

    def _find_voices(self, _event: wx.CommandEvent | None = None) -> None:
        self._voices.clear()
        self._voice_labels.clear()
        try:
            for engine, rows in installed_agent_voices(self.settings).items():
                for row in rows:
                    if row.installed and row.id:
                        self._voices.append((engine, row.id))
                        self._voice_labels.append(f"{row.name} ({engine})")
        except Exception:  # noqa: BLE001
            self._voices.clear()
            self._voice_labels.clear()
        self._update_voice_scopes()

    def _select_voice(self, event: wx.CommandEvent) -> None:
        scope = self._scope()
        if scope.kind == "by_engine" and self.current_engine().strip() != scope.key:
            self._status("The AI connection changed. Review its voice selection again.")
            self._find_voices(event)
            return
        index = self.voice.GetSelection()
        choice: VoiceRef | None = None
        if 0 < index <= len(self._voices):
            engine, voice_id = self._voices[index - 1]
            try:
                available = installed_agent_voices(self.settings)
                still_installed = any(
                    row.installed and row.id == voice_id for row in available.get(engine, ())
                )
            except Exception:  # noqa: BLE001
                still_installed = False
            if not still_installed:
                self._status("That local voice is no longer available. Choose an installed voice.")
                self._find_voices(event)
                return
            choice = {"engine": engine, "voice_id": voice_id}
        elif index != 0:
            return
        value = set_voice_choice(self.settings.agent_local_voice_choices, scope, choice)
        if not self._set_pref("agent_local_voice_choices", value):
            self._find_voices(event)
        else:
            self._render_voice_choices()

    def deliver_reply(
        self,
        text: str,
        *,
        agent_engine: str,
        fallback_text: str = "",
        fallback_announce: Callable[[str], None] | None = None,
        role: str = AGENT_ANSWER_ROLE,
    ) -> bool:
        if not self._closed and not self.capture.active:
            return self.readback.deliver(
                text,
                self.settings,
                agent_engine=agent_engine,
                role=role,
                fallback_text=fallback_text,
                fallback_announce=fallback_announce,
            )
        return False

    def _destroyed(self, event: wx.WindowDestroyEvent) -> None:
        if event.GetEventObject() is self:
            self.close()
        event.Skip()

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            self._hold.reset()
            if self.release_send:
                self.release_send.clear()
            self.capture.cancel()
            self.readback.stop()
            self._target.close()
