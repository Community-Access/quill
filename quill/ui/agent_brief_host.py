"""On-demand real conversation summaries, with optional local WAV export."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from threading import Thread
from typing import Any

import wx

from quill.core.ai.agent_local_readback import choices_from
from quill.core.ai.agent_local_voice_runtime import installed_agent_voices, local_voice_renderer
from quill.core.ai.agent_recap_export import save_recap_wav
from quill.core.ai.agent_voice_brief import brief_models, recap_model
from quill.core.ai.agent_voice_reply import choose_local_voice
from quill.core.ai.chat_navigation import ChatMessage
from quill.stability.redaction import redact_known_secrets, redact_outbound_line
from quill.ui.ai_conversation_tools import read_message_as_text
from quill.ui.dialog_contract import show_modal_dialog


def private_summary(text: str) -> str:
    return redact_outbound_line(redact_known_secrets(text))


class AgentBriefActions:
    def __init__(self, view: Any, hooks: Any) -> None:
        self.view = view
        self.hooks = hooks
        self.since: datetime | None = None
        self._saving = False

    def brief(self) -> None:
        # This is the actual live model registry. Closed or archived windows
        # are not claimed to be included. No account or engine is queried.
        from quill.ui.native_agent_views import _models

        if self.view._voice.panel.capture.active:
            self.view._announce("Stop listening before requesting a brief.")
            return
        message = brief_models(_models(), redact=private_summary, since=self.since)
        self.since = datetime.now(UTC)
        voice = self.view._voice
        if not voice.deliver_reply(
            message, message, engine=self.engine(), fallback_announce=self.view._announce
        ):
            self.view._announce(message)

    def engine(self) -> str:
        window = self.view.window
        return str(
            getattr(getattr(window, "_hooks", None), "connection", "")
            or getattr(getattr(window, "_service", None), "connection_in_use", "")
            or ""
        )

    def recap(self) -> str:
        return recap_model(self.view.model, redact=private_summary)

    def review(self) -> None:
        read_message_as_text(self.view.window, ChatMessage(1, 1, "Local recap", self.recap()))

    def save(self) -> None:
        if self._saving:
            self.view._announce("A recap is already being saved.")
            return
        try:
            voices = installed_agent_voices(self.hooks.settings, require_playback=False)
            selected = choose_local_voice(
                choices_from(self.hooks.settings), voices, agent_engine=self.engine(), role="agent"
            )
        except Exception:  # noqa: BLE001
            selected = None
        if selected is None:
            self.view._announce(
                "Local WAV recap export requires an installed local voice. "
                "Review the text recap instead."
            )
            return
        renderer = local_voice_renderer(selected, self.hooks.settings)
        text = self.recap()
        # Review is explicit before a destination is chosen. The destination
        # is always a new local WAV; no existing file or cloud provider is used.
        read_message_as_text(self.view.window, ChatMessage(1, 1, "Local recap to save", text))
        dialog = wx.FileDialog(
            self.view.window,
            message="Save local agent recap to a new WAV file",
            wildcard="WAV audio (*.wav)|*.wav",
            style=wx.FD_SAVE,
        )
        try:
            if show_modal_dialog(dialog, "Save local agent recap") != wx.ID_OK:
                return
            destination = Path(dialog.GetPath())
        finally:
            dialog.Destroy()
        if not destination.suffix:
            destination = destination.with_suffix(".wav")
        if destination.exists() or destination.is_symlink():
            self.view._announce("That file already exists. Choose a new filename.")
            return

        def finished(message: str) -> None:
            self._saving = False
            if not self.view._closed:
                self.view._announce(message)

        def work() -> None:
            try:
                save_recap_wav(text, destination, voice=voice_id, synthesize=renderer)
            except Exception:  # noqa: BLE001
                wx.CallAfter(finished, "The local recap could not be saved. No file was replaced.")
            else:
                wx.CallAfter(finished, "Local audio recap saved.")

        voice_id = selected.voice_id
        self._saving = True
        self.view._announce("Saving local audio recap.")
        Thread(target=work, daemon=True, name="quill-agent-recap").start()


def install_brief_actions(view: Any, hooks: Any) -> AgentBriefActions:
    actions = AgentBriefActions(view, hooks)
    # Scoped menu entries remain keyboard reachable by F10. No new global
    # shortcut competes with the editor's reserved agent keys.
    for label, run in (
        ("Brief me: open agent conversations", actions.brief),
        ("Review this conversation recap...", actions.review),
        ("Save this recap as local WAV...", actions.save),
    ):
        item = view._view_menu.Append(wx.ID_ANY, label)
        view.window.Bind(wx.EVT_MENU, lambda _event, action=run: action(), item)
    return actions
