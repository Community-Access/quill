"""Real Full/Lite native voice hooks, preserving existing speech fallback and draft."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import wx

from quill.core.ai.agent_voice_scope import (
    AGENT_ANSWER_ROLE,
    LOCAL_NARRATOR_ROLE,
    deliver_narration,
)
from quill.core.ai.agent_voice_turns import automatic_voice_released
from quill.core.announce.adapters import BrailleSink
from quill.core.announce.service import AnnouncementService
from quill.core.dictation_owner import microphone_holder
from quill.core.lite.settings import Settings as LiteSettings
from quill.core.settings import Settings, save_settings
from quill.core.sound_events import SoundEvent
from quill.core.transcription_settings import EditorDictationSettings
from quill.core.windows_dictation.hold import HoldAction
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_voice_controls import AgentVoiceControls
from quill.ui.agent_voice_layout import reveal_voice_panel
from quill.ui.agent_voice_privacy import VoicePresentationLease
from quill.ui.dpi import dip


@dataclass(frozen=True)
class AgentVoiceHooks:
    settings: EditorDictationSettings
    save: Callable[[], None]
    announcements: AnnouncementService
    app: str
    listening_cue: Callable[[bool], None] = lambda _: None
    current_sound_available: Callable[[], bool] = lambda: False
    owner: Any = None


def voice_hooks_for(editor: Any) -> AgentVoiceHooks | None:
    get_host = getattr(editor, "_ai_host", None)
    if not callable(get_host):
        return None
    host = get_host()
    settings = getattr(host, "settings", None)

    def listening_cue(active: bool) -> None:
        if getattr(settings, "agent_signal_mode", "inherit") in ("speech", "silent"):
            return
        cue = getattr(editor, "_dictation_cue", None)
        available = getattr(editor, "_dictation_has_cue", None)
        event = SoundEvent.WINDOWS_DICTATION_ON if active else SoundEvent.WINDOWS_DICTATION_OFF
        if callable(cue) and callable(available) and available(event):
            cue(event)

    def current_sound_available() -> bool:
        from quill.core.ai import agent_cues

        has = getattr(editor, "_dictation_has_cue", None)
        return bool(callable(has) and has(agent_cues.clip_for(agent_cues.TASK_DONE)))

    if isinstance(settings, Settings):
        make = getattr(editor, "_announce_service", None)
        service = make() if callable(make) else None
        if not isinstance(service, AnnouncementService):
            return None

        def save() -> None:
            if host.settings is not settings:
                raise OSError("The active settings object changed.")
            save_settings(settings)

        return AgentVoiceHooks(
            settings, save, service, "quill", listening_cue, current_sound_available, owner=host
        )
    if isinstance(settings, LiteSettings):
        voice = getattr(host, "voice", None)
        braille = getattr(voice, "braille", None)
        save_lite = getattr(host, "save_settings", None)
        if not callable(braille) or not callable(save_lite):
            return None

        def mirror(text: str) -> str:
            braille(text)
            return ""

        def save() -> None:
            if host.settings is not settings or not save_lite():
                raise OSError("QUILL Lite settings could not be saved.")

        return AgentVoiceHooks(
            settings,
            save,
            AnnouncementService([BrailleSink(mirror)]),
            "lite",
            listening_cue,
            current_sound_available,
            owner=host,
        )
    return None


class AgentVoiceBinding:
    def __init__(
        self,
        window: wx.Frame,
        parent: wx.Window,
        sizer: wx.Sizer,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        pending: Callable[[], object | None],
        hooks: AgentVoiceHooks,
        announce: Callable[[str], None],
        key_available: Callable[[], bool],
    ) -> None:
        self.window = window
        self.parent = parent
        self.sizer = sizer
        self.composer = composer
        self.pending = pending
        self.hooks = hooks
        self._announce = announce
        self.key_available = key_available
        self.closed = False
        self.continuous: Any = None
        self._blocked_key_down = False
        self.panel = AgentVoiceControls(
            parent,
            composer=composer,
            pending=pending,
            settings=hooks.settings,
            save_settings=hooks.save,
            announcements=hooks.announcements,
            announce=announce,
            app=hooks.app,
        )
        self.panel.capture.on_listening = hooks.listening_cue
        self.panel.current_engine = lambda: str(
            getattr(getattr(window, "_hooks", None), "connection", "")
            or getattr(getattr(window, "_service", None), "connection_in_use", "")
            or ""
        )
        sizer.Add(self.panel, 1, wx.EXPAND | wx.ALL, dip(parent, 4))
        sizer.Show(self.panel, False)
        self.timer = wx.Timer(window)
        window.Bind(wx.EVT_TIMER, self._poll, self.timer)
        window.Bind(wx.EVT_ACTIVATE, self._activate)
        self._attach_output_privacy()

    def _attach_output_privacy(self) -> None:
        hooks = self.hooks
        settings, owner, window = hooks.settings, hooks.owner, self.window
        service = hooks.announcements

        def current() -> bool:
            return (
                not self.closed
                and self.window is window
                and self.hooks is hooks
                and hooks.announcements is service
                and self.panel.settings is settings
                and (owner is None or getattr(owner, "settings", None) is settings)
            )

        self._output_privacy = VoicePresentationLease(
            service,
            window=window,
            owner=owner,
            current=current,
            stop=self._stop_output_for_presentation,
        )
        self.panel.readback.output_allowed = lambda: not self.output_held()

    def _stop_output_for_presentation(self) -> None:
        conversation = getattr(self, "continuous", None)
        if conversation is not None:
            conversation.stop()
        if self.panel.capture.active:
            self.panel.cancel_listening(notify=False)
        self.panel.readback.stop()

    def output_held(self) -> bool:
        return self._output_privacy.hold_reply()

    def toggle_panel(self) -> None:
        if self.closed:
            return
        if self.panel.IsShown():
            if self.continuous is not None:
                self.continuous.stop()
            if self.panel.capture.active:
                self.panel.cancel_listening()
            self.sizer.Show(self.panel, False)
            self.parent.Layout()
            if (composer := self.composer()) is not None:
                composer.SetFocus()
        else:
            self.panel.sync_preferences()
            self.sizer.Show(self.panel, True)
            reveal_voice_panel(self.window, self.parent)
            self.panel.input_enabled.SetFocus()

    def handle_key(self, event: wx.KeyEvent) -> bool:
        if (
            not self.closed
            and event.GetKeyCode() == wx.WXK_F1
            and not event.HasAnyModifiers()
            and self.panel.IsShown()
        ):
            focus = wx.Window.FindFocus()
            if focus and (focus is self.panel or self.panel.IsDescendant(focus)):
                self._announce(focus.GetHelpText() or self.panel.GetHelpText())
                return True
        conversation = getattr(self, "continuous", None)
        if (
            conversation is not None
            and conversation.active
            and not self.closed
            and self.key_available()
            and event.GetKeyCode() == wx.WXK_F9
            and event.ControlDown()
            and not event.AltDown()
            and not event.ShiftDown()
        ):
            if not self._blocked_key_down:
                self._blocked_key_down = True
                conversation.key()
            if not self.timer.IsRunning():
                self.timer.Start(50)
            return True
        if (
            self.closed
            or not self.key_available()
            or not self.hooks.settings.agent_voice_input_enabled
            or wx.Window.FindFocus() is not self.composer()
            or event.GetKeyCode() != wx.WXK_F9
            or not event.ControlDown()
            or event.AltDown()
            or event.ShiftDown()
        ):
            return False
        if self.pending() is not None and not self.panel.command_mode.GetValue():
            if not self._blocked_key_down:
                self._blocked_key_down = True
                self._announce("Enable local command mode to read the waiting question.")
            if not self.timer.IsRunning():
                self.timer.Start(50)
            return True
        if not self.panel.IsShown():
            self.sizer.Show(self.panel, True)
            reveal_voice_panel(self.window, self.parent)
        self.panel.key_pressed(key_down=True)
        if not self.timer.IsRunning():
            self.timer.Start(50)
        return True

    def _poll(self, _event: wx.TimerEvent) -> None:
        if self._blocked_key_down:
            if not wx.GetKeyState(wx.WXK_F9):
                self._blocked_key_down = False
                self.timer.Stop()
            return
        action = self.panel.key_polled(key_down=wx.GetKeyState(wx.WXK_F9))
        if action in (HoldAction.DONE, HoldAction.RELEASE):
            self.timer.Stop()

    def _activate(self, event: wx.ActivateEvent) -> None:
        if not event.GetActive() and not self.closed:
            self.timer.Stop()
            self._blocked_key_down = False
            if self.continuous is not None:
                self.continuous.stop()
            if self.panel.capture.active:
                self.panel.cancel_listening(notify=False)
            self.panel.readback.stop()
        event.Skip()

    def pending_changed(self) -> None:
        conversation = getattr(self, "continuous", None)
        if conversation is not None:
            conversation.changed()
        expected = getattr(self.panel, "_expected", None)
        if (
            not self.closed
            and self.panel.capture.active
            and self.pending() is not (expected.pending_approval if expected is not None else None)
        ):
            self.panel.cancel_listening(notify=False)

    def composer_changed(self) -> None:
        if not self.closed:
            if self.continuous is not None:
                self.continuous.composer_changed()
            self.panel.composer_changed()

    def deliver_reply(
        self,
        text: str,
        fallback_text: str,
        *,
        engine: str,
        fallback_announce: Callable[[str], None],
        role: str = AGENT_ANSWER_ROLE,
    ) -> bool:
        if self.output_held():
            return True
        if role not in (AGENT_ANSWER_ROLE, LOCAL_NARRATOR_ROLE):
            return False
        conversation = getattr(self, "continuous", None)
        if conversation is not None and conversation.active:
            handled = conversation.reply(text) if role == AGENT_ANSWER_ROLE else False
            return self.output_held() or handled
        if (
            self.closed
            or not self.hooks.settings.agent_voice_output_enabled
            or not text.strip()
            or not self.window.IsActive()
        ):
            return False
        if self.panel.capture.active:
            return role == AGENT_ANSWER_ROLE
        try:
            if microphone_holder() is not None:
                return False
        except Exception:  # noqa: BLE001
            return False
        if role == LOCAL_NARRATOR_ROLE:
            handled = deliver_narration(
                lambda fallback: self.panel.deliver_reply(
                    text,
                    agent_engine=engine,
                    fallback_text=fallback_text,
                    fallback_announce=fallback,
                    role=LOCAL_NARRATOR_ROLE,
                ),
                fallback_announce,
            )
            return self.output_held() or handled
        self.panel.deliver_reply(
            text,
            agent_engine=engine,
            fallback_text=fallback_text,
            fallback_announce=fallback_announce,
        )
        self.output_held()
        return True

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self._output_privacy.close()
            if self.continuous is not None:
                self.continuous.stop()
            self.timer.Stop()
            self.panel.close()


class AgentVoiceViewsMixin:
    _voice: AgentVoiceBinding | None
    window: Any
    _parent: Any
    _sizer: Any
    _composer: Callable[[], Any]
    model: Any
    _announce: Callable[[str], None]
    _chord_for: Callable[[str], str] | None
    _view_menu: Any

    def _voice_key_available(self) -> bool:
        return bool(self._available_key(self._chord_for, "Ctrl+F9"))

    def attach_voice(
        self,
        hooks: AgentVoiceHooks | None,
        *,
        continuous_send: Callable[[], bool] | None = None,
        stop_task: Callable[[], None] | None = None,
    ) -> None:
        if hooks is None or self._voice is not None:
            return
        if not automatic_voice_released():
            continuous_send = None
        from quill.core.ai.conversation_model import RecordState

        self._voice = AgentVoiceBinding(
            self.window,
            self._parent,
            self._sizer,
            composer=self._composer,
            pending=lambda: next(
                (row for row in self.model.records if row.state is RecordState.PENDING), None
            ),
            hooks=hooks,
            announce=self._announce,
            key_available=self._voice_key_available,
        )
        from quill.core.ai.agent_window_menu import VOICE_CONTROLS

        item = self._view_menu.Append(wx.ID_ANY, VOICE_CONTROLS)
        binding = self._voice
        self.window.Bind(wx.EVT_MENU, lambda _event: binding.toggle_panel(), item)
        from quill.ui.agent_learning_host import install_learning_actions

        install_learning_actions(self, hooks)
        from quill.ui.agent_brief_host import install_brief_actions

        actions = install_brief_actions(self, hooks)
        from quill.ui.agent_voice_command_host import command_aliases, dispatch_local_command

        def command_context() -> tuple[object, ...]:
            # Keep the objects alive with their identity keys so a recycled
            # id cannot make an old review appear to belong to a new turn.
            owner = hooks.owner
            settings = getattr(owner, "settings", hooks.settings)
            model = self.model
            runner = getattr(self.window, "_runner", None)
            return (
                id(self._voice),
                self._voice,
                id(owner),
                owner,
                id(settings),
                settings,
                id(model),
                model,
                model.turns[-1].number if model.turns else 0,
                id(runner),
                runner,
            )

        binding.panel.command_context = command_context
        binding.panel.alias_commands = lambda: command_aliases(
            self, stop_task=stop_task is not None, continuous=continuous_send is not None
        )
        binding.panel.command = lambda intent: dispatch_local_command(
            self,
            intent,
            brief=actions.brief,
            stop_task=stop_task,
            expected_pending=binding.panel._expected.pending_approval
            if binding.panel._expected
            else None,
        )
        if continuous_send is not None:
            from quill.ui.agent_voice_conversation_host import install_voice_conversation

            install_voice_conversation(self, binding, continuous_send)

    def deliver_local_reply(
        self,
        text: str,
        fallback_text: str,
        *,
        engine: str,
        fallback_announce: Callable[[str], None],
    ) -> bool:
        return self._voice is not None and self._voice.deliver_reply(
            text, fallback_text, engine=engine, fallback_announce=fallback_announce
        )

    def composer_changed(self) -> None:
        if self._voice is not None:
            self._voice.composer_changed()


def notify_composer_changed(views: Any) -> None:
    changed = getattr(views, "composer_changed", None)
    if callable(changed):
        changed()


def deliver_native_reply(
    views: Any,
    text: str,
    fallback_text: str,
    *,
    engine: str,
    fallback_announce: Callable[[str], None],
    window: Any = None,
) -> bool:
    if native_voice_output_held(views, window):
        return True
    deliver = getattr(views, "deliver_local_reply", None)
    # Only the native adapter's explicit True means it handled the reply.
    # Unknown adapter objects must not silence the ordinary announcement.
    handled = callable(deliver) and (
        deliver(text, fallback_text, engine=engine, fallback_announce=fallback_announce) is True
    )
    return native_voice_output_held(views, window) or handled


def native_voice_output_held(views: Any, window: Any = None) -> bool:
    binding = getattr(views, "_voice", None)
    if isinstance(binding, AgentVoiceBinding) and binding.output_held():
        return True
    # An explicitly protected window without a native binding must not fall
    # through to a raw external announcement callback.
    return presenting(window if window is not None else getattr(views, "window", None))


def _conversation_store(host: Any) -> Path | None:
    """The editor's ``ai-sessions`` folder: QUILL's is the one Ask Quill writes."""
    from quill.core.ai.sessions import SESSIONS_FOLDER

    data_dir = getattr(host._ai_host(), "data_dir", None)
    return Path(data_dir) / SESSIONS_FOLDER if data_dir else None


def _talk_to_it(frame: Any, host: Any) -> None:
    """Dictation in the message box, on the Talking to AI profile (dict.md 3.2)."""
    frame._setup_recordings = getattr(host, "cmd_cloud_transcription_setup", None)
    if not callable(getattr(host, "cmd_dictation_into", None)):
        return
    from quill.ui.windows_dictation_tools import bind_field_dictation

    box = frame.message_box
    if automatic_voice_released():
        box._quill_dictation_profile = "ai"  # type: ignore[attr-defined]
        box._quill_dictation_after_phrase = frame.send_dictated  # type: ignore[attr-defined]
        mute = getattr(host, "_dictation_mute_for_reply", None)
        if callable(mute):
            frame.on_reply = lambda text: mute(text, box)
    bind_field_dictation(frame, [box], host)


def speak_task_outcome(window: Any, outcome: Any, said: str, paused: bool) -> None:
    """Mirror the normal outcome path; errors, limits and silence stay unchanged."""
    views = getattr(window, "_views", None)
    if said and native_voice_output_held(views, window):
        return
    if (
        outcome.error
        or paused
        or not said
        or not deliver_native_reply(
            views,
            window._turn_reply,
            said,
            engine=window._hooks.connection,
            fallback_announce=window._tell,
            window=window,
        )
    ):
        window._tell(said)


def speak_hosted_reply(window: Any, text: str, spoken: str) -> None:
    """Guard both the hosted callback and the ordinary fallback before output."""
    views = getattr(window, "_views", None)
    if native_voice_output_held(views, window):
        return
    if window.on_reply is not None:
        window.on_reply(spoken)
    if not deliver_native_reply(
        views,
        text,
        spoken,
        engine=str(getattr(window._service, "connection_in_use", "") or ""),
        fallback_announce=window._announce,
        window=window,
    ):
        window._announce(spoken)
