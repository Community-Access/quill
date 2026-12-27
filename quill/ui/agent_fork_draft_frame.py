"""Actual existing native text conversation with no inherited task authority."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai import agent_release_scope
from quill.core.ai.fork_comparison import ForkLineage
from quill.core.ai.fork_text_draft import ForkConnection, ForkTextService, new_fork_conversation
from quill.ui.hosted_ai_chat import AiChatFrame
from quill.ui.live_fork_comparison import LiveForkSource, review_related_fork
from quill.ui.project_task_layout import ProjectTaskPanel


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
        source: LiveForkSource | None = None,
    ) -> None:
        if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
            raise ValueError("External agent forks are not released.")
        conversation = new_fork_conversation(choice)
        self._fork_source = source
        self._relay_route = service
        self._relay_choice = choice
        self._relay_consent = consent
        self._comparison_model = conversation.model
        self._lineage = (
            ForkLineage.bind_fresh(source.reviewed, conversation.model) if source else None
        )
        self._compare_button: wx.Button | None = None
        self._fork_service = ForkTextService(service, choice, consent)
        super().__init__(
            parent,
            self._fork_service,
            announce=announce,
            conversation=conversation,
            # Deliberately no context, old history, tools, store, voice or first_message.
        )
        self.SetTitle("Forked AI Conversation")
        self.message_box.ChangeValue(draft)
        self.message_box.SetInsertionPointEnd()

    def _chat_panel(self) -> wx.Panel:
        # The longer action set and all original reader/composer controls share
        # the project's real native focus-scrolling viewport.
        return ProjectTaskPanel(self)

    def _fit_chat_panel(self, panel: wx.Panel) -> None:
        from quill.ui.dpi import fit_to_work_area
        from quill.ui.read_only_text import size_window_for_reading

        if not isinstance(panel, ProjectTaskPanel):
            raise TypeError("Fork conversation requires its native scrollable panel.")
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(outer)
        panel.InvalidateBestSize()
        self.InvalidateBestSize()
        # Unlike the project task's separate transcript sizing, retain the
        # hosted reader's original ten-line minimum and its native selection.
        size_window_for_reading(self)
        fit_to_work_area(self)
        self.Layout()
        panel.enable_scrolling()

    def _button_rows(self, panel: wx.Window, sizer: wx.Sizer, first: list[wx.Button]) -> None:
        if self._lineage is None:
            super()._button_rows(panel, sizer, first)
            return
        from quill.ui.hosted_ai_dialogs import _PAD, _close_row

        more = self._more_buttons(panel)
        # At 150/200 percent, the five inherited actions no longer fit on one
        # row. Split them in their existing tab order; their labels and native
        # controls stay intact. The two long comparison/relay labels also need
        # separate, expandable rows at 200 percent. Close stays last beside
        # the independent comparison.
        for buttons in (first[:3], first[3:], more[:1], more[1:-1]):
            if not buttons:
                continue
            row = wx.BoxSizer(wx.HORIZONTAL)
            if len(buttons) == 1:
                # Give the long native button the whole available width rather
                # than a fixed minimum beside another long action.
                row.Add(buttons[0], 1, wx.EXPAND)
            else:
                row.AddStretchSpacer(1)
                for button in buttons:
                    row.Add(button, 0, wx.RIGHT, _PAD)
            sizer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        _close_row(self, sizer, more[-1])

    def _more_buttons(self, panel: wx.Window) -> list[wx.Button]:
        # No links, aside, second opinion, document tools or old saved sessions.
        if self._lineage is None:
            return []
        button = self._compare_button = wx.Button(panel, label="Compare Source and Fork...")
        button.SetHelpText(
            "Read the redacted original selected answer and first actual fork reply "
            "if the exact reviewed context and owner are still current. This is not "
            "a same-task benchmark. Nothing is sent or applied."
        )
        button.Bind(wx.EVT_BUTTON, lambda _event: self._compare_related())
        relay = wx.Button(panel, label="Send Last Answer to Another Agent...")
        relay.SetHelpText(
            "Opens a separate reviewed text relay with at most two more AI requests. "
            "Each must be reviewed and explicitly sent. Nothing is sent by opening."
        )
        relay.Bind(wx.EVT_BUTTON, lambda _event: self._open_relay())
        comparison = wx.Button(panel, label="Compare T&wo Independent Fork Replies...")
        comparison.SetHelpText(
            "Choose another completed fresh fork with the same reviewed source and exact "
            "first message, using a different named text AI. Reads only. Nothing is sent."
        )
        comparison.Bind(wx.EVT_BUTTON, lambda _event: self._compare_independent())
        return [button, relay, comparison]

    def _compare_independent(self) -> None:
        if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
            return
        from quill.core.ai.chat_navigation import ChatMessage
        from quill.ui.ai_conversation_tools import read_message_as_text
        from quill.ui.independent_fork_review import compare_live_forks

        compare_live_forks(
            self,
            announce=self._announce,
            show=lambda text: read_message_as_text(
                self, ChatMessage(1, 1, "Independent fork replies", text)
            ),
        )

    def _open_relay(self) -> None:
        if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
            return
        from quill.ui.agent_text_relay_dialog import open_text_relay

        open_text_relay(
            self, self._relay_route, self._relay_choice, self._relay_consent, self._announce
        )

    def _compare_related(self) -> None:
        if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
            return
        from quill.core.ai.chat_navigation import ChatMessage
        from quill.ui.ai_conversation_tools import read_message_as_text
        from quill.ui.external_change_timer import modal_window_open

        if modal_window_open(self):
            self._announce("Dismiss the active dialog before comparing the fork.")
            return

        review_related_fork(
            self,
            self._fork_source,
            self._lineage,
            self._comparison_model,
            announce=self._announce,
            show=lambda text: read_message_as_text(
                self, ChatMessage(1, 1, "Related source and fork answers", text)
            ),
        )

    def _send(self, *, local_commands: bool = True, continuous: bool = False) -> None:
        # The existing text-only route bypasses local setup and slash commands.
        # This frame has no dictation/continuous host: only the ordinary Send invokes it.
        if not continuous and agent_release_scope.released(
            agent_release_scope.PreviewFeature.TEXT_EXCHANGE
        ):
            super()._send(local_commands=False, local_setup=False)

    def _on_closing(self, event: Any) -> None:
        self._fork_service.cancel_pending()
        super()._on_closing(event)

    def _start_over(self) -> None:
        self._fork_service.cancel_pending()
        super()._start_over()
        self._lineage = None
        self._fork_source = None
        self._comparison_model = self._conversation.model
        if self._compare_button is not None:
            self._compare_button.Disable()
