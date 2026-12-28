"""Session-only send-on-release, registered only on the proven text-only route."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.agent_release_send import ReleaseSend, ReleaseTarget
from quill.core.ai.agent_voice_turns import automatic_voice_released
from quill.core.ai.agent_window_menu import RELEASE_SEND
from quill.core.ai.conversation_model import SessionState
from quill.core.dictation_owner import microphone_holder
from quill.ui.dialog_contract import show_modal_dialog


class NativeReleaseSend:
    def __init__(self, view: Any, binding: Any, send: Callable[[], bool]) -> None:
        self.view = view
        self.binding = binding
        self.panel = binding.panel
        self.policy = ReleaseSend(current=self.current, submit_text=self.submit)
        self.send = send
        self.item = None
        if not automatic_voice_released():
            return
        self.panel.release_send = self.policy
        self.item = view._view_menu.AppendCheckItem(wx.ID_ANY, RELEASE_SEND)
        view.window.Bind(wx.EVT_MENU, self.choose, self.item)

    def reset_if_changed(self) -> None:
        if self.policy.enabled and not self.policy.enabled_for(self.view.model):
            self.policy.disable()
            if self.item is not None:
                self.item.Check(False)

    def current(self) -> ReleaseTarget | None:
        """Both arming and completing require exactly the native idle text chat."""
        if not automatic_voice_released():
            return None
        self.reset_if_changed()
        window = self.view.window
        composer = self.binding.composer()
        service = getattr(window, "_service", None)
        continuous = getattr(self.binding, "continuous", None)
        if (
            self.binding.closed
            or not window.IsActive()
            or composer is None
            or wx.Window.FindFocus() is not composer
            or not composer.IsEditable()
            or not composer.IsEnabled()
            or composer.GetValue()
            or service is None
            or getattr(getattr(window, "_conversation", None), "model", None) is not self.view.model
            or window._busy
            or self.view.model.session.state not in (SessionState.IDLE, SessionState.DONE)
            or self.binding.pending() is not None
            or self.panel.capture.active
            or not self.panel.settings.agent_voice_input_enabled
            or not self.panel.settings.windows_dictation_hold_to_talk
            or (continuous is not None and continuous.active)
        ):
            return None
        try:
            if microphone_holder() is not None:
                return None
        except Exception:  # noqa: BLE001
            return None
        return ReleaseTarget(
            self.view.model,
            self.panel._target.target(),
            service,
            str(getattr(service, "connection_in_use", "") or ""),
        )

    def submit(self, text: str) -> bool:
        # Existing native composer and explicit ordinary text send route.
        # If submission is rejected, leave the text in the draft.
        return automatic_voice_released() and self.panel.append_continuous(text) and self.send()

    def choose(self, _event: wx.CommandEvent) -> None:
        if self.item is None or not automatic_voice_released():
            self.policy.disable()
            return
        self.reset_if_changed()
        if self.policy.enabled:
            self.policy.disable()
            self.item.Check(False)
            self.panel._status("Send on release is off. Review voice input normally.")
            return
        if (
            not self.panel.settings.agent_voice_input_enabled
            or not self.panel.settings.windows_dictation_hold_to_talk
            or not self.binding.key_available()
            or self.panel.capture.active
            or getattr(self.binding.continuous, "active", False)
        ):
            self.item.Check(False)
            self.panel._status(
                "Enable local voice input and hold-to-talk first, "
                "and finish any open voice session."
            )
            return
        consented_model = self.view.model
        dialog = wx.MessageDialog(
            self.view.window,
            "For this text-only window, hold Ctrl+F9 and release it to send ordinary "
            "recognized text as an AI request when the draft is empty and unchanged. "
            "Configured document context may accompany the text, but microphone "
            "audio stays on this computer. Brief taps, buttons and commands remain "
            "review-only. No voice approval or task/tool action can run. "
            "This setting is off in new conversations. Enable it here?",
            "Send ordinary text on release",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        dialog.SetHelpText("Enable automatic ordinary text-only requests for this window only.")
        try:
            accepted = show_modal_dialog(dialog, "Send ordinary text on release") == wx.ID_YES
        finally:
            dialog.Destroy()
        accepted = (
            accepted
            and automatic_voice_released()
            and not self.binding.closed
            and self.view.model is consented_model
        )
        self.item.Check(accepted)
        if accepted:
            self.policy.enable(consented_model)
            self.panel._status("Send on release is enabled for this text-only window.")


def install_release_send(view: Any, binding: Any, send: Callable[[], bool]) -> None:
    if automatic_voice_released():
        binding.release_send_host = NativeReleaseSend(view, binding, send)
