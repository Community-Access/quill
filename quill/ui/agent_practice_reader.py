"""Reuse native readers on a sample-only model, never the live views registry."""

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.agent_looks import LookId
from quill.core.ai.conversation_model import ConversationModel, EventKind, ModelEvent
from quill.ui.agent_answer_list_panel import AgentAnswerListPanel
from quill.ui.agent_braille_panel import AgentBraillePanel
from quill.ui.agent_changes_panel import AgentChangesPanel
from quill.ui.agent_document_panel import AgentDocumentPanel
from quill.ui.agent_guided_panel import AgentGuidedPanel
from quill.ui.agent_outline_panel import AgentOutlinePanel
from quill.ui.agent_terminal_panel import AgentTerminalPanel
from quill.ui.agent_workbench_panel import AgentWorkbenchPanel
from quill.ui.read_only_text import reading_field


class ClassicSampleReader(wx.Panel):
    """Classic's native transcript, fed only the synthetic model records."""

    def __init__(self, parent: wx.Window, model: ConversationModel) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self._model = model
        self.text = reading_field(self, name="Practice transcript", min_lines=10)
        self.text.SetHelpText("Read the sample conversation. Nothing here can affect a real task.")
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.text, 1, wx.EXPAND)
        self.SetSizer(sizer)

    def on_model_event(self, event: ModelEvent) -> None:
        if event.kind != EventKind.APPENDED:
            return
        for identity in event.record_ids:
            record = self._model.record(identity)
            self.text.AppendText(record.classic_text or record.full_text)
            self.text.AppendText("\n")

    def focus_messages(self) -> None:
        self.text.SetFocus()


class SampleAnswerReader(AgentAnswerListPanel):
    def quote_message(self) -> None:
        self._announce("The sample instruction is fixed. No draft is changed.")


class SampleWorkbenchReader(AgentWorkbenchPanel):
    def quote_message(self) -> None:
        self._announce("The sample instruction is fixed. No draft is changed.")


def create_practice_reader(
    parent: wx.Window,
    model: ConversationModel,
    look: LookId,
    *,
    composer: Callable[[], wx.TextCtrl | None],
    announce: Callable[[str], None],
) -> Any:
    """Actual native readers with inert session callbacks and no slash commands."""
    if look == "classic":
        panel = ClassicSampleReader(parent, model)
    elif look == "answer_list":
        panel = SampleAnswerReader(
            parent,
            model,
            composer=composer,
            announce=announce,
            sessions=lambda: (model,),
            open_session=lambda _: None,
        )
    elif look == "terminal":
        panel = AgentTerminalPanel(
            parent,
            model,
            composer=composer,
            announce=announce,
            available=set,
        )
    elif look == "workbench":
        panel = SampleWorkbenchReader(
            parent,
            model,
            composer=composer,
            announce=announce,
            sessions=lambda: (model,),
            open_session=lambda _: None,
        )
    else:
        readers = {
            "outline": AgentOutlinePanel,
            "document": AgentDocumentPanel,
            "changes": AgentChangesPanel,
            "braille_first": AgentBraillePanel,
            "guided": AgentGuidedPanel,
        }
        panel = readers[look](parent, model, composer=composer, announce=announce)
    panel.on_model_event(ModelEvent(EventKind.APPENDED, tuple(r.id for r in model.records)))
    if look in ("answer_list", "workbench"):
        panel.refresh_sessions()
    return panel
