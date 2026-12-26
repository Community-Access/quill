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
from quill.core.ai.agent_voice_scope import VoiceScope, set_voice_choice, voice_choice
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute, ComposerTarget
from quill.core.ai.voice_commands import VoiceIntent
from quill.core.announce.service import AnnouncementService
from quill.core.dictation_owner import MicrophoneLock
from quill.core.transcription_settings import EditorDictationSettings
from quill.core.windows_dictation.hold import HoldAction, HoldToTalk
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_voice_layout import AgentVoiceScrollPanel
from quill.ui.dpi import dip
from quill.ui.read_only_text import add_reading_field, reading_field


class NativeComposerVoiceTarget:
    def __init__(
        self, composer: Callable[[], wx.TextCtrl | None], pending: Callable[[], object | None]
    ) -> None:
        self.composer = composer
        self.pending = pending
        self._revision = 0
        self._control: wx.TextCtrl | None = None
        self._snapshot: tuple[str, tuple[int, int]] | None = None
        self._empty = object()

    def changed(self) -> None:
        self._revision += 1

    def _on_text(self, event: wx.CommandEvent) -> None:
        self.changed()
        event.Skip()

    def target(self) -> ComposerTarget:
        control = self.composer()
        if control is not self._control:
            self.close()
            self._control = control
            self.changed()
            if control is not None:
                control.Bind(wx.EVT_TEXT, self._on_text)
        snapshot = (control.GetValue(), control.GetSelection()) if control is not None else None
        if snapshot != self._snapshot:
            self._snapshot = snapshot
            self.changed()
        return ComposerTarget(
            control if control is not None else self._empty, self._revision, self.pending()
        )

    def append(self, expected: ComposerTarget, text: str) -> bool:
        if not expected.same_as(self.target()) or expected.pending_approval is not None:
            return False
        control = self._control
        if control is None or not control.IsEditable() or not control.IsEnabled():
            return False
        value = control.GetValue()
        selection = control.GetSelection()
        control.SetInsertionPointEnd()
        control.WriteText(("\n" if value and not value.endswith("\n") else "") + text)
        control.SetSelection(*selection)
        self.changed()
        return True

    def close(self) -> None:
        previous, self._control = self._control, None
        if previous is not None:
            try:
                previous.Unbind(wx.EVT_TEXT, handler=self._on_text)
            except RuntimeError:
                pass
        self._snapshot = None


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
            "or switch looks. It never sends, steers, undoes or grants an approval."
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
            "Provisional text is never inserted. Copy or explicitly append final review."
        )
        add_reading_field(root, self.review, border=pad)
        self.insert = wx.Button(self, label="Append reviewed text to draft")
        self.insert.SetHelpText("Append only if the original composer and draft are unchanged.")
        root.Add(self.insert, 0, wx.ALL, pad)
        voice_row = wx.BoxSizer(wx.VERTICAL)
        self.refresh = wx.Button(self, label="Find installed voices")
        self.refresh.SetHelpText("List installed system voices only, without downloading anything.")
        self.voice_scope = wx.Choice(self, choices=["Default for agents"])
        self.voice_scope.SetSelection(0)
        set_accessible_name(self.voice_scope, "Agent voice preference scope")
        self.voice_scope.SetHelpText(
            "Choose default, current AI connection, or the agent answer role. "
            "A role override takes precedence over a connection, then default."
        )
        self.voice = wx.Choice(self, choices=["Automatic installed local voice"])
        self.voice.SetSelection(0)
        set_accessible_name(self.voice, "Installed local agent voice for selected scope")
        self.voice.SetHelpText("Choose an installed voice or remove this scope's override.")
        self.stop_reply = wx.Button(self, label="Stop readback")
        self.stop_reply.SetHelpText("Stop this agent's local playback.")
        for item in (self.refresh, self.voice_scope, self.voice, self.stop_reply):
            voice_row.Add(item, 0, wx.ALL | wx.EXPAND, pad)
        root.Add(voice_row, 0, wx.EXPAND)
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
        self.my_commands.Bind(wx.EVT_BUTTON, self._edit_voice_commands)
        self.input_enabled.Bind(wx.EVT_CHECKBOX, self._input)
        self.output_enabled.Bind(wx.EVT_CHECKBOX, self._output)
        self.start.Bind(wx.EVT_BUTTON, lambda _: self.on_manual_start())
        self.stop.Bind(wx.EVT_BUTTON, lambda _: self.on_manual_finish())
        self.cancel.Bind(wx.EVT_BUTTON, lambda _: self.on_manual_cancel())
        self.insert.Bind(wx.EVT_BUTTON, self._insert)
        self.refresh.Bind(wx.EVT_BUTTON, self._find_voices)
        self.voice.Bind(wx.EVT_CHOICE, self._select_voice)
        self.voice_scope.Bind(wx.EVT_CHOICE, lambda _event: self._render_voice_choices())
        self.stop_reply.Bind(wx.EVT_BUTTON, lambda _: self.on_manual_stop_reply())
        self.Bind(wx.EVT_WINDOW_DESTROY, self._destroyed)
        self._update_buttons()

    def _edit_voice_commands(self, _event: wx.CommandEvent) -> None:
        if not self.capture.active:
            from quill.ui.agent_voice_alias_dialog import edit_voice_commands

            edit_voice_commands(self, self.settings, save=self._save, announce=self._announce)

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
            if self.continuous_result(result, unchanged):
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
            if self.release_send is not None and self.release_send.submit(result):
                self._expected = self._result = None
                self._status("Text request sent on key release.")
                return
            if result.route is not CaptureRoute.DRAFT:
                self._result = CaptureResult(CaptureRoute.REVIEW, result.text)
            self._status("Voice review ready. Check the draft or status; no automatic retry.")
            return
        update = self._prior_review.finish(self._target.target(), result)
        if update is not None:
            self._apply_review_update(update)
            return
        if (
            result.route is CaptureRoute.COMMAND
            and result.intent is not None
            and self._expected is not None
            and self._expected.pending_approval is None
            and self._expected.same_as(self._target.target())
            and self.command(result.intent)
        ):
            self._result = None
            self._expected = None
            self.label_status("Local voice command completed. Nothing sent.")
            self._update_buttons()
            return
        self._status("Voice review ready. Append unchanged draft or copy the text.")

    def _apply_review_update(self, update: VoiceReviewUpdate, *, notify: bool = True) -> None:
        self._result, self._expected = update.result, update.expected
        self.review.ChangeValue(update.result.text if update.result is not None else "")
        if notify:
            if update.command is not None and self.command(update.command):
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
        update = self._prior_review.cancel(self._target.target())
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
        self.insert.Enable(
            not active
            and self._result is not None
            and self._expected is not None
            and self._result.route is CaptureRoute.DRAFT
            and self._expected.pending_approval is None
        )

    def start_listening(
        self,
        *,
        silence_seconds: float | None = None,
        on_silence: Callable[[], None] | None = None,
        from_key: bool = False,
    ) -> bool:
        if self._closed or self.capture.active or not self.settings.agent_voice_input_enabled:
            return False
        if self._target.composer() is None:
            self._status("No native composer is available.")
            return False
        expected = self._target.target()
        if expected.pending_approval is not None:
            self._status("Answer the waiting question before starting voice input.")
            return False
        self.readback.stop()
        if not self.readback.ready_to_listen():
            self._status("Playback is still stopping. Start listening again when it is quiet.")
            return False
        self._release_capture = bool(
            from_key and self._result is None and self.release_send and self.release_send.arm()
        )
        self._prior_review.begin(
            expected,
            self._expected,
            self._result,
            enabled=self.settings.agent_voice_review_corrections
            and self.command_mode.GetValue()
            and on_silence is None
            and not self._release_capture,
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

    def _insert(self, _event: wx.CommandEvent) -> None:
        result, expected = self._result, self._expected
        if result is None or expected is None or result.route is not CaptureRoute.DRAFT:
            return
        if self._target.append(expected, result.text):
            self._result = None
            self._expected = None
            self._status("Reviewed text added to draft. Nothing sent.")
        else:
            self._expected = None
            self._status("The draft or question changed. Copy reviewed text if needed.")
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
        scopes.append(VoiceScope("by_role", "agent"))
        labels.append("Agent answer role (overrides connection)")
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
    ) -> None:
        if not self._closed and not self.capture.active:
            self.readback.deliver(
                text,
                self.settings,
                agent_engine=agent_engine,
                role="agent",
                fallback_text=fallback_text,
                fallback_announce=fallback_announce,
            )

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
