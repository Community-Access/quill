"""Actual existing native text conversation with no inherited task authority."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx
from quill.ui.hosted_ai_chat import AiChatFrame

from quill.core.ai.fork_text_draft import ForkConnection, ForkTextService, new_fork_conversation


class ForkDraftFrame(AiChatFrame):
    """Nothing is sent by constructing this new unsaved editable conversation."""

    def __init__(
        self,
        parent: wx.Window,
        service: Any,
        choice: ForkConnection,
        draft: str,
        *,
        consent: Callable[[], bool],
        announce: Callable[[str], None],
    ) -> None:
        self._fork_service = ForkTextService(service, choice, consent)
        super().__init__(
            parent,
            self._fork_service,
            announce=announce,
            conversation=new_fork_conversation(choice),
            # Deliberately no context, old history, tools, store, voice or first_message.
        )
        self.SetTitle("Forked AI Conversation")
        self.message_box.ChangeValue(draft)
        self.message_box.SetInsertionPointEnd()

    def _more_buttons(self, panel: wx.Window) -> list[wx.Button]:
        # No links to open, aside, second opinion, document tools or old saved sessions.
        return []

    def _send(self, *, local_commands: bool = True, continuous: bool = False) -> None:
        # The existing text-only route bypasses local setup and slash commands.
        # This frame has no dictation/continuous host: only the ordinary Send invokes it.
        super()._send(local_commands=False, continuous=True)

    def _on_closing(self, event: Any) -> None:
        self._fork_service.cancel_pending()
        super()._on_closing(event)

    def _start_over(self) -> None:
        self._fork_service.cancel_pending()
        super()._start_over()
