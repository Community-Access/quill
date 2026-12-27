"""Actual native readers, page controls and real isolated sample changes."""

import pytest
import wx

from quill.core.ai.agent_looks import LOOK_IDS
from quill.core.ai.agent_practice import PRACTICE_DOCUMENT
from quill.core.ai.agent_practice_session import PracticeState
from quill.ui.agent_practice_dialog import AgentPracticeDialog


@pytest.mark.parametrize("look", LOOK_IDS)
def test_actual_native_practice_review_flow(wx_session_app, look):
    parent = wx.Frame(None)
    notes = []
    dialog = AgentPracticeDialog(parent, look=look, supported=LOOK_IDS, announce=notes.append)
    try:
        assert dialog.document.GetValue() == PRACTICE_DOCUMENT
        assert not dialog.buttons["&Accept selected"].IsEnabled()
        dialog._act(dialog._run)
        assert dialog.pages.GetSelection() == 1
        assert dialog.document.GetValue() == PRACTICE_DOCUMENT
        assert dialog.buttons["Re&view changes"].IsEnabled()
        dialog._act(dialog._review)
        assert dialog.pages.GetSelection() == 2
        assert dialog.hunks.GetCount() == 2
        assert "### Community news" in dialog.review_text.GetValue()
        assert "## Community news" in dialog.review_text.GetValue()
        assert dialog.buttons["&Accept selected"].IsEnabled()
        dialog._act(lambda: dialog._decide(True))
        assert dialog.hunks.GetSelection() == 1
        assert "#### Coming events" in dialog.review_text.GetValue()
        assert "+ added: ## Coming events" in dialog.review_text.GetValue()
        dialog._act(lambda: dialog._decide(False))
        assert dialog.session.state is PracticeState.COMPLETE
        assert not dialog.buttons["&Accept selected"].IsEnabled()
        assert not dialog.buttons["Re&ject selected"].IsEnabled()
        assert dialog.document.GetValue() == PRACTICE_DOCUMENT.replace(
            "### Community news", "## Community news"
        )
        dialog._act(dialog.session.undo)
        assert dialog.document.GetValue() == PRACTICE_DOCUMENT
        assert not dialog.buttons["&Undo sample change"].IsEnabled()
        dialog.close_sample()
        assert dialog.session.state is PracticeState.CLOSED
    finally:
        dialog.close_sample()
        dialog.Destroy()
        parent.Destroy()
