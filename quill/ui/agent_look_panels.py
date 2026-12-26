"""Construct native Phase 3 readers; Guided requires actual supervision.

No host enables Guided by default. A later host adapter that can enforce
supervised execution and Outcomes narration throughout every entry path must
supply the capability explicitly; the reader itself is not an approval gate.
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.core.ai.agent_look_preferences import BRAILLE_FIRST, CHANGES, DOCUMENT, GUIDED, OUTLINE
from quill.core.ai.conversation_model import ConversationModel
from quill.ui.agent_braille_panel import AgentBraillePanel
from quill.ui.agent_changes_panel import AgentChangesPanel
from quill.ui.agent_document_panel import AgentDocumentPanel
from quill.ui.agent_guided_panel import AgentGuidedPanel
from quill.ui.agent_outline_panel import AgentOutlinePanel


def phase3_panels(
    parent: wx.Window,
    model: ConversationModel,
    *,
    composer: Callable[[], wx.TextCtrl | None],
    announce: Callable[[str], None],
    guided_available: bool = False,
) -> dict[str, wx.Panel]:
    panels: dict[str, wx.Panel] = {
        OUTLINE: AgentOutlinePanel(parent, model, composer=composer, announce=announce),
        DOCUMENT: AgentDocumentPanel(parent, model, composer=composer, announce=announce),
        CHANGES: AgentChangesPanel(parent, model, composer=composer, announce=announce),
        BRAILLE_FIRST: AgentBraillePanel(parent, model, composer=composer, announce=announce),
    }
    if guided_available:
        panels[GUIDED] = AgentGuidedPanel(parent, model, composer=composer, announce=announce)
    return panels
